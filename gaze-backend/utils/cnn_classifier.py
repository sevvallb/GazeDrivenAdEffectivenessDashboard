"""
CNN Gaze Classifier — ONNX Runtime Inference Module

Loads the exported ONNX model and classifies gaze points as fixation (0)
or saccade (1) using sliding windows with per-window z-score normalization.

The model was trained on 1000Hz GazeBase data. For WebGazer ~30Hz data,
each window is interpolated to 50 samples to match the training input shape.
"""

import os
import numpy as np
from typing import List, Tuple, Optional

# Lazy import — only loaded when actually used
_session = None
_model_loaded = False

WINDOW_SIZE = 50       # Model expects 50-sample windows
WEBGAZER_WINDOW = 15   # ~500ms at 30Hz — captures fixation/saccade transition
FEATURES = ['x', 'y', 'dx', 'dy', 'velocity', 'acceleration']


def get_model_path() -> str:
    """Get path to the ONNX model file."""
    # Check relative to this file first (gaze-backend/utils/ → CNN_model/checkpoints/)
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, 'CNN_model', 'checkpoints', 'gaze_classifier.onnx')


def load_model() -> bool:
    """
    Load the ONNX model. Called once at startup.
    Returns True if model loaded successfully.
    """
    global _session, _model_loaded
    
    if _model_loaded:
        return True
    
    model_path = get_model_path()
    if not os.path.exists(model_path):
        print(f"[WARN] CNN model bulunamadi: {model_path}")
        return False
    
    try:
        import onnxruntime as ort
        # Use CPU provider (no GPU needed for inference)
        _session = ort.InferenceSession(
            model_path,
            providers=['CPUExecutionProvider']
        )
        _model_loaded = True
        size_kb = os.path.getsize(model_path) / 1024
        print(f"[OK] CNN model yuklendi: {model_path} ({size_kb:.0f} KB)")
        return True
    except Exception as e:
        print(f"[ERR] CNN model yuklenemedi: {e}")
        return False


def is_model_loaded() -> bool:
    """Check if the CNN model is loaded and ready."""
    return _model_loaded


def _compute_features(points: List[dict]) -> Optional[np.ndarray]:
    """
    Compute 6 features (x, y, dx, dy, velocity, acceleration) from raw gaze points.
    
    Args:
        points: List of dicts with 'x', 'y', 'timestamp' keys
        
    Returns:
        numpy array of shape (N, 6) or None if insufficient data
    """
    if len(points) < 3:
        return None
    
    x = np.array([p['x'] for p in points], dtype=np.float32)
    y = np.array([p['y'] for p in points], dtype=np.float32)
    
    dx = np.diff(x, prepend=x[0])
    dy = np.diff(y, prepend=y[0])
    velocity = np.sqrt(dx**2 + dy**2)
    acceleration = np.diff(velocity, prepend=velocity[0])
    
    # Clean NaN/Inf
    features = np.column_stack([x, y, dx, dy, velocity, acceleration])
    features = np.nan_to_num(features, nan=0.0, posinf=0.0, neginf=0.0)
    
    return features


def _interpolate_window(window: np.ndarray, target_size: int = WINDOW_SIZE) -> np.ndarray:
    """
    Interpolate a window to the target size (50 samples).
    Used to bridge the gap between 30Hz WebGazer and 1000Hz training data.
    
    Args:
        window: (N, 6) feature array where N < target_size
        target_size: desired output length (50)
        
    Returns:
        (target_size, 6) interpolated array
    """
    n = len(window)
    if n == target_size:
        return window
    
    # Linear interpolation per feature channel
    x_old = np.linspace(0, 1, n)
    x_new = np.linspace(0, 1, target_size)
    
    result = np.zeros((target_size, window.shape[1]), dtype=np.float32)
    for i in range(window.shape[1]):
        result[:, i] = np.interp(x_new, x_old, window[:, i])
    
    return result


def _normalize_window(window: np.ndarray) -> np.ndarray:
    """Per-window z-score normalization (same as training)."""
    mean = window.mean(axis=0, keepdims=True)
    std = window.std(axis=0, keepdims=True)
    std[std == 0] = 1.0
    return (window - mean) / std


def classify_gaze_points(points: List[dict]) -> Tuple[List[int], List[float], float]:
    """
    Classify each gaze point as fixation (0) or saccade (1) using the CNN model.
    
    Uses sliding windows with interpolation to match the model's expected input.
    
    Args:
        points: List of dicts with 'x', 'y', 'timestamp' keys
        
    Returns:
        Tuple of:
        - labels: List[int] — 0 (fixation) or 1 (saccade) per point
        - confidences: List[float] — confidence score per point (0-1)
        - avg_confidence: float — average confidence across all points
    """
    global _session
    
    if not _model_loaded or _session is None:
        raise RuntimeError("CNN model yuklenmemis. load_model() cagir.")
    
    n_points = len(points)
    if n_points < WEBGAZER_WINDOW:
        # Too few points — fall back to all-fixation
        return [0] * n_points, [0.5] * n_points, 0.5
    
    # Compute features
    features = _compute_features(points)
    if features is None:
        return [0] * n_points, [0.5] * n_points, 0.5
    
    # Create sliding windows
    stride = max(1, WEBGAZER_WINDOW // 3)  # ~5 at 30Hz
    windows = []
    center_indices = []
    
    for start in range(0, n_points - WEBGAZER_WINDOW + 1, stride):
        end = start + WEBGAZER_WINDOW
        raw_window = features[start:end]
        
        # Interpolate to 50 samples (model input size)
        interp_window = _interpolate_window(raw_window, WINDOW_SIZE)
        
        # Normalize
        norm_window = _normalize_window(interp_window)
        
        # Skip if NaN/Inf after normalization
        if np.isnan(norm_window).any() or np.isinf(norm_window).any():
            continue
        
        windows.append(norm_window)
        center_indices.append(start + WEBGAZER_WINDOW // 2)
    
    if not windows:
        return [0] * n_points, [0.5] * n_points, 0.5
    
    # Batch inference
    batch = np.array(windows, dtype=np.float32)
    outputs = _session.run(None, {'input': batch})[0]
    
    # Softmax to get probabilities
    exp_outputs = np.exp(outputs - outputs.max(axis=1, keepdims=True))
    probs = exp_outputs / exp_outputs.sum(axis=1, keepdims=True)
    
    predictions = np.argmax(probs, axis=1)
    confidences_raw = np.max(probs, axis=1)
    
    # Map window predictions back to individual points
    # Each point gets the prediction from its nearest window center
    labels = [0] * n_points
    confidences = [0.5] * n_points
    
    for i, (center_idx, pred, conf) in enumerate(zip(center_indices, predictions, confidences_raw)):
        # Assign to center point
        labels[center_idx] = int(pred)
        confidences[center_idx] = float(conf)
    
    # Fill gaps: points not covered by any window center get nearest prediction
    last_label = 0
    last_conf = 0.5
    for i in range(n_points):
        if confidences[i] == 0.5 and i not in center_indices:
            labels[i] = last_label
            confidences[i] = last_conf
        else:
            last_label = labels[i]
            last_conf = confidences[i]
    
    avg_confidence = float(np.mean(confidences))
    
    return labels, confidences, avg_confidence
