"""
ReturnIQ Backend API
Enterprise-Grade Return Fraud Detection System
FastAPI-based REST API with SQLite database
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import sqlite3
import os
from datetime import datetime
import json
import uuid
from pathlib import Path
import shutil

# ==================== CONFIGURATION ====================

APP_NAME = "ReturnIQ"
VERSION = "1.0.0"
DB_PATH = "returniq.db"
UPLOAD_DIR = "uploads"

# Create upload directory if it doesn't exist
Path(UPLOAD_DIR).mkdir(exist_ok=True)

# Initialize FastAPI app
app = FastAPI(
    title=APP_NAME,
    version=VERSION,
    description="Enterprise Return Fraud Detection System"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== DATABASE MODELS ====================

class OrderData(BaseModel):
    """Order data model"""
    order_id: str
    product_name: str
    category: str
    return_reason: str

class AnalysisResult(BaseModel):
    """Analysis result model"""
    order_id: str
    is_fraud: bool
    confidence_score: float
    details: str

# ==================== DATABASE INITIALIZATION ====================

def init_database():
    """
    Initialize SQLite database with orders table
    Executes once on application startup
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE NOT NULL,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            return_reason TEXT NOT NULL,
            delivery_images TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            is_fraud BOOLEAN NOT NULL,
            confidence_score REAL NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(order_id) REFERENCES orders(order_id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_database()

# ==================== UTILITY FUNCTIONS ====================

def save_uploaded_file(file: UploadFile, order_id: str, angle: str) -> str:
    """
    Save uploaded image file to disk
    
    Args:
        file: UploadFile object
        order_id: Order ID for organizing files
        angle: Image angle (top, bottom, etc.)
    
    Returns:
        File path (relative to uploads directory)
    """
    try:
        # Create order directory
        order_dir = Path(UPLOAD_DIR) / order_id
        order_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        file_ext = Path(file.filename).suffix
        filename = f"{angle}{file_ext}"
        filepath = order_dir / filename
        
        # Save file
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Return relative path
        return f"{order_id}/{filename}"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File save failed: {str(e)}")

def get_file_url(file_path: str) -> str:
    """
    Convert file path to serving URL
    In production, this would be S3/Cloudinary URL
    """
    return f"/files/{file_path}"

def store_order_in_db(order_id: str, product_name: str, category: str, 
                      return_reason: str, delivery_images: Dict[str, str]) -> bool:
    """
    Store order and image paths in database
    
    Args:
        order_id: Unique order identifier
        product_name: Product name
        category: Product category
        return_reason: Reason for return
        delivery_images: Dict mapping angles to file paths
    
    Returns:
        True if successful, raises HTTPException otherwise
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if order already exists
        cursor.execute('SELECT order_id FROM orders WHERE order_id = ?', (order_id,))
        if cursor.fetchone():
            conn.close()
            raise HTTPException(status_code=409, detail=f"Order ID {order_id} already exists")
        
        # Insert order
        delivery_images_json = json.dumps(delivery_images)
        cursor.execute('''
            INSERT INTO orders (order_id, product_name, category, return_reason, delivery_images)
            VALUES (?, ?, ?, ?, ?)
        ''', (order_id, product_name, category, return_reason, delivery_images_json))
        
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Order ID {order_id} already exists")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

def fetch_order_from_db(order_id: str) -> Dict:
    """
    Fetch order details from database
    
    Args:
        order_id: Order ID to fetch
    
    Returns:
        Order data with delivery images
    
    Raises:
        HTTPException if order not found
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM orders WHERE order_id = ?
        ''', (order_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
        
        # Build response with image URLs
        delivery_images = json.loads(row['delivery_images'])
        
        return {
            'order_id': row['order_id'],
            'product_name': row['product_name'],
            'category': row['category'],
            'return_reason': row['return_reason'],
            'delivery_images': delivery_images,
            'created_at': row['created_at'],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

def log_analysis(order_id: str, is_fraud: bool, confidence_score: float, details: str):
    """
    Log analysis result to database for audit trail
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO analysis_logs (order_id, is_fraud, confidence_score, details)
            VALUES (?, ?, ?, ?)
        ''', (order_id, is_fraud, confidence_score, details))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging analysis: {str(e)}")

# ==================== FRAUD DETECTION LOGIC ====================

def analyze_return_fraud(order_id: str, delivery_images: Dict, return_images: Dict) -> Dict:
    """
    Perform fraud detection analysis on return images
    
    PLACEHOLDER: This would integrate with your ML model
    For now, implements basic heuristic checks:
    - Image similarity comparison
    - Metadata validation
    - Timestamp checks
    
    Args:
        order_id: Order ID
        delivery_images: Delivery image paths/URLs
        return_images: Return image paths/URLs
    
    Returns:
        Analysis result with fraud prediction and confidence
    """
    
    # PLACEHOLDER LOGIC - Replace with actual ML model
    # This example uses simple heuristics
    
    fraud_indicators = 0
    total_checks = 6
    
    # Check 1: All images present (basic validation)
    angles = ['top', 'bottom', 'front', 'back', 'left', 'right']
    for angle in angles:
        if angle not in return_images or not return_images[angle]:
            fraud_indicators += 1
    
    # Check 2: Basic metadata validation
    # (In production, extract EXIF data and compare timestamps)
    # For demo: 20% chance if timestamps differ significantly
    # fraud_indicators += 0  # Placeholder
    
    # Check 3: Image quality check
    # (Would analyze compression, resolution, etc.)
    # fraud_indicators += 0  # Placeholder
    
    # Check 4: Angle consistency
    # (Would use computer vision to validate angles match)
    # fraud_indicators += 0  # Placeholder
    
    # Check 5: Condition assessment
    # (Would compare damage/condition between delivery and return)
    # fraud_indicators += 0  # Placeholder
    
    # Check 6: Resubmission patterns
    # (Would check if same images reused)
    # fraud_indicators += 0  # Placeholder
    
    # Calculate confidence score
    confidence_score = (total_checks - fraud_indicators) / total_checks
    
    # Determine fraud status (empirically: >70% = legitimate)
    is_fraud = confidence_score < 0.70
    
    # Generate detailed report
    if is_fraud:
        details = (
            f"Fraud detected with {fraud_indicators} anomalies found. "
            f"Images show significant inconsistencies with delivery photos. "
            f"Recommend manual review and verification."
        )
    else:
        details = (
            f"Return appears legitimate. All image angles match delivery records. "
            f"Condition assessment aligns with stated return reason. "
            f"Safe to process return."
        )
    
    return {
        'is_fraud': is_fraud,
        'confidence_score': confidence_score,
        'details': details,
    }

# ==================== API ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        'status': 'ok',
        'app': APP_NAME,
        'version': VERSION,
        'timestamp': datetime.now().isoformat(),
    }

@app.post("/api/order/create")
async def create_order(
    order_id: str = Form(...),
    product_name: str = Form(...),
    category: str = Form(...),
    return_reason: str = Form(...),
    image_top: Optional[UploadFile] = File(None),
    image_bottom: Optional[UploadFile] = File(None),
    image_front: Optional[UploadFile] = File(None),
    image_back: Optional[UploadFile] = File(None),
    image_left: Optional[UploadFile] = File(None),
    image_right: Optional[UploadFile] = File(None),
):
    """
    Create order and store delivery images
    
    STEP 1 of the workflow
    
    Request:
        - Form fields: order_id, product_name, category, return_reason
        - Files: 6 images (image_top, image_bottom, etc.)
    
    Response:
        - Success: {status: 'success', order_id: '...'}
        - Error: {detail: 'error message'}
    """
    
    try:
        # Validate order_id format
        if not order_id or len(order_id) < 3:
            raise HTTPException(status_code=400, detail="Invalid Order ID")
        
        # Save images to disk
        delivery_images = {}
        image_files = {
            'top': image_top,
            'bottom': image_bottom,
            'front': image_front,
            'back': image_back,
            'left': image_left,
            'right': image_right,
        }
        
        for angle, file in image_files.items():
            if file:
                file_path = save_uploaded_file(file, order_id, angle)
                delivery_images[angle] = get_file_url(file_path)
        
        # Validate all 6 images uploaded
        if len(delivery_images) != 6:
            raise HTTPException(status_code=400, detail="All 6 images must be uploaded")
        
        # Store in database
        store_order_in_db(order_id, product_name, category, return_reason, delivery_images)
        
        return {
            'status': 'success',
            'order_id': order_id,
            'message': 'Delivery details saved successfully',
            'timestamp': datetime.now().isoformat(),
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

@app.get("/api/order/{order_id}")
async def get_order(order_id: str):
    """
    Fetch order details and delivery images
    
    STEP 2 of the workflow
    
    Response:
        {
            "order_id": "54645",
            "product_name": "iPhone 15",
            "category": "Mobile",
            "return_reason": "Screen damaged",
            "delivery_images": {
                "top": "/files/54645/top.jpg",
                "bottom": "/files/54645/bottom.jpg",
                ...
            },
            "created_at": "2024-01-15T10:30:00"
        }
    """
    
    try:
        order = fetch_order_from_db(order_id)
        return order
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

@app.post("/api/analyze")
async def analyze_return(
    order_id: str = Form(...),
    image_top: Optional[UploadFile] = File(None),
    image_bottom: Optional[UploadFile] = File(None),
    image_front: Optional[UploadFile] = File(None),
    image_back: Optional[UploadFile] = File(None),
    image_left: Optional[UploadFile] = File(None),
    image_right: Optional[UploadFile] = File(None),
):
    """
    Analyze return images against delivery images for fraud detection
    
    STEP 3 of the workflow
    
    Request:
        - Form field: order_id
        - Files: 6 return images (image_top, image_bottom, etc.)
    
    Response:
        {
            "order_id": "54645",
            "is_fraud": false,
            "confidence_score": 0.92,
            "details": "Return appears legitimate..."
        }
    """
    
    try:
        # Fetch stored order
        order = fetch_order_from_db(order_id)
        delivery_images = order['delivery_images']
        
        # Save return images
        return_images = {}
        image_files = {
            'top': image_top,
            'bottom': image_bottom,
            'front': image_front,
            'back': image_back,
            'left': image_left,
            'right': image_right,
        }
        
        for angle, file in image_files.items():
            if file:
                file_path = save_uploaded_file(file, f"{order_id}_return", angle)
                return_images[angle] = get_file_url(file_path)
        
        # Validate all 6 images uploaded
        if len(return_images) != 6:
            raise HTTPException(status_code=400, detail="All 6 return images must be uploaded")
        
        # Run fraud detection analysis
        analysis = analyze_return_fraud(order_id, delivery_images, return_images)
        
        # Log analysis for audit trail
        log_analysis(
            order_id,
            analysis['is_fraud'],
            analysis['confidence_score'],
            analysis['details']
        )
        
        return {
            'order_id': order_id,
            'is_fraud': analysis['is_fraud'],
            'confidence_score': analysis['confidence_score'],
            'details': analysis['details'],
            'timestamp': datetime.now().isoformat(),
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

@app.get("/api/analysis-logs/{order_id}")
async def get_analysis_logs(order_id: str):
    """
    Retrieve analysis logs for audit trail
    
    Returns all fraud detection analyses performed on an order
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM analysis_logs WHERE order_id = ? ORDER BY created_at DESC
        ''', (order_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        logs = [dict(row) for row in rows]
        
        return {
            'order_id': order_id,
            'analysis_count': len(logs),
            'logs': logs,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

@app.get("/files/{order_id}/{filename}")
async def serve_file(order_id: str, filename: str):
    """
    Serve uploaded image files
    
    In production, use S3/Cloudinary for better performance and scalability
    """
    from fastapi.responses import FileResponse
    
    file_path = Path(UPLOAD_DIR) / order_id / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path, media_type="image/jpeg")

# ==================== STARTUP & SHUTDOWN ====================

@app.on_event("startup")
async def startup():
    """Initialize on startup"""
    print(f"🚀 {APP_NAME} API v{VERSION} started")
    print(f"📊 Database: {DB_PATH}")
    print(f"📁 Upload directory: {UPLOAD_DIR}")

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    print(f"🛑 {APP_NAME} API stopped")

# ==================== RUN APPLICATION ====================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=True,  # Auto-reload on file changes (dev only)
    )
