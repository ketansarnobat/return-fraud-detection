"""
Object Detection Module
Detects objects in images using YOLOv8 model.
"""

import io
import logging
import tempfile
from pathlib import Path
from typing import Dict, Any, List
from collections import Counter

from PIL import Image

logger = logging.getLogger(__name__)


class ObjectDetector:
    """Detect objects in product images using YOLOv8."""
    
    # Default model path (relative to Object_detection module)
    DEFAULT_MODEL_PATH = (
        Path(__file__).parent.parent / 
        "Object_detection" / 
        "runs" / "detect" / "runs" / "detect" / "delivery_fraud_detection_final" / "weights" / "best.pt"
    )
    
    # Class mapping for delivery fraud detection
    CLASS_NAMES = {
        0: "phone",
        1: "charger",
        2: "charger_cable",
        3: "powerbank"
    }
    
    def __init__(self, model_path: str = None, conf_threshold: float = 0.5):
        """
        Initialize object detector.
        
        Args:
            model_path: Path to YOLO model weights. If None, uses default.
            conf_threshold: Confidence threshold for detections
        """
        self.conf_threshold = conf_threshold
        self.model_path = Path(model_path) if model_path else self.DEFAULT_MODEL_PATH
        self.model = None
        
        self._load_model()
        
        logger.info(f"ObjectDetector initialized with conf_threshold={conf_threshold}")
    
    def _load_model(self):
        """Load the YOLO model."""
        try:
            from ultralytics import YOLO
            
            if self.model_path.exists():
                self.model = YOLO(str(self.model_path))
                logger.info(f"Loaded YOLO model from {self.model_path}")
            else:
                # Fallback to pretrained YOLOv8
                logger.warning(f"Custom model not found at {self.model_path}. Using pretrained YOLOv8n.")
                self.model = YOLO("yolov8n.pt")
        except ImportError:
            logger.error("ultralytics package not installed. Object detection will not work.")
            self.model = None
        except Exception as e:
            logger.error(f"Error loading YOLO model: {e}")
            self.model = None
    
    def detect(self, image: Image.Image) -> Dict[str, Any]:
        """
        Detect objects in an image.
        
        Args:
            image: PIL Image object
        
        Returns:
            Dict containing:
                - detected_objects: List of detected object names
                - detections: List of detection details (class, confidence, bbox)
                - object_counts: Count of each object type
                - total_objects: Total number of detected objects
        """
        if self.model is None:
            return {
                "detected_objects": [],
                "detections": [],
                "object_counts": {},
                "total_objects": 0,
                "error": "Model not loaded"
            }
        
        try:
            # Save image to temp file for YOLO processing
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                image.save(tmp.name, format="JPEG")
                tmp_path = tmp.name
            
            # Run inference
            results = self.model(tmp_path, conf=self.conf_threshold, verbose=False, iou=0.5)
            
            # Clean up temp file
            Path(tmp_path).unlink(missing_ok=True)
            
            # Process results
            detected_objects = []
            detections = []
            
            for result in results:
                for box in result.boxes:
                    class_id = int(box.cls.item())
                    confidence = float(box.conf.item())
                    
                    if confidence >= self.conf_threshold:
                        # Get class name from our mapping or model's names
                        if class_id in self.CLASS_NAMES:
                            class_name = self.CLASS_NAMES[class_id]
                        elif hasattr(result, 'names') and class_id in result.names:
                            class_name = result.names[class_id]
                        else:
                            class_name = f"class_{class_id}"
                        
                        detected_objects.append(class_name)
                        
                        # Get bounding box
                        bbox = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                        
                        detections.append({
                            "class": class_name,
                            "class_id": class_id,
                            "confidence": round(confidence, 4),
                            "bbox": {
                                "x1": round(bbox[0], 2),
                                "y1": round(bbox[1], 2),
                                "x2": round(bbox[2], 2),
                                "y2": round(bbox[3], 2)
                            }
                        })
            
            # Count objects
            object_counts = dict(Counter(detected_objects))
            
            result = {
                "detected_objects": list(set(detected_objects)),
                "detections": detections,
                "object_counts": object_counts,
                "total_objects": len(detections)
            }
            
            logger.info(f"Object detection: found {len(detections)} objects - {object_counts}")
            
            return result
            
        except Exception as e:
            logger.error(f"Object detection error: {str(e)}")
            return {
                "detected_objects": [],
                "detections": [],
                "object_counts": {},
                "total_objects": 0,
                "error": str(e)
            }
    
    def compare_delivery_return(
        self, 
        delivery_image: Image.Image, 
        return_image: Image.Image
    ) -> Dict[str, Any]:
        """
        Compare objects between delivery and return images.
        
        Args:
            delivery_image: PIL Image of delivery
            return_image: PIL Image of return
        
        Returns:
            Comparison result with missing objects and fraud determination
        """
        delivery_result = self.detect(delivery_image)
        return_result = self.detect(return_image)
        
        delivery_counts = Counter(delivery_result.get("detected_objects", []))
        return_counts = Counter(return_result.get("detected_objects", []))
        
        # Find missing objects
        missing_objects = []
        for obj, count in delivery_counts.items():
            return_count = return_counts.get(obj, 0)
            if return_count < count:
                missing_objects.extend([obj] * (count - return_count))
        
        # Determine fraud
        is_fraud = len(missing_objects) > 0
        
        return {
            "delivery_objects": dict(delivery_counts),
            "return_objects": dict(return_counts),
            "missing_objects": list(set(missing_objects)),
            "missing_counts": dict(Counter(missing_objects)),
            "is_fraud": is_fraud,
            "decision": "FRAUD" if is_fraud else "ACCEPT",
            "reason": f"Missing items: {dict(Counter(missing_objects))}" if is_fraud else "All items present"
        }
