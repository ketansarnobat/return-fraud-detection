"""Inference module for single product fraud detection."""

import logging
from pathlib import Path
from typing import Dict, Optional
import json
from datetime import datetime

from config import PipelineConfig
from utils import setup_logging
from pipeline import FraudDetectionPipeline

logger = logging.getLogger(__name__)


class FraudDetectionInference:
    """Inference interface for fraud detection."""
    
    def __init__(self, config_path: str, use_trained_model: bool = True):
        """
        Initialize inference.
        
        Args:
            config_path: Path to configuration YAML file
            use_trained_model: Whether to use trained model if available
        """
        self.config = PipelineConfig.from_yaml(config_path)
        self.pipeline = FraudDetectionPipeline(self.config)
        self.use_trained_model = use_trained_model
        
        # Check for trained model
        self.trained_model_path = Path("results/models/best_model.pth")
        if use_trained_model and self.trained_model_path.exists():
            logger.info(f"Using trained model from {self.trained_model_path}")
        else:
            logger.info("Using pre-trained DINOv2 (no custom training weights found)")
        
        logger.info("Inference engine initialized")
    
    def check_product(
        self,
        product_id: str,
        delivery_images: Dict[str, str],
        return_images: Dict[str, str],
        save_result: bool = True
    ) -> Dict:
        """
        Check if a returned product matches the originally delivered product.
        
        Args:
            product_id: Unique product identifier
            delivery_images: Dict mapping angle to delivery image path
                Example: {'top': '/path/to/top.png', 'bottom': '/path/to/bottom.png', ...}
            return_images: Dict mapping angle to return image path
            save_result: Whether to save result to file
        
        Returns:
            Detection result containing:
                - product_id: Product identifier
                - fraud_status: 'genuine', 'suspicious', or 'fraudulent'
                - overall_similarity: Confidence score (0-1)
                - angle_similarities: Per-angle similarity scores
                - confidence: Detection confidence
                - flagged_angles: Angles with low similarity
                - timestamp: When check was performed
        """
        logger.info(f"Checking product: {product_id}")
        
        # Validate inputs
        self._validate_image_paths(delivery_images)
        self._validate_image_paths(return_images)
        
        # Run detection
        result = self.pipeline.detect_fraud_single_pair(
            delivery_image_paths=delivery_images,
            return_image_paths=return_images,
            product_id=product_id
        )
        
        # Add timestamp
        result['timestamp'] = datetime.now().isoformat()
        
        # Save result if requested
        if save_result:
            self._save_result(product_id, result)
        
        return result
    
    def batch_check(
        self,
        products: Dict[str, Dict],
        save_results: bool = True
    ) -> Dict:
        """
        Check multiple products.
        
        Args:
            products: Dict mapping product_id to detection request
                Example:
                {
                    'product_001': {
                        'delivery_images': {'top': '/path/to/top.png', ...},
                        'return_images': {'top': '/path/to/top.png', ...}
                    },
                    ...
                }
            save_results: Whether to save results to file
        
        Returns:
            Dict containing:
                - results: List of individual results
                - summary: Batch statistics
        """
        logger.info(f"Batch checking {len(products)} products")
        
        results = []
        for product_id, request in products.items():
            result = self.check_product(
                product_id=product_id,
                delivery_images=request['delivery_images'],
                return_images=request['return_images'],
                save_result=False
            )
            results.append(result)
        
        # Calculate summary
        summary = self._calculate_batch_summary(results)
        
        batch_result = {
            'batch_size': len(products),
            'timestamp': datetime.now().isoformat(),
            'summary': summary,
            'results': results
        }
        
        # Save if requested
        if save_results:
            self._save_batch_results(batch_result)
        
        return batch_result
    
    def _validate_image_paths(self, images: Dict[str, str]) -> None:
        """Validate that all image paths exist."""
        missing = []
        for angle, path in images.items():
            if not Path(path).exists():
                missing.append(f"{angle}: {path}")
        
        if missing:
            raise FileNotFoundError(f"Missing image files:\n" + "\n".join(missing))
    
    def _save_result(self, product_id: str, result: Dict) -> None:
        """Save single result to file."""
        result_dir = self.pipeline.output_dirs['results']
        result_file = result_dir / f"{product_id}_result.json"
        
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        logger.info(f"Saved result to {result_file}")
    
    def _save_batch_results(self, batch_result: Dict) -> None:
        """Save batch results to file."""
        result_dir = self.pipeline.output_dirs['results']
        result_file = result_dir / f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(result_file, 'w') as f:
            json.dump(batch_result, f, indent=2)
        
        logger.info(f"Saved batch results to {result_file}")
    
    def _calculate_batch_summary(self, results: list) -> Dict:
        """Calculate summary statistics for batch."""
        if not results:
            return {}
        
        statuses = [r['fraud_status'] for r in results]
        similarities = [r['overall_similarity'] for r in results]
        
        return {
            'total_products': len(results),
            'genuine': sum(1 for s in statuses if s == 'genuine'),
            'suspicious': sum(1 for s in statuses if s == 'suspicious'),
            'fraudulent': sum(1 for s in statuses if s == 'fraudulent'),
            'avg_similarity': sum(similarities) / len(similarities),
            'min_similarity': min(similarities),
            'max_similarity': max(similarities)
        }


def example_single_check():
    """Example: Check a single product."""
    setup_logging("INFO")
    
    inference = FraudDetectionInference("config.yaml")
    
    # Example product paths
    delivery_images = {
        'top': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/top.png',
        'bottom': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/bottom.png',
        'front': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/front.png',
        'back': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/back.png',
        'left': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/left.png',
        'right': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/top.png',
    }
    
    return_images = {
        'top': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/top.png',
        'bottom': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/bottom.png',
        'front': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/front.png',
        'back': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/back.png',
        'left': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/left.png',
        'right': 'c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/top.png',
    }
    
    result = inference.check_product(
        product_id="product_001",
        delivery_images=delivery_images,
        return_images=return_images
    )
    
    print("\n" + "="*50)
    print("FRAUD DETECTION RESULT")
    print("="*50)
    print(f"Product ID: {result['product_id']}")
    print(f"Status: {result['fraud_status'].upper()}")
    print(f"Overall Similarity: {result['overall_similarity']:.4f}")
    print(f"Confidence: {result['confidence']:.2%}")
    print(f"\nPer-Angle Similarities:")
    for angle, sim in result['angle_similarities'].items():
        print(f"  {angle}: {sim:.4f}")
    if result['flagged_angles']:
        print(f"\nFlagged Angles: {', '.join(result['flagged_angles'])}")
    print("="*50 + "\n")


if __name__ == "__main__":
    example_single_check()
