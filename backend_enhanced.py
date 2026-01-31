"""
ReturnIQ Enhanced Backend
Integrates all 3 ML models (Color, Damage, Object Detection) for accurate fraud detection.
Uses 6-angle image comparison with weighted ensemble scoring.
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
import sqlite3
import os
from datetime import datetime
import json
import logging
from pathlib import Path
import shutil
from contextlib import asynccontextmanager
import io

from PIL import Image
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import ML models
try:
    from models.color import ColorDetector
    from models.object import ObjectDetector
    from models.damage import DamageDetector
    HAS_ML_MODELS = True
except ImportError:
    logger.warning("Could not import ML models. Using fallback detection.")
    HAS_ML_MODELS = False

# ==================== CONFIGURATION ====================

APP_NAME = "ReturnIQ Enhanced"
VERSION = "2.0.0"
DB_PATH = "returniq.db"
UPLOAD_DIR = "uploads"

Path(UPLOAD_DIR).mkdir(exist_ok=True)

# Fraud scoring weights (can be tuned)
FRAUD_WEIGHTS = {
    'color': 0.35,
    'damage': 0.30,
    'objects': 0.20,
    'anomaly': 0.15
}

# Thresholds for fraud classification
FRAUD_THRESHOLDS = {
    'genuine': 30,      # Score < 30: Genuine
    'suspicious': 60,   # Score 30-60: Suspicious
    'fraudulent': 100   # Score >= 60: Fraudulent
}

# Global model instances
color_detector: Optional[ColorDetector] = None
damage_detector: Optional[DamageDetector] = None
object_detector: Optional[ObjectDetector] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load models at startup."""
    global color_detector, damage_detector, object_detector
    
    if HAS_ML_MODELS:
        logger.info("Loading ML models...")
        try:
            color_detector = ColorDetector()
            damage_detector = DamageDetector()
            object_detector = ObjectDetector()
            logger.info("✓ All ML models loaded successfully")
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            logger.warning("Falling back to heuristic-based detection")
    else:
        logger.warning("ML models not available. Using heuristic detection only.")
    
    yield
    
    logger.info("Shutting down...")


# Initialize FastAPI
app = FastAPI(
    title=APP_NAME,
    version=VERSION,
    description="Enhanced fraud detection with ML integration",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== DATABASE ====================

def init_database():
    """Initialize database with schema."""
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
            fraud_score REAL NOT NULL,
            analysis_details TEXT,
            models_used TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(order_id) REFERENCES orders(order_id)
        )
    ''')
    
    conn.commit()
    conn.close()

init_database()

# ==================== ANALYSIS ENGINE ====================

class FraudDetectionEngine:
    """Enhanced fraud detection using multiple ML models."""
    
    def __init__(self):
        self.angles = ['top', 'bottom', 'front', 'back', 'left', 'right']
        
        # Angle weights (back is most visible, most important)
        self.angle_weights = {
            'top': 0.10,
            'bottom': 0.10,
            'front': 0.20,
            'back': 0.30,
            'left': 0.15,
            'right': 0.15
        }
    
    def analyze_color_consistency(
        self,
        delivery_images: Dict[str, Image.Image],
        return_images: Dict[str, Image.Image]
    ) -> Dict[str, Any]:
        """
        Analyze color consistency between delivery and return images.
        Returns: similarity score (0-1), details, and flagged angles
        """
        if not color_detector:
            return {
                'score': 0.5,
                'method': 'unavailable',
                'details': 'Color detector not available'
            }
        
        angle_scores = {}
        flagged_angles = []
        
        for angle in self.angles:
            if angle not in delivery_images or angle not in return_images:
                continue
            
            del_color = color_detector.detect(delivery_images[angle])
            ret_color = color_detector.detect(return_images[angle])
            
            # Compare primary colors
            sim = self._calculate_color_similarity(del_color, ret_color)
            angle_scores[angle] = sim
            
            if sim < 0.5:
                flagged_angles.append(angle)
        
        # Weighted average
        overall_score = sum(
            angle_scores.get(a, 0.5) * self.angle_weights.get(a, 0)
            for a in self.angles
        )
        
        return {
            'score': min(1.0, max(0.0, overall_score)),  # Normalize 0-1
            'method': 'color_detector',
            'angle_scores': angle_scores,
            'flagged_angles': flagged_angles,
            'details': f"Color similarity: {overall_score:.2%}"
        }
    
    def analyze_damage(
        self,
        return_images: Dict[str, Image.Image]
    ) -> Dict[str, Any]:
        """
        Analyze damage in return images.
        Returns: damage score (0-1), damaged angles, details
        """
        if not damage_detector:
            return {
                'score': 0.0,
                'method': 'unavailable',
                'details': 'Damage detector not available'
            }
        
        damage_scores = {}
        damaged_angles = []
        
        for angle in self.angles:
            if angle not in return_images:
                continue
            
            result = damage_detector.detect(return_images[angle])
            damage_score = result.get('damage_score', 0.0)
            damage_scores[angle] = damage_score
            
            if damage_score > 0.5:
                damaged_angles.append(angle)
        
        # Average damage across angles
        overall_score = sum(damage_scores.values()) / len(damage_scores) if damage_scores else 0.0
        
        return {
            'score': min(1.0, max(0.0, overall_score)),  # Normalize 0-1
            'method': 'damage_detector',
            'angle_scores': damage_scores,
            'damaged_angles': damaged_angles,
            'details': f"Average damage score: {overall_score:.2%}"
        }
    
    def analyze_objects(
        self,
        delivery_images: Dict[str, Image.Image],
        return_images: Dict[str, Image.Image]
    ) -> Dict[str, Any]:
        """
        Analyze object presence and counts.
        Returns: missing objects score (0-1), details
        """
        if not object_detector:
            return {
                'score': 0.0,
                'method': 'unavailable',
                'details': 'Object detector not available'
            }
        
        total_missing = 0
        object_analysis = {}
        
        for angle in self.angles:
            if angle not in delivery_images or angle not in return_images:
                continue
            
            del_obj = object_detector.detect(delivery_images[angle])
            ret_obj = object_detector.detect(return_images[angle])
            
            # Count missing objects
            for obj, count in del_obj.get('object_counts', {}).items():
                ret_count = ret_obj.get('object_counts', {}).get(obj, 0)
                missing = max(0, count - ret_count)
                total_missing += missing
            
            object_analysis[angle] = {
                'delivery': del_obj.get('object_counts', {}),
                'return': ret_obj.get('object_counts', {}),
                'missing': total_missing
            }
        
        # Score: 0 = no missing (genuine), 1 = all missing (fraud)
        score = min(1.0, total_missing * 0.2)
        
        return {
            'score': score,
            'method': 'object_detector',
            'total_missing': total_missing,
            'analysis': object_analysis,
            'details': f"Missing objects: {total_missing}"
        }
    
    def detect_anomalies(
        self,
        delivery_images: Dict[str, Image.Image],
        return_images: Dict[str, Image.Image]
    ) -> Dict[str, Any]:
        """
        Detect anomalies using statistical analysis.
        Returns: anomaly score (0-1), details
        """
        anomalies = []
        
        # Check image consistency
        for angle in self.angles:
            if angle not in delivery_images or angle not in return_images:
                continue
            
            del_img = delivery_images[angle]
            ret_img = return_images[angle]
            
            # Check for image too similar (possible reused images)
            similarity = self._calculate_image_similarity(del_img, ret_img)
            if similarity > 0.95:
                anomalies.append(f"{angle}: Possible reused image (similarity={similarity:.2%})")
            
            # Check size difference (possible crop/manipulation)
            size_diff = abs(del_img.size[0] - ret_img.size[0]) / max(del_img.size[0], ret_img.size[0])
            if size_diff > 0.2:
                anomalies.append(f"{angle}: Size difference detected ({size_diff:.1%})")
        
        score = min(1.0, len(anomalies) * 0.15)
        
        return {
            'score': score,
            'method': 'statistical_analysis',
            'anomalies': anomalies,
            'details': f"Detected {len(anomalies)} anomalies"
        }
    
    def calculate_fraud_score(
        self,
        color_score: float,
        damage_score: float,
        object_score: float,
        anomaly_score: float
    ) -> tuple:
        """
        Calculate final fraud score combining all models.
        Returns: (fraud_score, classification, confidence)
        """
        # Weighted ensemble
        fraud_score = (
            color_score * FRAUD_WEIGHTS['color'] +
            damage_score * FRAUD_WEIGHTS['damage'] +
            object_score * FRAUD_WEIGHTS['objects'] +
            anomaly_score * FRAUD_WEIGHTS['anomaly']
        )
        
        # Normalize to 0-100
        fraud_score *= 100
        
        # Classify
        if fraud_score < FRAUD_THRESHOLDS['genuine']:
            classification = "GENUINE"
        elif fraud_score < FRAUD_THRESHOLDS['suspicious']:
            classification = "SUSPICIOUS"
        else:
            classification = "FRAUDULENT"
        
        # Confidence (distance from threshold)
        confidence = abs(fraud_score - 50) / 50 * 100
        confidence = min(100, max(0, confidence))
        
        return fraud_score, classification, confidence
    
    def generate_report(
        self,
        delivery_images: Dict[str, Image.Image],
        return_images: Dict[str, Image.Image]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive fraud analysis report.
        """
        # Run all analyses
        color_analysis = self.analyze_color_consistency(delivery_images, return_images)
        damage_analysis = self.analyze_damage(return_images)
        object_analysis = self.analyze_objects(delivery_images, return_images)
        anomaly_analysis = self.detect_anomalies(delivery_images, return_images)
        
        # Calculate fraud score
        fraud_score, classification, confidence = self.calculate_fraud_score(
            color_score=color_analysis.get('score', 0.5),
            damage_score=damage_analysis.get('score', 0.0),
            object_score=object_analysis.get('score', 0.0),
            anomaly_score=anomaly_analysis.get('score', 0.0)
        )
        
        # Generate details
        reasons = []
        if color_analysis.get('flagged_angles'):
            reasons.append(f"Color mismatch in {', '.join(color_analysis['flagged_angles'])}")
        if damage_analysis.get('damaged_angles'):
            reasons.append(f"Damage detected in {', '.join(damage_analysis['damaged_angles'])}")
        if object_analysis.get('total_missing', 0) > 0:
            reasons.append(f"{object_analysis['total_missing']} objects missing")
        if anomaly_analysis.get('anomalies'):
            reasons.extend(anomaly_analysis['anomalies'])
        
        reason_text = " | ".join(reasons) if reasons else "All checks passed"
        
        return {
            'fraud_score': round(fraud_score, 2),
            'classification': classification,
            'confidence': round(confidence, 2),
            'is_fraud': classification == "FRAUDULENT",
            'reason': reason_text,
            'color_analysis': color_analysis,
            'damage_analysis': damage_analysis,
            'object_analysis': object_analysis,
            'anomaly_analysis': anomaly_analysis,
            'models_used': [
                'color_detector' if HAS_ML_MODELS else None,
                'damage_detector' if HAS_ML_MODELS else None,
                'object_detector' if HAS_ML_MODELS else None,
                'statistical_analysis'
            ]
        }
    
    @staticmethod
    def _calculate_color_similarity(color1: Dict, color2: Dict) -> float:
        """Calculate similarity between two color analyses (0-1)."""
        if not color1.get('primary_color') or not color2.get('primary_color'):
            return 0.5
        
        rgb1 = np.array(color1['primary_color'].get('rgb', [128, 128, 128]))
        rgb2 = np.array(color2['primary_color'].get('rgb', [128, 128, 128]))
        
        distance = np.linalg.norm(rgb1 - rgb2)
        max_distance = np.sqrt(3 * 255**2)
        similarity = 1 - (distance / max_distance)
        
        return float(similarity)
    
    @staticmethod
    def _calculate_image_similarity(img1: Image.Image, img2: Image.Image) -> float:
        """Calculate visual similarity between two images (0-1)."""
        try:
            # Resize to same size
            size = (100, 100)
            img1_resized = img1.resize(size)
            img2_resized = img2.resize(size)
            
            # Convert to arrays
            arr1 = np.array(img1_resized).astype(float)
            arr2 = np.array(img2_resized).astype(float)
            
            # Calculate MSE
            mse = np.mean((arr1 - arr2) ** 2)
            max_mse = 255 ** 2
            
            similarity = 1 - (mse / max_mse)
            return float(similarity)
        except:
            return 0.5


# Global engine instance
analysis_engine = FraudDetectionEngine()

# ==================== UTILITIES ====================

def save_uploaded_file(file: UploadFile, order_id: str, angle: str) -> str:
    """Save uploaded image file."""
    try:
        order_dir = Path(UPLOAD_DIR) / order_id
        order_dir.mkdir(parents=True, exist_ok=True)
        
        file_ext = Path(file.filename).suffix if file.filename else ".jpg"
        filename = f"{angle}{file_ext}"
        filepath = order_dir / filename
        
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return str(filepath)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File save failed: {str(e)}")

# ==================== ENDPOINTS ====================

@app.get("/health")
async def health():
    """Health check."""
    return {
        'status': 'healthy',
        'version': VERSION,
        'ml_models_available': HAS_ML_MODELS
    }

@app.post("/api/analyze-enhanced")
async def analyze_enhanced(
    order_id: str = Form(...),
    delivery_top: UploadFile = File(...),
    delivery_bottom: UploadFile = File(...),
    delivery_front: UploadFile = File(...),
    delivery_back: UploadFile = File(...),
    delivery_left: UploadFile = File(...),
    delivery_right: UploadFile = File(...),
    return_top: UploadFile = File(...),
    return_bottom: UploadFile = File(...),
    return_front: UploadFile = File(...),
    return_back: UploadFile = File(...),
    return_left: UploadFile = File(...),
    return_right: UploadFile = File(...),
):
    """
    Enhanced fraud detection with ML integration.
    Analyzes 12 images (6 delivery + 6 return) using all ML models.
    """
    angles = ['top', 'bottom', 'front', 'back', 'left', 'right']
    
    try:
        # Load delivery images
        delivery_images = {}
        delivery_files = {
            'top': delivery_top, 'bottom': delivery_bottom,
            'front': delivery_front, 'back': delivery_back,
            'left': delivery_left, 'right': delivery_right
        }
        
        for angle, file in delivery_files.items():
            img_bytes = await file.read()
            delivery_images[angle] = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        
        # Load return images
        return_images = {}
        return_files = {
            'top': return_top, 'bottom': return_bottom,
            'front': return_front, 'back': return_back,
            'left': return_left, 'right': return_right
        }
        
        for angle, file in return_files.items():
            img_bytes = await file.read()
            return_images[angle] = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        
        # Generate analysis report
        report = analysis_engine.generate_report(delivery_images, return_images)
        
        # Save analysis to database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO analysis_logs
            (order_id, is_fraud, confidence_score, fraud_score, analysis_details, models_used)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            order_id,
            report['is_fraud'],
            report['confidence'] / 100,
            report['fraud_score'] / 100,
            json.dumps(report),
            json.dumps(report.get('models_used', []))
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Enhanced analysis complete for {order_id}: {report['classification']}")
        
        return JSONResponse(content=report)
        
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

# ==================== RUN ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,  # Different port from backend.py (8000)
        log_level="info"
    )
