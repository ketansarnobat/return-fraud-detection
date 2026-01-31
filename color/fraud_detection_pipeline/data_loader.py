"""Data loading utilities for fraud detection pipeline."""

import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import torch
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import torchvision.transforms as transforms
from config import DataConfig, ProcessingConfig

logger = logging.getLogger(__name__)


class ProductPairDataset(Dataset):
    """Dataset for comparing delivery and return product image pairs."""
    
    def __init__(
        self,
        dataset_root: str,
        delivery_dir: str = "delivery",
        return_dir: str = "return",
        angles: List[str] = None,
        transform: transforms.Compose = None
    ):
        """
        Initialize product pair dataset.
        
        Args:
            dataset_root: Root directory of the dataset
            delivery_dir: Subdirectory containing delivery images
            return_dir: Subdirectory containing return images
            angles: List of angles to load (e.g., ['top', 'bottom', 'front'])
            transform: Image transformation pipeline
        """
        self.dataset_root = Path(dataset_root)
        self.delivery_dir = self.dataset_root / delivery_dir
        self.return_dir = self.dataset_root / return_dir
        self.angles = angles or ["top", "bottom", "left", "right", "front", "back"]
        self.transform = transform
        
        self.product_pairs = self._find_product_pairs()
        logger.info(f"Found {len(self.product_pairs)} product pairs")
    
    def _find_product_pairs(self) -> List[str]:
        """Find matching product directories in delivery and return."""
        product_pairs = []
        
        # Get all product directories in delivery
        delivery_products = {d.name for d in self.delivery_dir.iterdir() if d.is_dir()}
        
        # Get all product directories in return
        return_products = {d.name for d in self.return_dir.iterdir() if d.is_dir()}
        
        # Find matching pairs
        matching = delivery_products & return_products
        product_pairs = sorted(list(matching))
        
        logger.info(f"Matching products: {len(product_pairs)}")
        return product_pairs
    
    def __len__(self) -> int:
        """Return number of product pairs."""
        return len(self.product_pairs)
    
    def __getitem__(self, idx: int) -> Dict:
        """
        Get product pair by index.
        
        Returns:
            Dictionary with:
                - product_id: Product identifier
                - delivery_images: Dict of angle -> tensor
                - return_images: Dict of angle -> tensor
        """
        product_id = self.product_pairs[idx]
        
        delivery_images = {}
        return_images = {}
        
        for angle in self.angles:
            # Load delivery image
            delivery_path = self.delivery_dir / product_id / f"{angle}.png"
            if delivery_path.exists():
                delivery_images[angle] = self._load_image(delivery_path)
            else:
                logger.warning(f"Missing delivery image: {delivery_path}")
            
            # Load return image
            return_path = self.return_dir / product_id / f"{angle}.png"
            if return_path.exists():
                return_images[angle] = self._load_image(return_path)
            else:
                logger.warning(f"Missing return image: {return_path}")
        
        return {
            'product_id': product_id,
            'delivery_images': delivery_images,
            'return_images': return_images
        }
    
    def _load_image(self, image_path: Path) -> torch.Tensor:
        """Load and transform image."""
        try:
            image = Image.open(image_path).convert('RGB')
            if self.transform:
                return self.transform(image)
            return image
        except Exception as e:
            logger.error(f"Error loading image {image_path}: {e}")
            raise


class SingleImageDataset(Dataset):
    """Dataset for loading single images (e.g., for feature extraction)."""
    
    def __init__(
        self,
        image_paths: List[str],
        transform: transforms.Compose = None
    ):
        """
        Initialize single image dataset.
        
        Args:
            image_paths: List of image file paths
            transform: Image transformation pipeline
        """
        self.image_paths = image_paths
        self.transform = transform
        logger.info(f"Loaded {len(self.image_paths)} images")
    
    def __len__(self) -> int:
        """Return number of images."""
        return len(self.image_paths)
    
    def __getitem__(self, idx: int) -> Dict:
        """Get image by index."""
        image_path = self.image_paths[idx]
        
        try:
            image = Image.open(image_path).convert('RGB')
            if self.transform:
                image = self.transform(image)
            
            return {
                'path': image_path,
                'image': image
            }
        except Exception as e:
            logger.error(f"Error loading image {image_path}: {e}")
            raise


def create_product_pair_dataloader(
    dataset_root: str,
    batch_size: int = 1,
    num_workers: int = 0,
    transform: transforms.Compose = None,
    **kwargs
) -> DataLoader:
    """Create dataloader for product pairs."""
    dataset = ProductPairDataset(
        dataset_root=dataset_root,
        transform=transform,
        **kwargs
    )
    
    return DataLoader(
        dataset,
        batch_size=batch_size,
        num_workers=num_workers,
        shuffle=False,
        pin_memory=True
    )


def create_single_image_dataloader(
    image_paths: List[str],
    batch_size: int = 32,
    num_workers: int = 4,
    transform: transforms.Compose = None,
    shuffle: bool = False
) -> DataLoader:
    """Create dataloader for single images."""
    dataset = SingleImageDataset(
        image_paths=image_paths,
        transform=transform
    )
    
    return DataLoader(
        dataset,
        batch_size=batch_size,
        num_workers=num_workers,
        shuffle=shuffle,
        pin_memory=True
    )


def collect_all_images(dataset_root: str, subdirs: List[str]) -> Dict[str, List[str]]:
    """Collect all image paths from specified subdirectories."""
    dataset_path = Path(dataset_root)
    images = {}
    
    for subdir in subdirs:
        subdir_path = dataset_path / subdir
        if subdir_path.exists():
            image_files = list(subdir_path.glob("**/*.png")) + list(subdir_path.glob("**/*.jpg"))
            images[subdir] = [str(p) for p in image_files]
            logger.info(f"Found {len(image_files)} images in {subdir}")
    
    return images
