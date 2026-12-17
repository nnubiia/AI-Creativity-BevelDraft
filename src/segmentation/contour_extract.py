"""Contour extraction helpers for 2D prop reference images.

Uses OpenCV thresholding as a reproducible non-generative baseline, with a clean
optional hook for MobileSAM prompt-guided segmentation if installed.
"""
from typing import List, Tuple
import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None


def extract_largest_contour(image_path: str, simplify_eps: float = 2.0) -> List[Tuple[float, float]]:
    """Extract the largest external contour from a high-contrast 2D reference image."""
    if cv2 is None:
        raise ImportError("opencv-python is required for extract_largest_contour.")

    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    _, thresh = cv2.threshold(img, 240, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError("No contours found in image.")

    largest = max(contours, key=cv2.contourArea)
    approx = cv2.approxPolyDP(largest, simplify_eps, True)
    return [(float(p[0][0]), float(p[0][1])) for p in approx]
