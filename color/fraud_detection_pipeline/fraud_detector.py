"""Fraud detection module."""

import logging
from typing import Dict, List, Tuple, Optional
import numpy as np
from dataclasses import dataclass
from enum import Enum

from feature_extractor import DINOv2FeatureExtractor, MultiAngleFeatureExtractor
from utils import compute_similarity, aggregate_similarities

logger = logging.getLogger(__name__)


class FraudStatus(Enum):
    """Fraud detection status."""
    GENUINE = "genuine"
    SUSPICIOUS = "suspicious"
    FRAUDULENT = "fraudulent"


@dataclass
class ComparisonResult:
    """Result of comparing delivery vs return product."""
    product_id: str
    overall_similarity: float
    angle_similarities: Dict[str, float]
    fraud_status: FraudStatus
    confidence: float
    flagged_angles: List[str]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'product_id': self.product_id,
            'overall_similarity': float(self.overall_similarity),
            'angle_similarities': {k: float(v) for k, v in self.angle_similarities.items()},
            'fraud_status': self.fraud_status.value,
            'confidence': float(self.confidence),
            'flagged_angles': self.flagged_angles
        }


class FraudDetector:
    """Detect fraud by comparing delivery and return product features."""
    
    def __init__(
        self,
        feature_extractor: MultiAngleFeatureExtractor,
        fraud_threshold: float = 0.70,
        warning_threshold: float = 0.75,
        metric: str = "cosine",
        angle_weights: Optional[Dict[str, float]] = None,
        aggregate_method: str = "mean"
    ):
        """
        Initialize fraud detector.
        
        Args:
            feature_extractor: Multi-angle feature extractor
            fraud_threshold: Below this similarity -> FRAUDULENT
            warning_threshold: Between this and fraud_threshold -> SUSPICIOUS
            metric: Similarity metric ('cosine' or 'euclidean')
            angle_weights: Weight for each angle in aggregation
            aggregate_method: How to aggregate similarities ('mean', 'min', 'max')
        """
        self.feature_extractor = feature_extractor
        self.fraud_threshold = fraud_threshold
        self.warning_threshold = warning_threshold
        self.metric = metric
        self.angle_weights = angle_weights or {
            "top": 0.1,
            "bottom": 0.1,
            "left": 0.1,
            "right": 0.1,
            "front": 0.1,
            "back": 0.5
        }
        self.aggregate_method = aggregate_method
        
        logger.info(
            f"Initialized FraudDetector: "
            f"fraud_threshold={fraud_threshold}, "
            f"warning_threshold={warning_threshold}"
        )
    
    def compare_product(
        self,
        product_id: str,
        delivery_images: Dict[str, np.ndarray],
        return_images: Dict[str, np.ndarray]
    ) -> ComparisonResult:
        """
        Compare delivery vs return product using features.
        
        Args:
            product_id: Product identifier
            delivery_images: Features extracted from delivery images (angle -> feature)
            return_images: Features extracted from return images (angle -> feature)
        
        Returns:
            ComparisonResult with fraud status
        """
        angle_similarities = {}
        valid_angles = []
        
        # Compare each angle
        for angle in delivery_images.keys():
            if angle not in return_images:
                logger.warning(f"Missing return image for angle {angle} in product {product_id}")
                continue
            
            delivery_feat = delivery_images[angle]
            return_feat = return_images[angle]
            
            # Compute similarity
            similarity = compute_similarity(delivery_feat, return_feat, metric=self.metric)
            angle_similarities[angle] = similarity
            valid_angles.append(angle)
            
            logger.debug(f"{product_id} - {angle}: {similarity:.4f}")
        
        if not angle_similarities:
            logger.error(f"No valid angle comparisons for product {product_id}")
            return ComparisonResult(
                product_id=product_id,
                overall_similarity=0.0,
                angle_similarities={},
                fraud_status=FraudStatus.FRAUDULENT,
                confidence=1.0,
                flagged_angles=[]
            )
        
        # Aggregate similarities
        overall_similarity = aggregate_similarities(
            angle_similarities,
            self.angle_weights,
            method=self.aggregate_method
        )
        
        # Determine fraud status
        fraud_status, confidence = self._determine_fraud_status(overall_similarity)
        
        # Find flagged angles (low similarity)
        angle_threshold = self.fraud_threshold  # Use same threshold for angles
        flagged_angles = [
            angle for angle, sim in angle_similarities.items() 
            if sim < angle_threshold
        ]
        
        result = ComparisonResult(
            product_id=product_id,
            overall_similarity=overall_similarity,
            angle_similarities=angle_similarities,
            fraud_status=fraud_status,
            confidence=confidence,
            flagged_angles=flagged_angles
        )
        
        logger.info(
            f"Product {product_id}: {fraud_status.value} "
            f"(similarity={overall_similarity:.4f}, confidence={confidence:.4f})"
        )
        
        return result
    
    def _determine_fraud_status(self, similarity: float) -> Tuple[FraudStatus, float]:
        """
        Determine fraud status based on similarity score.
        
        Returns:
            Tuple of (FraudStatus, confidence)
        """
        if similarity < self.fraud_threshold:
            # Fraudulent: similarity is very low
            confidence = 1.0 - (similarity / self.fraud_threshold)
            confidence = min(confidence, 1.0)
            return FraudStatus.FRAUDULENT, confidence
        elif similarity < self.warning_threshold:
            # Suspicious: in warning zone
            confidence = (similarity - self.fraud_threshold) / (self.warning_threshold - self.fraud_threshold)
            return FraudStatus.SUSPICIOUS, confidence
        else:
            # Genuine: high similarity
            confidence = (similarity - self.warning_threshold) / (1.0 - self.warning_threshold)
            confidence = min(confidence, 1.0)
            return FraudStatus.GENUINE, confidence
    
    def compare_batch(
        self,
        comparisons: List[Tuple[str, Dict[str, np.ndarray], Dict[str, np.ndarray]]]
    ) -> List[ComparisonResult]:
        """
        Compare multiple products.
        
        Args:
            comparisons: List of (product_id, delivery_features, return_features) tuples
        
        Returns:
            List of ComparisonResult
        """
        results = []
        for product_id, delivery_feats, return_feats in comparisons:
            result = self.compare_product(product_id, delivery_feats, return_feats)
            results.append(result)
        
        return results
    
    def get_statistics(self, results: List[ComparisonResult]) -> Dict:
        """Get statistics from batch of results."""
        if not results:
            return {}
        
        similarities = [r.overall_similarity for r in results]
        genuine_count = sum(1 for r in results if r.fraud_status == FraudStatus.GENUINE)
        suspicious_count = sum(1 for r in results if r.fraud_status == FraudStatus.SUSPICIOUS)
        fraudulent_count = sum(1 for r in results if r.fraud_status == FraudStatus.FRAUDULENT)
        
        return {
            'total_products': len(results),
            'genuine': genuine_count,
            'suspicious': suspicious_count,
            'fraudulent': fraudulent_count,
            'genuine_rate': genuine_count / len(results),
            'fraud_rate': fraudulent_count / len(results),
            'avg_similarity': float(np.mean(similarities)),
            'min_similarity': float(np.min(similarities)),
            'max_similarity': float(np.max(similarities)),
            'std_similarity': float(np.std(similarities))
        }
