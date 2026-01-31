"""
Fine-tune DINOv2 model for fraud detection on custom dataset.
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import logging
import numpy as np
from pathlib import Path
from tqdm import tqdm
from PIL import Image
import json
from datetime import datetime

from config import PipelineConfig
from utils import setup_logging, get_device, create_image_transform
from feature_extractor import DINOv2FeatureExtractor

# Setup logging
setup_logging("INFO")
logger = logging.getLogger(__name__)


class FraudDetectionTrainDataset(Dataset):
    """Dataset for training fraud detection model."""
    
    def __init__(
        self,
        dataset_root: str,
        delivery_dir: str = "delivery",
        return_dir: str = "return",
        angles: list = None,
        transform=None,
        label_file: str = None
    ):
        """
        Initialize training dataset.
        
        Args:
            dataset_root: Root directory of dataset
            delivery_dir: Delivery images subdirectory
            return_dir: Return images subdirectory
            angles: List of angles to use
            transform: Image transformation pipeline
            label_file: JSON file with fraud labels (optional)
        """
        self.dataset_root = Path(dataset_root)
        self.delivery_dir = self.dataset_root / delivery_dir
        self.return_dir = self.dataset_root / return_dir
        self.angles = angles or ["top", "bottom", "front", "back", "left", "right"]
        self.transform = transform
        
        # Find products
        self.product_ids = self._find_products()
        
        # Load labels if available
        self.labels = {}
        if label_file and Path(label_file).exists():
            with open(label_file, 'r') as f:
                self.labels = json.load(f)
        
        logger.info(f"Found {len(self.product_ids)} products")
        logger.info(f"Loaded {len(self.labels)} labels")
    
    def _find_products(self) -> list:
        """Find all product directories."""
        delivery_products = {d.name for d in self.delivery_dir.iterdir() if d.is_dir()}
        return_products = {d.name for d in self.return_dir.iterdir() if d.is_dir()}
        
        # Return intersection (products with both delivery and return)
        matching = delivery_products & return_products
        return sorted(list(matching))
    
    def __len__(self) -> int:
        return len(self.product_ids)
    
    def __getitem__(self, idx: int) -> dict:
        """Get training sample."""
        product_id = self.product_ids[idx]
        
        # Load delivery images
        delivery_images = self._load_angle_images(
            self.delivery_dir / product_id
        )
        
        # Load return images
        return_images = self._load_angle_images(
            self.return_dir / product_id
        )
        
        # Get label (if available, assume genuine by default)
        label = self.labels.get(product_id, 1)  # 1 = genuine, 0 = fraudulent
        
        return {
            'product_id': product_id,
            'delivery_images': delivery_images,
            'return_images': return_images,
            'label': torch.tensor(label, dtype=torch.float32),
            'angle_count': len(delivery_images)  # Track number of angles
        }
    
    def _load_angle_images(self, product_dir: Path) -> dict:
        """Load images for all angles."""
        images = {}
        for angle in self.angles:
            image_path = product_dir / f"{angle}.png"
            if image_path.exists():
                try:
                    img = Image.open(image_path).convert('RGB')
                    if self.transform:
                        images[angle] = self.transform(img)
                    else:
                        images[angle] = img
                except Exception as e:
                    logger.warning(f"Error loading {image_path}: {e}")
            else:
                logger.warning(f"Missing image: {image_path}")
        
        return images


class FraudDetectionModel(nn.Module):
    """Fraud detection model using DINOv2 features."""
    
    def __init__(self, feature_extractor: DINOv2FeatureExtractor, feature_dim: int = 768):
        """
        Initialize model.
        
        Args:
            feature_extractor: DINOv2 feature extractor
            feature_dim: Dimension of features
        """
        super().__init__()
        self.feature_extractor = feature_extractor
        self.feature_dim = feature_dim
        
        # Trainable comparison head
        self.comparison_head = nn.Sequential(
            nn.Linear(feature_dim * 2, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 1)
        )
        
        logger.info(f"Initialized model with feature_dim={feature_dim}")
    
    def extract_features(self, images: dict) -> torch.Tensor:
        """Extract and aggregate features from multi-angle images."""
        features_list = []
        
        for angle, image_tensor in images.items():
            if image_tensor is None:
                continue
                
            if image_tensor.dim() == 3:
                image_tensor = image_tensor.unsqueeze(0)
            
            with torch.no_grad():
                feat = self.feature_extractor.extract_features(image_tensor)
                if isinstance(feat, np.ndarray):
                    feat = torch.from_numpy(feat).float()
                if feat.dim() > 1:
                    feat = feat[0]
                features_list.append(feat)
        
        if features_list:
            # Mean aggregation across angles
            stacked = torch.stack(features_list, dim=0)
            return torch.mean(stacked, dim=0)
        else:
            return torch.zeros(self.feature_dim)
    
    def forward(self, delivery_images: dict, return_images: dict) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            delivery_images: Dict of delivery image tensors
            return_images: Dict of return image tensors
        
        Returns:
            Fraud probability logits
        """
        # Extract features
        delivery_features = self.extract_features(delivery_images)
        return_features = self.extract_features(return_images)
        
        # Ensure features are on correct device
        device = next(self.comparison_head.parameters()).device
        delivery_features = delivery_features.to(device)
        return_features = return_features.to(device)
        
        # Concatenate and compare
        combined = torch.cat([delivery_features, return_features], dim=0)
        fraud_logits = self.comparison_head(combined)
        
        return fraud_logits


def train_epoch(
    model: FraudDetectionModel,
    dataloader: DataLoader,
    criterion: nn.Module,
    optimizer: optim.Optimizer,
    device: torch.device
) -> float:
    """Train for one epoch."""
    model.train()
    total_loss = 0.0
    batch_count = 0
    
    pbar = tqdm(dataloader, desc="Training")
    for batch in pbar:
        # Unwrap batch_size=1
        delivery_images = batch['delivery_images'][0] if isinstance(batch['delivery_images'], list) else batch['delivery_images']
        return_images = batch['return_images'][0] if isinstance(batch['return_images'], list) else batch['return_images']
        labels = batch['label'].squeeze().to(device)
        
        # Skip products with missing angles (need at least 1 angle from each)
        if not delivery_images or not return_images:
            continue
        
        optimizer.zero_grad()
        
        # Forward pass
        outputs = model(delivery_images, return_images).squeeze()
        loss = criterion(outputs, labels)
        
        # Backward pass
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        batch_count += 1
        pbar.set_postfix({'loss': f'{loss.item():.4f}'})
    
    return total_loss / batch_count if batch_count > 0 else 0.0


def validate(
    model: FraudDetectionModel,
    dataloader: DataLoader,
    criterion: nn.Module,
    device: torch.device
) -> tuple:
    """Validate model."""
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    batch_count = 0
    
    with torch.no_grad():
        pbar = tqdm(dataloader, desc="Validating")
        for batch in pbar:
            # Unwrap batch_size=1
            delivery_images = batch['delivery_images'][0] if isinstance(batch['delivery_images'], list) else batch['delivery_images']
            return_images = batch['return_images'][0] if isinstance(batch['return_images'], list) else batch['return_images']
            labels = batch['label'].squeeze().to(device)
            
            # Skip products with missing angles
            if not delivery_images or not return_images:
                continue
            
            # Forward pass
            outputs = model(delivery_images, return_images).squeeze()
            loss = criterion(outputs, labels)
            
            total_loss += loss.item()
            batch_count += 1
            
            # Accuracy (sigmoid of logits)
            probs = torch.sigmoid(outputs)
            predictions = (probs > 0.5).long()
            correct += (predictions == labels.long()).sum().item()
            total += 1
            
            pbar.set_postfix({'loss': f'{loss.item():.4f}'})
    
    avg_loss = total_loss / batch_count if batch_count > 0 else 0.0
    accuracy = correct / total if total > 0 else 0.0
    
    return avg_loss, accuracy


def main():
    """Train the model."""
    # Configuration
    config = PipelineConfig.from_yaml("config.yaml")
    device = get_device(config.device.use_gpu, config.device.gpu_device)
    transform = create_image_transform(
        image_size=config.processing.image_size,
        mean=config.processing.mean,
        std=config.processing.std,
        normalize=config.processing.normalize
    )
    
    # Create dataset
    logger.info("Loading dataset...")
    train_dataset = FraudDetectionTrainDataset(
        dataset_root=config.data.dataset_root,
        delivery_dir=config.data.delivery_dir,
        return_dir=config.data.return_dir,
        angles=config.data.angles,
        transform=transform
    )
    
    # Create dataloader (use batch_size=1 since products have variable angles)
    train_loader = DataLoader(
        train_dataset,
        batch_size=1,
        shuffle=True,
        num_workers=0
    )
    
    # Initialize feature extractor (pre-trained, frozen)
    logger.info("Loading pre-trained DINOv2 feature extractor...")
    feature_extractor = DINOv2FeatureExtractor(
        model_name=config.model.name,
        device=device,
        pretrained=config.model.pretrained
    )
    
    # Initialize model
    model = FraudDetectionModel(feature_extractor, config.model.feature_dim)
    model = model.to(device)
    
    # Training setup
    criterion = nn.BCEWithLogitsLoss()
    optimizer = optim.Adam(model.comparison_head.parameters(), lr=1e-4)
    num_epochs = 5  # Reduced epochs since dataset is small
    
    # Training loop
    best_val_loss = float('inf')
    training_history = {
        'epochs': [],
        'train_loss': [],
        'val_loss': [],
        'val_accuracy': []
    }
    
    logger.info("Starting training...")
    for epoch in range(num_epochs):
        logger.info(f"\nEpoch {epoch+1}/{num_epochs}")
        
        # Train
        train_loss = train_epoch(model, train_loader, criterion, optimizer, device)
        
        # Validate (use same data for now)
        val_loss, val_accuracy = validate(model, train_loader, criterion, device)
        
        logger.info(
            f"Train Loss: {train_loss:.4f} | "
            f"Val Loss: {val_loss:.4f} | "
            f"Val Accuracy: {val_accuracy:.4f}"
        )
        
        training_history['epochs'].append(epoch + 1)
        training_history['train_loss'].append(train_loss)
        training_history['val_loss'].append(val_loss)
        training_history['val_accuracy'].append(val_accuracy)
        
        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            model_path = Path("results/models/best_model.pth")
            model_path.parent.mkdir(parents=True, exist_ok=True)
            torch.save(model.comparison_head.state_dict(), model_path)
            logger.info(f"Saved best model to {model_path}")
    
    # Save final model
    final_model_path = Path("results/models/final_model.pth")
    final_model_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.comparison_head.state_dict(), final_model_path)
    logger.info(f"Saved final model to {final_model_path}")
    
    # Save training history
    history_path = Path("results/models/training_history.json")
    with open(history_path, 'w') as f:
        json.dump(training_history, f, indent=2)
    logger.info(f"Saved training history to {history_path}")
    
    logger.info("\nTraining complete!")
    logger.info(f"Best Val Loss: {best_val_loss:.4f}")
    logger.info(f"Final Val Accuracy: {training_history['val_accuracy'][-1]:.4f}")


if __name__ == "__main__":
    main()
