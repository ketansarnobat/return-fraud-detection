#!/usr/bin/env python
"""
Web UI for Fraud Detection Testing
Allows users to upload images and test fraud detection through a web interface
"""

import os
import json
import logging
from pathlib import Path
from datetime import datetime
import tempfile
from werkzeug.utils import secure_filename

from flask import Flask, render_template, request, jsonify, send_from_directory
from inference import FraudDetectionInference
from PIL import Image

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app configuration
app = Flask(__name__)
UPLOAD_FOLDER = tempfile.gettempdir() + "/fraud_detection_uploads"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Create upload folder
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Global inference engine
inference = None

def init_inference():
    """Initialize inference engine"""
    global inference
    try:
        inference = FraudDetectionInference("config.yaml")
        logger.info("Inference engine initialized")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize inference: {e}")
        return False

def allowed_file(filename):
    """Check if file is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_image(file_path):
    """Validate image file"""
    try:
        img = Image.open(file_path)
        img.verify()
        return True
    except Exception as e:
        logger.error(f"Invalid image: {e}")
        return False

# =====================================================================
# ROUTES
# =====================================================================

@app.route('/')
def index():
    """Serve main page"""
    return render_template('index.html')

@app.route('/health')
def health():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'inference_ready': inference is not None,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/upload', methods=['POST'])
def upload_images():
    """Handle image uploads"""
    try:
        if 'files[]' not in request.files:
            return jsonify({'error': 'No files provided'}), 400

        files = request.files.getlist('files[]')
        upload_type = request.form.get('type', 'delivery')  # delivery or return
        
        if not files:
            return jsonify({'error': 'No files selected'}), 400

        session_id = request.form.get('session_id', str(int(datetime.now().timestamp())))
        session_dir = os.path.join(UPLOAD_FOLDER, session_id, upload_type)
        os.makedirs(session_dir, exist_ok=True)
        
        uploaded_files = {}
        
        for idx, file in enumerate(files):
            if file.filename == '':
                continue
            
            if not allowed_file(file.filename):
                return jsonify({'error': f'Invalid file type: {file.filename}'}), 400

            # Validate image before saving
            temp_path = os.path.join(session_dir, secure_filename(file.filename))
            file.save(temp_path)
            
            if not validate_image(temp_path):
                os.remove(temp_path)
                return jsonify({'error': f'Invalid image file: {file.filename}'}), 400
            
            # Save with simple numeric naming for now
            # Files will be matched by order or explicit angle assignment
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[1].lower()
            saved_filename = f"image_{idx}.{ext}"
            final_path = os.path.join(session_dir, saved_filename)
            
            os.rename(temp_path, final_path)
            uploaded_files[f'image_{idx}'] = saved_filename
            logger.info(f"Uploaded: {upload_type}/{saved_filename}")

        return jsonify({
            'success': True,
            'count': len(uploaded_files),
            'files': uploaded_files,
            'session_id': session_id
        })

    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test', methods=['POST'])
def test_fraud():
    """Run fraud detection test"""
    try:
        if not inference:
            return jsonify({'error': 'Inference engine not ready'}), 500

        data = request.json
        product_id = data.get('product_id', 'test_product')
        session_id = data.get('session_id')
        angle_mapping = data.get('angle_mapping', {})  # {image_idx: angle}

        if not session_id:
            return jsonify({'error': 'No session ID'}), 400

        session_dir = os.path.join(UPLOAD_FOLDER, session_id)

        # Get uploaded images
        delivery_dir = os.path.join(session_dir, 'delivery')
        return_dir = os.path.join(session_dir, 'return')
        
        if not os.path.exists(delivery_dir) or not os.path.exists(return_dir):
            return jsonify({
                'error': 'Missing delivery or return directory',
                'delivery_exists': os.path.exists(delivery_dir),
                'return_exists': os.path.exists(return_dir)
            }), 400
        
        delivery_files = sorted(os.listdir(delivery_dir))
        return_files = sorted(os.listdir(return_dir))
        
        # Build image paths using angle mapping or default order
        angles = ['top', 'bottom', 'front', 'back', 'left', 'right']
        delivery_images = {}
        return_images = {}
        
        # If angle mapping provided, use it
        if angle_mapping:
            for idx_str, angle in angle_mapping.items():
                idx = int(idx_str) if isinstance(idx_str, str) else idx_str
                if idx < len(delivery_files):
                    delivery_images[angle] = os.path.join(delivery_dir, delivery_files[idx])
                if idx < len(return_files):
                    return_images[angle] = os.path.join(return_dir, return_files[idx])
        else:
            # Default: map by order (0->top, 1->bottom, etc.)
            for idx, angle in enumerate(angles):
                if idx < len(delivery_files):
                    delivery_images[angle] = os.path.join(delivery_dir, delivery_files[idx])
                if idx < len(return_files):
                    return_images[angle] = os.path.join(return_dir, return_files[idx])

        # Validate we have all 6 angles
        if len(delivery_images) < 6 or len(return_images) < 6:
            return jsonify({
                'error': 'Missing images - need 6 angles each',
                'delivery_count': len(delivery_images),
                'return_count': len(return_images),
                'delivery_images': delivery_images,
                'return_images': return_images
            }), 400

        logger.info(f"Testing with {len(delivery_images)} delivery and {len(return_images)} return images")

        # Run fraud detection
        result = inference.check_product(
            product_id=product_id,
            delivery_images=delivery_images,
            return_images=return_images,
            save_result=True
        )

        # Clean up uploaded files
        import shutil
        if os.path.exists(session_dir):
            try:
                shutil.rmtree(session_dir)
            except Exception as e:
                logger.warning(f"Could not clean up session dir: {e}")

        return jsonify({
            'success': True,
            'result': result
        })

    except Exception as e:
        logger.error(f"Test error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/<path:filename>')
def download_file(filename):
    """Serve uploaded files"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# =====================================================================
# ERROR HANDLERS
# =====================================================================

@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large"""
    return jsonify({'error': 'File too large (max 10MB)'}), 413

@app.errorhandler(404)
def not_found(error):
    """Handle 404"""
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(error):
    """Handle 500"""
    return jsonify({'error': 'Server error'}), 500

# =====================================================================
# MAIN
# =====================================================================

if __name__ == '__main__':
    # Initialize inference
    if not init_inference():
        logger.error("Failed to initialize inference engine")
        exit(1)
    
    logger.info("Starting Web UI on http://localhost:5001")
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=False,
        threaded=True
    )
