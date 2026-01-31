"""Configuration management for fraud detection pipeline."""

import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class ModelConfig:
    """Model configuration."""
    name: str = "dinov2_vitb14"
    pretrained: bool = True
    feature_dim: int = 768


@dataclass
class DataConfig:
    """Data configuration."""
    dataset_root: str = "fraud_detection_dataset"
    delivery_dir: str = "delivery"
    return_dir: str = "return"
    image_extensions: List[str] = field(default_factory=lambda: [".png", ".jpg", ".jpeg"])
    angles: List[str] = field(default_factory=lambda: ["top", "bottom", "left", "right", "front", "back"])


@dataclass
class ProcessingConfig:
    """Image processing configuration."""
    image_size: int = 518
    normalize: bool = True
    mean: List[float] = field(default_factory=lambda: [0.485, 0.456, 0.406])
    std: List[float] = field(default_factory=lambda: [0.229, 0.224, 0.225])


@dataclass
class ThresholdConfig:
    """Fraud detection threshold configuration."""
    fraud_detection: float = 0.7
    warning_threshold: float = 0.75
    confidence_threshold: float = 0.85


@dataclass
class ComparisonConfig:
    """Comparison metric configuration."""
    metric: str = "cosine"
    aggregate_method: str = "mean"
    angle_weights: Dict[str, float] = field(default_factory=lambda: {
        "top": 1.0,
        "bottom": 1.0,
        "left": 0.9,
        "right": 0.9,
        "front": 1.2,
        "back": 1.2
    })


@dataclass
class OutputConfig:
    """Output configuration."""
    results_dir: str = "./results"
    save_features: bool = True
    save_visualizations: bool = True
    log_level: str = "INFO"


@dataclass
class DeviceConfig:
    """Device configuration."""
    use_gpu: bool = True
    gpu_device: int = 0


@dataclass
class BatchConfig:
    """Batch processing configuration."""
    batch_size: int = 32
    num_workers: int = 4


@dataclass
class PipelineConfig:
    """Complete pipeline configuration."""
    model: ModelConfig = field(default_factory=ModelConfig)
    data: DataConfig = field(default_factory=DataConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    comparison: ComparisonConfig = field(default_factory=ComparisonConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    device: DeviceConfig = field(default_factory=DeviceConfig)
    batch: BatchConfig = field(default_factory=BatchConfig)

    @classmethod
    def from_yaml(cls, config_path: str) -> "PipelineConfig":
        """Load configuration from YAML file."""
        with open(config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        
        return cls(
            model=ModelConfig(**config_dict.get('model', {})),
            data=DataConfig(**config_dict.get('data', {})),
            processing=ProcessingConfig(**config_dict.get('processing', {})),
            thresholds=ThresholdConfig(**config_dict.get('thresholds', {})),
            comparison=ComparisonConfig(**config_dict.get('comparison', {})),
            output=OutputConfig(**config_dict.get('output', {})),
            device=DeviceConfig(**config_dict.get('device', {})),
            batch=BatchConfig(**config_dict.get('batch', {})),
        )

    def to_dict(self) -> Dict:
        """Convert config to dictionary."""
        return {
            'model': {
                'name': self.model.name,
                'pretrained': self.model.pretrained,
                'feature_dim': self.model.feature_dim
            },
            'data': {
                'dataset_root': self.data.dataset_root,
                'angles': self.data.angles
            },
            'thresholds': {
                'fraud_detection': self.thresholds.fraud_detection,
                'warning_threshold': self.thresholds.warning_threshold,
                'confidence_threshold': self.thresholds.confidence_threshold
            }
        }
