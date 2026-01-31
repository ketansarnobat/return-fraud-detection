"""Utility functions for fraud detection pipeline."""

import logging
import torch
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, Optional
import cv2
from PIL import Image
import torchvision.transforms as transforms

logger = logging.getLogger(__name__)


def setup_logging(log_level: str = "INFO") -> None:
    """Setup logging configuration."""
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def get_device(use_gpu: bool = True, gpu_device: int = 0) -> torch.device:
    """Get torch device (GPU or CPU)."""
    if use_gpu and torch.cuda.is_available():
        device = torch.device(f'cuda:{gpu_device}')
        logger.info(f"Using GPU: {torch.cuda.get_device_name(gpu_device)}")
    else:
        device = torch.device('cpu')
        logger.info("Using CPU")
    return device


def create_image_transform(image_size: int = 518, 
                          mean: list = None, 
                          std: list = None,
                          normalize: bool = True) -> transforms.Compose:
    """Create image transformation pipeline."""
    if mean is None:
        mean = [0.485, 0.456, 0.406]
    if std is None:
        std = [0.229, 0.224, 0.225]
    
    transform_list = [
        transforms.Resize((image_size, image_size), interpolation=Image.BICUBIC),
        transforms.ToTensor(),
    ]
    
    if normalize:
        transform_list.append(transforms.Normalize(mean=mean, std=std))
    
    return transforms.Compose(transform_list)


def load_image(image_path: str, transform: transforms.Compose) -> torch.Tensor:
    """Load and transform image."""
    try:
        image = Image.open(image_path).convert('RGB')
        return transform(image)
    except Exception as e:
        logger.error(f"Error loading image {image_path}: {e}")
        raise


def cosine_similarity(features1: np.ndarray, features2: np.ndarray) -> float:
    """Compute cosine similarity between two feature vectors."""
    # Normalize features
    norm1 = np.linalg.norm(features1)
    norm2 = np.linalg.norm(features2)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    features1_normalized = features1 / norm1
    features2_normalized = features2 / norm2
    
    return float(np.dot(features1_normalized, features2_normalized))


def euclidean_distance(features1: np.ndarray, features2: np.ndarray) -> float:
    """Compute Euclidean distance between two feature vectors."""
    return float(np.linalg.norm(features1 - features2))


def compute_similarity(features1: np.ndarray, 
                      features2: np.ndarray, 
                      metric: str = "cosine") -> float:
    """Compute similarity/distance metric between feature vectors."""
    if metric == "cosine":
        return cosine_similarity(features1, features2)
    elif metric == "euclidean":
        # Normalize euclidean distance to [0, 1] range
        dist = euclidean_distance(features1, features2)
        # Use inverse exponential to convert distance to similarity
        return float(np.exp(-dist / 2.0))
    else:
        raise ValueError(f"Unknown metric: {metric}")


def aggregate_similarities(similarities: Dict[str, float], 
                          weights: Dict[str, float],
                          method: str = "mean") -> float:
    """Aggregate similarities across multiple angles."""
    weighted_sims = []
    total_weight = 0
    
    for angle, similarity in similarities.items():
        weight = weights.get(angle, 1.0)
        weighted_sims.append(similarity * weight)
        total_weight += weight
    
    if method == "mean":
        return sum(weighted_sims) / total_weight if total_weight > 0 else 0.0
    elif method == "min":
        return min(weighted_sims) if weighted_sims else 0.0
    elif method == "max":
        return max(weighted_sims) if weighted_sims else 0.0
    else:
        raise ValueError(f"Unknown aggregation method: {method}")


def create_output_dirs(output_dir: str) -> Dict[str, Path]:
    """Create output directories."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    dirs = {
        'results': output_path / 'results',
        'features': output_path / 'features',
        'visualizations': output_path / 'visualizations',
        'reports': output_path / 'reports'
    }
    
    for dir_path in dirs.values():
        dir_path.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Created output directories in {output_path}")
    return dirs


class FeatureCache:
    """Cache for pre-computed features."""
    
    def __init__(self, cache_file: Optional[str] = None):
        """Initialize feature cache."""
        self.cache = {}
        self.cache_file = cache_file
        if cache_file and Path(cache_file).exists():
            self.load(cache_file)
    
    def get(self, key: str) -> Optional[np.ndarray]:
        """Get cached feature."""
        return self.cache.get(key)
    
    def set(self, key: str, feature: np.ndarray) -> None:
        """Cache feature."""
        self.cache[key] = feature
    
    def save(self, filepath: str) -> None:
        """Save cache to file."""
        np.save(filepath, self.cache)
        logger.info(f"Saved feature cache to {filepath}")
    
    def load(self, filepath: str) -> None:
        """Load cache from file."""
        try:
            loaded = np.load(filepath, allow_pickle=True).item()
            self.cache.update(loaded)
            logger.info(f"Loaded feature cache from {filepath}")
        except Exception as e:
            logger.warning(f"Could not load cache from {filepath}: {e}")
