"""
Damage Detection Module
Detects damage in product images using attention-based deep learning model.
"""

import io
import logging
from pathlib import Path
from typing import Dict, Any

import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image

logger = logging.getLogger(__name__)


class ChannelAttention(nn.Module):
    """Squeeze-and-Excitation block for channel attention."""
    
    def __init__(self, in_channels, reduction=16):
        super(ChannelAttention, self).__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)
        
        self.fc = nn.Sequential(
            nn.Linear(in_channels, in_channels // reduction, bias=False),
            nn.ReLU(inplace=True),
            nn.Linear(in_channels // reduction, in_channels, bias=False)
        )
        self.sigmoid = nn.Sigmoid()
    
    def forward(self, x):
        avg_out = self.fc(self.avg_pool(x).view(x.size(0), -1))
        max_out = self.fc(self.max_pool(x).view(x.size(0), -1))
        out = avg_out + max_out
        return self.sigmoid(out).view(x.size(0), x.size(1), 1, 1)


class SpatialAttention(nn.Module):
    """Spatial attention block to focus on important regions."""
    
    def __init__(self, kernel_size=7):
        super(SpatialAttention, self).__init__()
        self.conv1 = nn.Conv2d(2, 1, kernel_size, padding=kernel_size // 2, bias=False)
        self.sigmoid = nn.Sigmoid()
    
    def forward(self, x):
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        x = torch.cat([avg_out, max_out], dim=1)
        x = self.conv1(x)
        return self.sigmoid(x)


class CBAMBlock(nn.Module):
    """Convolutional Block Attention Module (CBAM)."""
    
    def __init__(self, in_channels, reduction=16, kernel_size=7):
        super(CBAMBlock, self).__init__()
        self.channel_attention = ChannelAttention(in_channels, reduction)
        self.spatial_attention = SpatialAttention(kernel_size)
    
    def forward(self, x):
        out = x * self.channel_attention(x)
        out = out * self.spatial_attention(out)
        return out


class EfficientNetWithAttention(nn.Module):
    """EfficientNet with explicit attention mechanism."""
    
    def __init__(self, num_classes=2, device="cuda"):
        super().__init__()
        
        self.backbone = models.efficientnet_b3(
            weights=models.EfficientNet_B3_Weights.IMAGENET1K_V1
        )
        
        self.attention = CBAMBlock(in_channels=1536, reduction=16)
        
        num_features = self.backbone.classifier[1].in_features
        self.classifier = nn.Sequential(
            nn.Dropout(0.4),
            nn.Linear(num_features, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(256, num_classes)
        )
        
        self.to(device)
    
    def forward(self, x):
        x = self.backbone.features(x)
        x = self.attention(x)
        x = self.backbone.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x


class DamageDetector:
    """Detect damage in product images."""
    
    # Default checkpoint path (relative to damage_detection module)
    DEFAULT_CHECKPOINT = Path(__file__).parent.parent / "damage_detection" / "checkpoints" / "best_attention_model.pt"
    
    def __init__(self, checkpoint_path: str = None):
        """
        Initialize damage detector.
        
        Args:
            checkpoint_path: Path to model checkpoint. If None, uses default.
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path else self.DEFAULT_CHECKPOINT
        
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        self.model = None
        self.class_names = ["damage", "no_damage"]
        
        self._load_model()
        
        logger.info(f"DamageDetector initialized on {self.device}")
    
    def _load_model(self):
        """Load the trained model from checkpoint."""
        if self.checkpoint_path.exists():
            try:
                checkpoint = torch.load(self.checkpoint_path, map_location=self.device, weights_only=False)
                self.class_names = checkpoint.get("class_names", ["damage", "no_damage"])
                
                self.model = EfficientNetWithAttention(
                    num_classes=len(self.class_names), 
                    device=self.device
                )
                self.model.load_state_dict(checkpoint["model_state_dict"])
                self.model.eval()
                
                logger.info(f"Loaded damage model from {self.checkpoint_path}")
            except Exception as e:
                logger.warning(f"Could not load checkpoint: {e}. Using base model.")
                self._create_base_model()
        else:
            logger.warning(f"Checkpoint not found at {self.checkpoint_path}. Using base model.")
            self._create_base_model()
    
    def _create_base_model(self):
        """Create base model without trained weights."""
        self.model = EfficientNetWithAttention(num_classes=2, device=self.device)
        self.model.eval()
    
    def detect(self, image: Image.Image) -> Dict[str, Any]:
        """
        Detect damage in an image.
        
        Args:
            image: PIL Image object
        
        Returns:
            Dict containing:
                - damage_score: Probability of damage (0-1)
                - is_damaged: Boolean flag
                - status: "DAMAGED" or "NO DAMAGE"
                - confidence: Confidence percentage
                - label: Class label
        """
        try:
            # Preprocess image
            img_tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            # Run inference
            self.model.eval()
            with torch.no_grad():
                logits = self.model(img_tensor)
                probabilities = torch.softmax(logits, dim=1)
            
            # Get damage probability
            # Note: Model may have learned backwards, so we check class order
            if "no_damage" in self.class_names:
                no_damage_idx = self.class_names.index("no_damage")
                no_damage_prob = probabilities[0, no_damage_idx].item()
                damage_prob = 1 - no_damage_prob
            else:
                damage_prob = probabilities[0, 0].item()
            
            # Determine status
            is_damaged = damage_prob > 0.5
            confidence = max(damage_prob, 1 - damage_prob) * 100
            
            result = {
                "damage_score": round(damage_prob, 4),
                "is_damaged": is_damaged,
                "status": "DAMAGED" if is_damaged else "NO DAMAGE",
                "confidence": round(confidence, 2),
                "label": "damage" if is_damaged else "no_damage"
            }
            
            logger.info(f"Damage detection: score={damage_prob:.4f}, status={result['status']}")
            
            return result
            
        except Exception as e:
            logger.error(f"Damage detection error: {str(e)}")
            return {
                "damage_score": 0.0,
                "is_damaged": False,
                "status": "ERROR",
                "confidence": 0.0,
                "label": "unknown",
                "error": str(e)
            }
