"""
ReturnIQ - Unified FastAPI Backend
Integrates Color Detection, Damage Detection, and Object Detection modules.
"""

import io
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

from models.color import ColorDetector
from models.damage import DamageDetector
from models.object import ObjectDetector

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global model instances (loaded once at startup)
color_detector: ColorDetector = None
damage_detector: DamageDetector = None
object_detector: ObjectDetector = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load all models at startup, cleanup on shutdown."""
    global color_detector, damage_detector, object_detector
    
    logger.info("=" * 60)
    logger.info("LOADING MODELS AT STARTUP")
    logger.info("=" * 60)
    
    # Load Color Detection Model
    logger.info("Loading Color Detection Model...")
    color_detector = ColorDetector()
    logger.info("✓ Color Detection Model loaded")
    
    # Load Damage Detection Model
    logger.info("Loading Damage Detection Model...")
    damage_detector = DamageDetector()
    logger.info("✓ Damage Detection Model loaded")
    
    # Load Object Detection Model
    logger.info("Loading Object Detection Model...")
    object_detector = ObjectDetector()
    logger.info("✓ Object Detection Model loaded")
    
    logger.info("=" * 60)
    logger.info("ALL MODELS LOADED SUCCESSFULLY")
    logger.info("=" * 60)
    
    yield
    
    # Cleanup
    logger.info("Shutting down and cleaning up models...")


app = FastAPI(
    title="ReturnIQ API",
    description="Unified fraud detection API combining Color, Damage, and Object Detection",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for hackathon demo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
try:
    app.mount("/static", StaticFiles(directory="frontend"), name="static")
except:
    pass  # Frontend directory may not exist


def determine_final_status(
    color_result: Dict[str, Any],
    damage_result: Dict[str, Any],
    object_result: Dict[str, Any]
) -> str:
    """
    Determine final status based on all module results.
    
    Returns:
        "OK" - Product passes all checks
        "FRAUD" - High confidence fraud detected
        "REVIEW" - Suspicious, needs manual review
    """
    fraud_indicators = 0
    review_indicators = 0
    
    # Check damage result
    if damage_result.get("is_damaged", False):
        damage_score = damage_result.get("damage_score", 0)
        if damage_score > 0.7:
            fraud_indicators += 1
        elif damage_score > 0.5:
            review_indicators += 1
    
    # Check color result (if color significantly differs from expected)
    color_confidence = color_result.get("confidence", 1.0)
    if color_confidence < 0.5:
        review_indicators += 1
    
    # Check object detection (missing expected objects)
    detected_objects = object_result.get("detected_objects", [])
    if len(detected_objects) == 0:
        review_indicators += 1
    
    # Determine final status
    if fraud_indicators >= 1:
        return "FRAUD"
    elif review_indicators >= 2:
        return "REVIEW"
    else:
        return "OK"


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "ReturnIQ API",
        "status": "running",
        "version": "1.0.0",
        "modules": ["color_detection", "damage_detection", "object_detection"]
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "models_loaded": {
            "color_detector": color_detector is not None,
            "damage_detector": damage_detector is not None,
            "object_detector": object_detector is not None
        }
    }


@app.post("/analyze")
async def analyze_image(image: UploadFile = File(...)):
    """
    Analyze an image through all detection modules.
    
    Args:
        image: Image file (multipart/form-data)
    
    Returns:
        JSON with combined results from all modules
    """
    # Validate file type
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, 
            detail="Invalid file type. Please upload an image."
        )
    
    try:
        # Read image bytes
        image_bytes = await image.read()
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        
        logger.info(f"Processing image: {image.filename}")
        
        # Run all detections
        color_result = color_detector.detect(pil_image)
        damage_result = damage_detector.detect(pil_image)
        object_result = object_detector.detect(pil_image)
        
        # Determine final status
        final_status = determine_final_status(
            color_result, damage_result, object_result
        )
        
        response = {
            "filename": image.filename,
            "color_result": color_result,
            "damage_result": damage_result,
            "object_detection": object_result,
            "final_status": final_status
        }
        
        logger.info(f"Analysis complete for {image.filename}: {final_status}")
        
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.post("/analyze/color")
async def analyze_color_only(image: UploadFile = File(...)):
    """Run color detection only."""
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        image_bytes = await image.read()
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        result = color_detector.detect(pil_image)
        return JSONResponse(content={"color_result": result})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/damage")
async def analyze_damage_only(image: UploadFile = File(...)):
    """Run damage detection only."""
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        image_bytes = await image.read()
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        result = damage_detector.detect(pil_image)
        return JSONResponse(content={"damage_result": result})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/objects")
async def analyze_objects_only(image: UploadFile = File(...)):
    """Run object detection only."""
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        image_bytes = await image.read()
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        result = object_detector.detect(pil_image)
        return JSONResponse(content={"object_detection": result})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compare")
async def compare_delivery_return(
    delivery: UploadFile = File(...),
    returned: UploadFile = File(...)
):
    """
    Compare delivery and returned images for fraud detection.
    
    Args:
        delivery: Delivery image file
        returned: Returned image file
    
    Returns:
        Comprehensive fraud analysis comparing both images
    """
    # Validate files
    for img, name in [(delivery, "delivery"), (returned, "returned")]:
        if not img.content_type or not img.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail=f"Invalid {name} file type")
    
    try:
        # Read images
        delivery_bytes = await delivery.read()
        returned_bytes = await returned.read()
        
        delivery_img = Image.open(io.BytesIO(delivery_bytes)).convert("RGB")
        returned_img = Image.open(io.BytesIO(returned_bytes)).convert("RGB")
        
        logger.info(f"Comparing: {delivery.filename} vs {returned.filename}")
        
        # Run color analysis on both
        delivery_color = color_detector.detect(delivery_img)
        returned_color = color_detector.detect(returned_img)
        
        # Run damage detection on returned image
        damage_result = damage_detector.detect(returned_img)
        
        # Run object comparison
        object_comparison = object_detector.compare_delivery_return(delivery_img, returned_img)
        
        # Calculate unit similarity (color-based)
        unit_similarity = _calculate_color_similarity(delivery_color, returned_color)
        
        # Calculate fraud score (0-100)
        fraud_score = _calculate_fraud_score(
            unit_similarity=unit_similarity,
            damage_score=damage_result.get("damage_score", 0),
            missing_objects=len(object_comparison.get("missing_objects", []))
        )
        
        # Determine final decision
        if fraud_score >= 60:
            decision = "REJECTED"
            decision_text = "High fraud risk detected"
        elif fraud_score >= 30:
            decision = "REVIEW"
            decision_text = "Manual review recommended"
        else:
            decision = "APPROVED"
            decision_text = "Return appears legitimate"
        
        response = {
            "unit_similarity": round(unit_similarity, 2),
            "serial_match": unit_similarity > 0.85,
            "damage_score": round(damage_result.get("damage_score", 0), 2),
            "fraud_score": round(fraud_score, 1),
            "decision": decision,
            "decision_text": decision_text,
            "details": {
                "delivery_color": delivery_color.get("primary_color"),
                "returned_color": returned_color.get("primary_color"),
                "damage_status": damage_result.get("status"),
                "object_comparison": object_comparison
            }
        }
        
        logger.info(f"Comparison complete: fraud_score={fraud_score}, decision={decision}")
        
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Comparison error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


def _calculate_color_similarity(color1: Dict, color2: Dict) -> float:
    """Calculate similarity between two color analysis results."""
    import numpy as np
    
    try:
        # Compare primary colors
        c1 = color1.get("primary_color", {})
        c2 = color2.get("primary_color", {})
        
        if not c1 or not c2:
            return 0.5
        
        rgb1 = np.array(c1.get("rgb", [128, 128, 128]))
        rgb2 = np.array(c2.get("rgb", [128, 128, 128]))
        
        # Euclidean distance normalized to 0-1 similarity
        distance = np.linalg.norm(rgb1 - rgb2)
        max_distance = np.sqrt(3 * 255**2)  # Max possible distance
        similarity = 1 - (distance / max_distance)
        
        return float(similarity)
    except:
        return 0.5


@app.post("/analyze-angles")
async def analyze_angles(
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
    Analyze 6-angle delivery vs return images for fraud detection.
    Returns separate results for Color, Object Detection, and Damage models.
    """
    import numpy as np
    
    ANGLES = ['top', 'bottom', 'front', 'back', 'left', 'right']
    
    delivery_files = {
        'top': delivery_top, 'bottom': delivery_bottom, 'front': delivery_front,
        'back': delivery_back, 'left': delivery_left, 'right': delivery_right
    }
    return_files = {
        'top': return_top, 'bottom': return_bottom, 'front': return_front,
        'back': return_back, 'left': return_left, 'right': return_right
    }
    
    try:
        # ===== COLOR ANALYSIS =====
        color_angle_similarities = {}
        color_flagged_angles = []
        delivery_colors = {}
        return_colors = {}
        
        for angle in ANGLES:
            delivery_bytes = await delivery_files[angle].read()
            return_bytes = await return_files[angle].read()
            
            delivery_img = Image.open(io.BytesIO(delivery_bytes)).convert("RGB")
            return_img = Image.open(io.BytesIO(return_bytes)).convert("RGB")
            
            # Color analysis
            delivery_color = color_detector.detect(delivery_img)
            return_color = color_detector.detect(return_img)
            
            delivery_colors[angle] = delivery_color.get("primary_color", {})
            return_colors[angle] = return_color.get("primary_color", {})
            
            similarity = _calculate_color_similarity(delivery_color, return_color)
            color_angle_similarities[angle] = round(similarity, 4)
            
            if similarity < 0.5:
                color_flagged_angles.append(angle)
            
            # Reset for reuse
            await delivery_files[angle].seek(0)
            await return_files[angle].seek(0)
        
        # Weighted color similarity
        weights = {'top': 0.1, 'bottom': 0.1, 'front': 0.2, 'back': 0.3, 'left': 0.15, 'right': 0.15}
        color_overall = sum(color_angle_similarities[a] * weights[a] for a in ANGLES)
        
        color_result = {
            "overall_similarity": round(color_overall, 4),
            "angle_similarities": color_angle_similarities,
            "flagged_angles": color_flagged_angles,
            "delivery_colors": delivery_colors,
            "return_colors": return_colors,
            "status": "MATCH" if color_overall >= 0.7 else "MISMATCH" if color_overall < 0.5 else "PARTIAL"
        }
        
        # ===== OBJECT DETECTION =====
        delivery_objects_all = {}
        return_objects_all = {}
        missing_objects_all = {}
        
        for angle in ANGLES:
            delivery_bytes = await delivery_files[angle].read()
            return_bytes = await return_files[angle].read()
            
            delivery_img = Image.open(io.BytesIO(delivery_bytes)).convert("RGB")
            return_img = Image.open(io.BytesIO(return_bytes)).convert("RGB")
            
            # Object detection
            delivery_obj = object_detector.detect(delivery_img)
            return_obj = object_detector.detect(return_img)
            
            delivery_objects_all[angle] = delivery_obj.get("object_counts", {})
            return_objects_all[angle] = return_obj.get("object_counts", {})
            
            # Find missing objects for this angle
            missing = []
            for obj, count in delivery_obj.get("object_counts", {}).items():
                return_count = return_obj.get("object_counts", {}).get(obj, 0)
                if return_count < count:
                    missing.extend([obj] * (count - return_count))
            missing_objects_all[angle] = missing
            
            await delivery_files[angle].seek(0)
            await return_files[angle].seek(0)
        
        # Aggregate object detection
        total_delivery = sum(sum(v.values()) for v in delivery_objects_all.values())
        total_return = sum(sum(v.values()) for v in return_objects_all.values())
        total_missing = sum(len(v) for v in missing_objects_all.values())
        
        object_result = {
            "delivery_objects": delivery_objects_all,
            "return_objects": return_objects_all,
            "missing_objects": missing_objects_all,
            "total_delivery_count": total_delivery,
            "total_return_count": total_return,
            "total_missing_count": total_missing,
            "status": "COMPLETE" if total_missing == 0 else "MISSING_ITEMS"
        }
        
        # ===== DAMAGE DETECTION =====
        damage_scores = {}
        damaged_angles = []
        
        for angle in ANGLES:
            return_bytes = await return_files[angle].read()
            return_img = Image.open(io.BytesIO(return_bytes)).convert("RGB")
            
            # Damage detection on returned product
            damage_res = damage_detector.detect(return_img)
            damage_scores[angle] = {
                "score": round(damage_res.get("damage_score", 0), 4),
                "is_damaged": damage_res.get("is_damaged", False),
                "status": damage_res.get("status", "UNKNOWN")
            }
            
            if damage_res.get("is_damaged", False):
                damaged_angles.append(angle)
            
            await return_files[angle].seek(0)
        
        # Average damage score
        avg_damage = sum(d["score"] for d in damage_scores.values()) / len(ANGLES)
        
        damage_result = {
            "angle_scores": damage_scores,
            "average_damage_score": round(avg_damage, 4),
            "damaged_angles": damaged_angles,
            "is_damaged": avg_damage > 0.5,
            "status": "DAMAGED" if avg_damage > 0.5 else "NO_DAMAGE"
        }
        
        # ===== FINAL VERDICT =====
        # Calculate fraud score combining all 3 models
        fraud_score = 0
        
        # Color mismatch contributes up to 40 points
        fraud_score += (1 - color_overall) * 40
        
        # Missing objects contribute up to 30 points
        fraud_score += min(total_missing * 10, 30)
        
        # Damage contributes up to 30 points
        fraud_score += avg_damage * 30
        
        fraud_score = min(fraud_score, 100)
        
        if fraud_score >= 60:
            fraud_status = "FRAUDULENT"
        elif fraud_score >= 30:
            fraud_status = "SUSPICIOUS"
        else:
            fraud_status = "GENUINE"
        
        confidence = abs(fraud_score - 50) * 2
        
        response = {
            "overall_similarity": round(color_overall, 4),
            "fraud_score": round(fraud_score, 2),
            "confidence": round(confidence, 2),
            "fraud_status": fraud_status,
            "color_result": color_result,
            "object_result": object_result,
            "damage_result": damage_result,
            "angle_similarities": color_angle_similarities,
            "flagged_angles": color_flagged_angles
        }
        
        logger.info(f"6-angle analysis complete: {fraud_status} (fraud_score={fraud_score:.2f})")
        
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


def _calculate_fraud_score(
    unit_similarity: float,
    damage_score: float,
    missing_objects: int
) -> float:
    """
    Calculate overall fraud score (0-100).
    Higher = more likely fraud.
    """
    score = 0.0
    
    # Low similarity = higher fraud risk (max 40 points)
    score += (1 - unit_similarity) * 40
    
    # Damage = higher fraud risk (max 30 points)
    score += damage_score * 30
    
    # Missing objects = fraud risk (max 30 points)
    score += min(missing_objects * 15, 30)
    
    return min(score, 100)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
