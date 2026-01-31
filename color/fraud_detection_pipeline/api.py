"""REST API for fraud detection (Flask-based)."""

from flask import Flask, request, jsonify
from pathlib import Path
import logging
import json
from datetime import datetime
from typing import Dict, Optional

from config import PipelineConfig
from utils import setup_logging
from inference import FraudDetectionInference

# Setup logging
setup_logging("INFO")
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.json.sort_keys = False

# Global inference engine
inference = None


def init_inference(config_path: str = "config.yaml"):
    """Initialize inference engine on startup."""
    global inference
    try:
        inference = FraudDetectionInference(config_path)
        logger.info("Inference engine initialized")
    except Exception as e:
        logger.error(f"Failed to initialize inference: {e}")
        raise


# Health check endpoint
@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "model": inference.config.model.name if inference else "not_initialized"
    }), 200


# Single product check endpoint
@app.route("/api/v1/check-fraud", methods=["POST"])
def check_fraud():
    """
    Check if a returned product matches the originally delivered product.
    
    Request JSON:
    {
        "product_id": "product_001",
        "delivery_images": {
            "top": "/path/to/top.png",
            "bottom": "/path/to/bottom.png",
            ...
        },
        "return_images": {
            "top": "/path/to/top.png",
            ...
        }
    }
    
    Response:
    {
        "success": true,
        "product_id": "product_001",
        "fraud_status": "genuine",
        "overall_similarity": 0.8234,
        "angle_similarities": {...},
        "confidence": 0.87,
        "flagged_angles": [],
        "timestamp": "2024-01-28T12:34:56"
    }
    """
    try:
        data = request.get_json()
        
        # Validate input
        if not data:
            return jsonify({"success": False, "error": "No JSON data provided"}), 400
        
        required_fields = ["product_id", "delivery_images", "return_images"]
        missing_fields = [f for f in required_fields if f not in data]
        if missing_fields:
            return jsonify({
                "success": False,
                "error": f"Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        # Extract data
        product_id = data["product_id"]
        delivery_images = data["delivery_images"]
        return_images = data["return_images"]
        
        # Validate image paths
        try:
            for angle, path in delivery_images.items():
                if not Path(path).exists():
                    raise FileNotFoundError(f"Delivery image not found: {path}")
            for angle, path in return_images.items():
                if not Path(path).exists():
                    raise FileNotFoundError(f"Return image not found: {path}")
        except FileNotFoundError as e:
            return jsonify({"success": False, "error": str(e)}), 400
        
        # Run fraud detection
        result = inference.check_product(
            product_id=product_id,
            delivery_images=delivery_images,
            return_images=return_images,
            save_result=True
        )
        
        result["success"] = True
        return jsonify(result), 200
    
    except Exception as e:
        logger.error(f"Error in check_fraud: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# Batch check endpoint
@app.route("/api/v1/check-fraud-batch", methods=["POST"])
def check_fraud_batch():
    """
    Check multiple products in batch.
    
    Request JSON:
    {
        "products": {
            "product_001": {
                "delivery_images": {...},
                "return_images": {...}
            },
            "product_002": {...}
        }
    }
    
    Response:
    {
        "success": true,
        "batch_size": 2,
        "summary": {
            "total_products": 2,
            "genuine": 1,
            "suspicious": 0,
            "fraudulent": 1,
            ...
        },
        "results": [...]
    }
    """
    try:
        data = request.get_json()
        
        if not data or "products" not in data:
            return jsonify({
                "success": False,
                "error": "Missing 'products' field in request"
            }), 400
        
        products = data["products"]
        
        if not isinstance(products, dict):
            return jsonify({
                "success": False,
                "error": "'products' must be a dictionary"
            }), 400
        
        # Run batch check
        result = inference.batch_check(products, save_results=True)
        
        result["success"] = True
        return jsonify(result), 200
    
    except Exception as e:
        logger.error(f"Error in check_fraud_batch: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# Get model info endpoint
@app.route("/api/v1/model-info", methods=["GET"])
def model_info():
    """Get information about the current model."""
    if not inference:
        return jsonify({"success": False, "error": "Inference not initialized"}), 500
    
    return jsonify({
        "success": True,
        "model_name": inference.config.model.name,
        "feature_dim": inference.config.model.feature_dim,
        "fraud_threshold": inference.config.thresholds.fraud_detection,
        "warning_threshold": inference.config.thresholds.warning_threshold,
        "device": str(inference.pipeline.device),
        "angles": inference.config.data.angles,
        "similarity_metric": inference.config.comparison.metric,
        "aggregation_method": inference.config.comparison.aggregate_method
    }), 200


# Get results endpoint
@app.route("/api/v1/results/<product_id>", methods=["GET"])
def get_result(product_id):
    """Get saved result for a product."""
    try:
        result_file = Path(inference.pipeline.output_dirs['results']) / f"{product_id}_result.json"
        
        if not result_file.exists():
            return jsonify({
                "success": False,
                "error": f"No result found for product: {product_id}"
            }), 404
        
        with open(result_file, 'r') as f:
            result = json.load(f)
        
        result["success"] = True
        return jsonify(result), 200
    
    except Exception as e:
        logger.error(f"Error getting result: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "success": False,
        "error": "Endpoint not found"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({
        "success": False,
        "error": "Internal server error"
    }), 500


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Fraud Detection API")
    parser.add_argument("--config", type=str, default="config.yaml", help="Config file path")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=5000, help="Server port")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    
    args = parser.parse_args()
    
    # Initialize inference
    init_inference(args.config)
    
    # Run server
    logger.info(f"Starting API server on {args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)
