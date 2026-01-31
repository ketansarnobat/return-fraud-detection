"""
Image preprocessing utilities for ReturnIQ.
"""

import io
import logging
from typing import Tuple, Optional

import numpy as np
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


def resize_image(
    image: Image.Image, 
    target_size: Tuple[int, int] = (224, 224),
    maintain_aspect: bool = False
) -> Image.Image:
    """
    Resize image to target size.
    
    Args:
        image: PIL Image
        target_size: Target (width, height)
        maintain_aspect: If True, pad to maintain aspect ratio
    
    Returns:
        Resized PIL Image
    """
    if maintain_aspect:
        # Resize maintaining aspect ratio with padding
        image = ImageOps.pad(image, target_size, color=(0, 0, 0))
    else:
        # Direct resize
        image = image.resize(target_size, Image.Resampling.LANCZOS)
    
    return image


def normalize_image(
    image: np.ndarray,
    mean: Tuple[float, float, float] = (0.485, 0.456, 0.406),
    std: Tuple[float, float, float] = (0.229, 0.224, 0.225)
) -> np.ndarray:
    """
    Normalize image array with ImageNet statistics.
    
    Args:
        image: Image array (H, W, C) with values 0-255
        mean: Channel means
        std: Channel stds
    
    Returns:
        Normalized image array
    """
    # Convert to float and scale to 0-1
    image = image.astype(np.float32) / 255.0
    
    # Normalize
    image = (image - np.array(mean)) / np.array(std)
    
    return image


def preprocess_image(
    image: Image.Image,
    target_size: Tuple[int, int] = (224, 224),
    normalize: bool = True,
    to_tensor: bool = False
) -> np.ndarray:
    """
    Complete preprocessing pipeline for an image.
    
    Args:
        image: PIL Image
        target_size: Target (width, height)
        normalize: Whether to apply normalization
        to_tensor: Whether to convert to CHW format for PyTorch
    
    Returns:
        Preprocessed image as numpy array
    """
    # Ensure RGB
    if image.mode != "RGB":
        image = image.convert("RGB")
    
    # Resize
    image = resize_image(image, target_size)
    
    # Convert to array
    img_array = np.array(image)
    
    # Normalize
    if normalize:
        img_array = normalize_image(img_array)
    
    # Convert to tensor format (CHW)
    if to_tensor:
        img_array = np.transpose(img_array, (2, 0, 1))
    
    return img_array


def load_image_from_bytes(image_bytes: bytes) -> Image.Image:
    """
    Load PIL Image from bytes.
    
    Args:
        image_bytes: Image data as bytes
    
    Returns:
        PIL Image
    """
    return Image.open(io.BytesIO(image_bytes)).convert("RGB")


def validate_image(image: Image.Image, min_size: int = 32) -> bool:
    """
    Validate that an image meets minimum requirements.
    
    Args:
        image: PIL Image
        min_size: Minimum dimension size
    
    Returns:
        True if valid, False otherwise
    """
    if image is None:
        return False
    
    width, height = image.size
    
    if width < min_size or height < min_size:
        logger.warning(f"Image too small: {width}x{height}")
        return False
    
    return True
