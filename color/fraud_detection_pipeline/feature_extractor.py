"""DINOv2 feature extractor for fraud detection."""

import logging
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, Optional
import numpy as np
from pathlib import Path

logger = logging.getLogger(__name__)


class DINOv2FeatureExtractor:
    """Feature extractor using DINOv2 pretrained model."""
    
    AVAILABLE_MODELS = {
        "dinov2_vits14": {"feature_dim": 384, "patch_size": 14},
        "dinov2_vitb14": {"feature_dim": 768, "patch_size": 14},
        "dinov2_vitl14": {"feature_dim": 1024, "patch_size": 14},
        "dinov2_vitg14": {"feature_dim": 1536, "patch_size": 14},
    }
    
    def __init__(
        self,
        model_name: str = "dinov2_vitb14",
        device: torch.device = None,
        pretrained: bool = True
    ):
        """
        Initialize DINOv2 feature extractor.
        
        Args:
            model_name: Name of DINOv2 model to use
            device: Device to run model on (GPU/CPU)
            pretrained: Whether to use pretrained weights
        """
        if model_name not in self.AVAILABLE_MODELS:
            raise ValueError(f"Unknown model: {model_name}. Available: {list(self.AVAILABLE_MODELS.keys())}")
        
        self.model_name = model_name
        self.device = device or torch.device('cpu')
        self.feature_dim = self.AVAILABLE_MODELS[model_name]["feature_dim"]
        
        logger.info(f"Loading {model_name} with feature dim {self.feature_dim}")
        
        # Load pretrained model from torch hub
        self.model = torch.hub.load(
            'facebookresearch/dinov2',
            model_name
        )
        self.model = self.model.to(self.device)
        self.model.eval()
        
        logger.info(f"Model loaded on {self.device}")
    
    def extract_features(self, images: torch.Tensor) -> np.ndarray:
        """
        Extract features from batch of images.
        
        Args:
            images: Batch of images (B, C, H, W)
        
        Returns:
            Feature matrix (B, feature_dim)
        """
        with torch.no_grad():
            images = images.to(self.device)
            
            # Extract features
            features = self.model.forward_features(images)
            
            # Get class token features (CLS token)
            cls_features = features['x_norm_clstoken']  # (B, feature_dim)
            
            return cls_features.cpu().numpy()
    
    def extract_patch_features(self, images: torch.Tensor) -> np.ndarray:
        """
        Extract patch features from images.
        
        Args:
            images: Batch of images (B, C, H, W)
        
        Returns:
            Patch feature matrix (B, num_patches, feature_dim)
        """
        with torch.no_grad():
            images = images.to(self.device)
            
            # Extract features
            features = self.model.forward_features(images)
            
            # Get patch features (excluding CLS token)
            patch_features = features['x_norm_patchtokens']  # (B, num_patches, feature_dim)
            
            return patch_features.cpu().numpy()
    
    def get_feature_dim(self) -> int:
        """Return feature dimension."""
        return self.feature_dim
    
    @property
    def supported_models(self) -> Dict[str, Dict]:
        """Return information about supported models."""
        return self.AVAILABLE_MODELS.copy()


class MultiAngleFeatureExtractor:
    """Extract and aggregate features from multiple image angles."""
    
    def __init__(
        self,
        feature_extractor: DINOv2FeatureExtractor,
        aggregation_method: str = "mean"
    ):
        """
        Initialize multi-angle feature extractor.
        
        Args:
            feature_extractor: Base feature extractor
            aggregation_method: How to aggregate features ('mean', 'concat', 'max')
        """
        self.feature_extractor = feature_extractor
        self.aggregation_method = aggregation_method
    
    def extract_and_aggregate(self, angle_images: Dict[str, torch.Tensor]) -> np.ndarray:
        """
        Extract and aggregate features from multiple angles.
        
        Args:
            angle_images: Dict mapping angle name to image tensor
        
        Returns:
            Aggregated feature vector
        """
        features_list = []
        angles_list = []
        
        for angle, image in angle_images.items():
            if image is None:
                continue
            
            # Ensure image has batch dimension
            if image.dim() == 3:
                image = image.unsqueeze(0)
            
            # Extract features
            features = self.feature_extractor.extract_features(image)
            features_list.append(features[0])  # Take first (only) item from batch
            angles_list.append(angle)
        
        if not features_list:
            raise ValueError("No valid images provided")
        
        # Aggregate features
        if self.aggregation_method == "mean":
            aggregated = np.mean(features_list, axis=0)
        elif self.aggregation_method == "max":
            aggregated = np.max(features_list, axis=0)
        elif self.aggregation_method == "concat":
            aggregated = np.concatenate(features_list, axis=0)
        else:
            raise ValueError(f"Unknown aggregation method: {self.aggregation_method}")
        
        return aggregated
    
    def extract_angles_separately(self, angle_images: Dict[str, torch.Tensor]) -> Dict[str, np.ndarray]:
        """
        Extract features for each angle separately.
        
        Args:
            angle_images: Dict mapping angle name to image tensor
        
        Returns:
            Dict mapping angle name to feature vector
        """
        angle_features = {}
        
        for angle, image in angle_images.items():
            if image is None:
                continue
            
            # Ensure image has batch dimension
            if image.dim() == 3:
                image = image.unsqueeze(0)
            
            # Extract features
            features = self.feature_extractor.extract_features(image)
            angle_features[angle] = features[0]  # Take first (only) item from batch
        
        return angle_features
