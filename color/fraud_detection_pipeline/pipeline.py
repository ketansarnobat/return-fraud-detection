"""Main fraud detection pipeline."""

import logging
import torch
import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
from tqdm import tqdm

from config import PipelineConfig
from utils import (
    get_device, 
    create_image_transform, 
    create_output_dirs,
    FeatureCache
)
from data_loader import ProductPairDataset, create_product_pair_dataloader
from feature_extractor import DINOv2FeatureExtractor, MultiAngleFeatureExtractor
from fraud_detector import FraudDetector, FraudStatus

logger = logging.getLogger(__name__)


class FraudDetectionPipeline:
    """Complete fraud detection pipeline."""
    
    def __init__(self, config: PipelineConfig):
        """
        Initialize pipeline.
        
        Args:
            config: Pipeline configuration
        """
        self.config = config
        
        # Setup device
        self.device = get_device(
            use_gpu=config.device.use_gpu,
            gpu_device=config.device.gpu_device
        )
        
        # Create image transform
        self.transform = create_image_transform(
            image_size=config.processing.image_size,
            mean=config.processing.mean,
            std=config.processing.std,
            normalize=config.processing.normalize
        )
        
        # Initialize feature extractor
        logger.info("Initializing DINOv2 feature extractor...")
        self.feature_extractor = DINOv2FeatureExtractor(
            model_name=config.model.name,
            device=self.device,
            pretrained=config.model.pretrained
        )
        
        # Initialize multi-angle feature extractor
        self.multi_angle_extractor = MultiAngleFeatureExtractor(
            feature_extractor=self.feature_extractor,
            aggregation_method=config.comparison.aggregate_method
        )
        
        # Initialize fraud detector
        self.fraud_detector = FraudDetector(
            feature_extractor=self.multi_angle_extractor,
            fraud_threshold=config.thresholds.fraud_detection,
            warning_threshold=config.thresholds.warning_threshold,
            metric=config.comparison.metric,
            angle_weights=config.comparison.angle_weights,
            aggregate_method=config.comparison.aggregate_method
        )
        
        # Create output directories
        self.output_dirs = create_output_dirs(config.output.results_dir)
        
        # Initialize feature cache
        cache_file = None
        if config.output.save_features:
            cache_file = str(self.output_dirs['features'] / 'feature_cache.npy')
        self.feature_cache = FeatureCache(cache_file=cache_file)
        
        logger.info("Pipeline initialized successfully")
    
    def run(self, batch_size: int = 1) -> List[Dict]:
        """
        Run complete fraud detection pipeline.
        
        Args:
            batch_size: Batch size for processing
        
        Returns:
            List of comparison results as dictionaries
        """
        logger.info("Starting fraud detection pipeline...")
        
        # Create dataset and dataloader
        dataloader = create_product_pair_dataloader(
            dataset_root=self.config.data.dataset_root,
            delivery_dir=self.config.data.delivery_dir,
            return_dir=self.config.data.return_dir,
            angles=self.config.data.angles,
            transform=self.transform,
            batch_size=batch_size,
            num_workers=self.config.batch.num_workers
        )
        
        all_results = []
        
        # Process batches
        pbar = tqdm(dataloader, desc="Processing products")
        for batch in pbar:
            batch_results = self._process_batch(batch)
            all_results.extend(batch_results)
        
        logger.info(f"Processed {len(all_results)} products")
        
        # Save results
        self._save_results(all_results)
        
        # Print statistics
        self._print_statistics(all_results)
        
        return all_results
    
    def _process_batch(self, batch: Dict) -> List[Dict]:
        """Process single batch of product pairs."""
        results = []
        
        product_ids = batch['product_id']
        delivery_images_dict = batch['delivery_images']
        return_images_dict = batch['return_images']
        
        # Handle both single item and batch
        if not isinstance(product_ids, (list, tuple)):
            product_ids = [product_ids]
        
        for i, product_id in enumerate(product_ids):
            # Extract delivery images for this product
            delivery_images = {}
            for angle in self.config.data.angles:
                if angle in delivery_images_dict and delivery_images_dict[angle] is not None:
                    if isinstance(delivery_images_dict[angle], (list, tuple)):
                        delivery_images[angle] = delivery_images_dict[angle][i]
                    else:
                        delivery_images[angle] = delivery_images_dict[angle]
            
            # Extract return images for this product
            return_images = {}
            for angle in self.config.data.angles:
                if angle in return_images_dict and return_images_dict[angle] is not None:
                    if isinstance(return_images_dict[angle], (list, tuple)):
                        return_images[angle] = return_images_dict[angle][i]
                    else:
                        return_images[angle] = return_images_dict[angle]
            
            # Extract features
            delivery_features = self._extract_features(
                product_id, delivery_images, is_delivery=True
            )
            return_features = self._extract_features(
                product_id, return_images, is_delivery=False
            )
            
            # Compare products
            comparison_result = self.fraud_detector.compare_product(
                product_id, delivery_features, return_features
            )
            
            results.append(comparison_result.to_dict())
        
        return results
    
    def _extract_features(
        self,
        product_id: str,
        images: Dict[str, torch.Tensor],
        is_delivery: bool = True
    ) -> Dict[str, torch.Tensor]:
        """Extract features for product images."""
        cache_prefix = f"delivery_{product_id}" if is_delivery else f"return_{product_id}"
        features = {}
        
        for angle, image_tensor in images.items():
            cache_key = f"{cache_prefix}_{angle}"
            
            # Check cache
            cached = self.feature_cache.get(cache_key)
            if cached is not None:
                features[angle] = cached
                continue
            
            # Extract features
            if image_tensor.dim() == 3:
                image_tensor = image_tensor.unsqueeze(0)
            
            with torch.no_grad():
                feat = self.feature_extractor.extract_features(image_tensor)
                # feat is already numpy array from extract_features
                feat = feat[0] if isinstance(feat, np.ndarray) else feat[0].cpu().numpy()
            
            features[angle] = feat
            
            # Cache features
            self.feature_cache.set(cache_key, feat)
        
        return features
    
    def _save_results(self, results: List[Dict]) -> None:
        """Save results to JSON file."""
        output_file = self.output_dirs['results'] / 'fraud_detection_results.json'
        
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"Saved results to {output_file}")
        
        # Save feature cache
        if self.config.output.save_features:
            cache_file = self.output_dirs['features'] / 'feature_cache.npy'
            self.feature_cache.save(str(cache_file))
    
    def _print_statistics(self, results: List[Dict]) -> None:
        """Print detection statistics."""
        stats = self._calculate_statistics(results)
        
        logger.info("\n" + "="*50)
        logger.info("FRAUD DETECTION SUMMARY")
        logger.info("="*50)
        logger.info(f"Total Products: {stats['total']}")
        logger.info(f"Genuine: {stats['genuine']} ({stats['genuine_rate']:.1%})")
        logger.info(f"Suspicious: {stats['suspicious']} ({stats['suspicious_rate']:.1%})")
        logger.info(f"Fraudulent: {stats['fraudulent']} ({stats['fraudulent_rate']:.1%})")
        logger.info(f"\nAverage Similarity: {stats['avg_similarity']:.4f}")
        logger.info(f"Min Similarity: {stats['min_similarity']:.4f}")
        logger.info(f"Max Similarity: {stats['max_similarity']:.4f}")
        logger.info("="*50 + "\n")
    
    def _calculate_statistics(self, results: List[Dict]) -> Dict:
        """Calculate statistics from results."""
        if not results:
            return {}
        
        genuine = sum(1 for r in results if r['fraud_status'] == FraudStatus.GENUINE.value)
        suspicious = sum(1 for r in results if r['fraud_status'] == FraudStatus.SUSPICIOUS.value)
        fraudulent = sum(1 for r in results if r['fraud_status'] == FraudStatus.FRAUDULENT.value)
        
        similarities = [r['overall_similarity'] for r in results]
        
        return {
            'total': len(results),
            'genuine': genuine,
            'suspicious': suspicious,
            'fraudulent': fraudulent,
            'genuine_rate': genuine / len(results),
            'suspicious_rate': suspicious / len(results),
            'fraudulent_rate': fraudulent / len(results),
            'avg_similarity': sum(similarities) / len(similarities),
            'min_similarity': min(similarities),
            'max_similarity': max(similarities)
        }
    
    def detect_fraud_single_pair(
        self,
        delivery_image_paths: Dict[str, str],
        return_image_paths: Dict[str, str],
        product_id: str = "custom_product"
    ) -> Dict:
        """
        Detect fraud for a single delivery-return pair.
        
        Args:
            delivery_image_paths: Dict mapping angle to delivery image path
            return_image_paths: Dict mapping angle to return image path
            product_id: Product identifier
        
        Returns:
            Comparison result dictionary
        """
        # Load and transform images
        delivery_images = {}
        for angle, path in delivery_image_paths.items():
            if Path(path).exists():
                try:
                    from PIL import Image
                    img = Image.open(path).convert('RGB')
                    delivery_images[angle] = self.transform(img)
                except Exception as e:
                    logger.error(f"Error loading delivery image {path}: {e}")
        
        return_images = {}
        for angle, path in return_image_paths.items():
            if Path(path).exists():
                try:
                    from PIL import Image
                    img = Image.open(path).convert('RGB')
                    return_images[angle] = self.transform(img)
                except Exception as e:
                    logger.error(f"Error loading return image {path}: {e}")
        
        # Extract features
        delivery_features = self._extract_features(product_id, delivery_images, is_delivery=True)
        return_features = self._extract_features(product_id, return_images, is_delivery=False)
        
        # Compare
        result = self.fraud_detector.compare_product(
            product_id, delivery_features, return_features
        )
        
        return result.to_dict()
