"""
Color Detection Module
Extracts dominant colors and color histogram from images.
"""

import logging
from typing import Dict, Any, List, Tuple
from collections import Counter

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)


class ColorDetector:
    """Detect dominant colors and generate color analysis."""
    
    def __init__(self, n_colors: int = 5):
        """
        Initialize color detector.
        
        Args:
            n_colors: Number of dominant colors to extract
        """
        self.n_colors = n_colors
        self.color_names = {
            "red": (255, 0, 0),
            "green": (0, 255, 0),
            "blue": (0, 0, 255),
            "yellow": (255, 255, 0),
            "cyan": (0, 255, 255),
            "magenta": (255, 0, 255),
            "white": (255, 255, 255),
            "black": (0, 0, 0),
            "gray": (128, 128, 128),
            "orange": (255, 165, 0),
            "pink": (255, 192, 203),
            "purple": (128, 0, 128),
            "brown": (139, 69, 19),
            "navy": (0, 0, 128),
        }
        logger.info(f"ColorDetector initialized with n_colors={n_colors}")
    
    def _rgb_to_hex(self, rgb: Tuple[int, int, int]) -> str:
        """Convert RGB tuple to hex string."""
        return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))
    
    def _get_color_name(self, rgb: Tuple[int, int, int]) -> str:
        """Get the closest color name for an RGB value."""
        min_distance = float("inf")
        closest_color = "unknown"
        
        for name, color_rgb in self.color_names.items():
            distance = sum((a - b) ** 2 for a, b in zip(rgb, color_rgb))
            if distance < min_distance:
                min_distance = distance
                closest_color = name
        
        return closest_color
    
    def _extract_dominant_colors(self, image: Image.Image) -> List[Dict[str, Any]]:
        """Extract dominant colors using K-means clustering."""
        # Resize for faster processing
        img_small = image.resize((150, 150))
        pixels = np.array(img_small).reshape(-1, 3)
        
        # Remove very dark and very light pixels (often background)
        mask = (pixels.sum(axis=1) > 30) & (pixels.sum(axis=1) < 730)
        filtered_pixels = pixels[mask]
        
        if len(filtered_pixels) < self.n_colors:
            filtered_pixels = pixels
        
        # K-means clustering
        kmeans = KMeans(n_clusters=self.n_colors, random_state=42, n_init=10)
        kmeans.fit(filtered_pixels)
        
        # Get cluster centers and counts
        colors = kmeans.cluster_centers_
        labels = kmeans.labels_
        counts = Counter(labels)
        
        total_pixels = len(labels)
        dominant_colors = []
        
        for i, color in enumerate(colors):
            rgb = tuple(int(c) for c in color)
            percentage = (counts[i] / total_pixels) * 100
            
            dominant_colors.append({
                "rgb": rgb,
                "hex": self._rgb_to_hex(rgb),
                "name": self._get_color_name(rgb),
                "percentage": round(percentage, 2)
            })
        
        # Sort by percentage (most dominant first)
        dominant_colors.sort(key=lambda x: x["percentage"], reverse=True)
        
        return dominant_colors
    
    def _calculate_color_histogram(self, image: Image.Image) -> Dict[str, List[int]]:
        """Calculate color histogram for RGB channels."""
        img_array = np.array(image)
        
        histogram = {
            "red": np.histogram(img_array[:, :, 0], bins=16, range=(0, 256))[0].tolist(),
            "green": np.histogram(img_array[:, :, 1], bins=16, range=(0, 256))[0].tolist(),
            "blue": np.histogram(img_array[:, :, 2], bins=16, range=(0, 256))[0].tolist(),
        }
        
        return histogram
    
    def _calculate_color_score(self, dominant_colors: List[Dict]) -> float:
        """
        Calculate a color consistency score.
        Higher score = more uniform colors (less varied)
        Lower score = more varied colors
        """
        if not dominant_colors:
            return 0.0
        
        # Top color percentage indicates uniformity
        top_percentage = dominant_colors[0]["percentage"]
        
        # Variance in percentages
        percentages = [c["percentage"] for c in dominant_colors]
        variance = np.var(percentages)
        
        # Score based on top color dominance (normalized 0-1)
        score = top_percentage / 100.0
        
        return round(score, 4)
    
    def detect(self, image: Image.Image) -> Dict[str, Any]:
        """
        Analyze image for color information.
        
        Args:
            image: PIL Image object
        
        Returns:
            Dict containing:
                - dominant_colors: List of dominant colors with RGB, hex, name, percentage
                - color_histogram: RGB channel histograms
                - color_score: Color consistency score (0-1)
                - primary_color: Most dominant color
                - confidence: Confidence in the analysis
        """
        try:
            # Extract dominant colors
            dominant_colors = self._extract_dominant_colors(image)
            
            # Calculate histogram
            histogram = self._calculate_color_histogram(image)
            
            # Calculate color score
            color_score = self._calculate_color_score(dominant_colors)
            
            # Primary color
            primary_color = dominant_colors[0] if dominant_colors else None
            
            # Confidence based on how distinct the top colors are
            confidence = min(1.0, dominant_colors[0]["percentage"] / 50.0) if dominant_colors else 0.0
            
            result = {
                "dominant_colors": dominant_colors,
                "color_histogram": histogram,
                "color_score": color_score,
                "primary_color": primary_color,
                "confidence": round(confidence, 4)
            }
            
            logger.info(f"Color detection complete: primary={primary_color['name'] if primary_color else 'unknown'}")
            
            return result
            
        except Exception as e:
            logger.error(f"Color detection error: {str(e)}")
            return {
                "dominant_colors": [],
                "color_histogram": {},
                "color_score": 0.0,
                "primary_color": None,
                "confidence": 0.0,
                "error": str(e)
            }
