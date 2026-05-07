import math
from typing import List
from models.session import GazePoint, Metrics, ScreenInfo
import numpy as np
from utils.cnn_classifier import classify_gaze_points, is_model_loaded

def calculate_velocity(p1: GazePoint, p2: GazePoint) -> float:
    """Calculate velocity between two points in pixels per millisecond."""
    dist = math.sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2)
    time_diff = p2.timestamp - p1.timestamp
    if time_diff <= 0:
        return 0.0
    return dist / time_diff

def process_gaze_data(gaze_points: List[GazePoint], screen_info: ScreenInfo, ad_id: str = None, use_cnn: bool = False) -> tuple[List[GazePoint], List[GazePoint], Metrics]:
    """
    Process raw gaze data to classify fixations/saccades and calculate metrics.
    
    Args:
        gaze_points: Raw gaze data from WebGazer
        screen_info: Screen and ad dimension info
        ad_id: Ad identifier for ROI lookup
        use_cnn: If True, use CNN model; if False, use I-VT velocity threshold
    """
    if not gaze_points:
        return [], [], Metrics()

    if use_cnn and is_model_loaded():
        fixations, saccades, cnn_confidence = _classify_with_cnn(gaze_points)
        classification_method = "cnn"
    else:
        fixations, saccades, cnn_confidence = _classify_with_ivt(gaze_points)
        classification_method = "ivt"

    # Metric Calculations
    fixation_count = len(fixations)
    saccade_count = len(saccades)
    
    # Calculate total fixation duration from timestamps
    total_fixation_duration = 0.0
    for i in range(1, len(fixations)):
        time_diff = fixations[i].timestamp - fixations[i-1].timestamp
        if 0 < time_diff < 1000:  # Sanity check: max 1 second gap
            total_fixation_duration += time_diff
    
    avg_fixation_duration = 0.0
    if fixation_count > 0:
        avg_fixation_duration = total_fixation_duration / fixation_count

    # Entropy and ROI (same for both methods)
    entropy = calculate_entropy(gaze_points, screen_info)
    roi_scores = calculate_roi_scores(fixations, screen_info, ad_id)

    metrics = Metrics(
        total_fixation_duration=total_fixation_duration,
        avg_fixation_duration=avg_fixation_duration,
        fixation_count=fixation_count,
        saccade_count=saccade_count,
        heatmap_entropy=entropy,
        roi_interest_scores=roi_scores,
        classification_method=classification_method,
        cnn_confidence=cnn_confidence
    )
    
    return fixations, saccades, metrics


def _classify_with_cnn(gaze_points: List[GazePoint]) -> tuple[List[GazePoint], List[GazePoint], float]:
    """
    Classify gaze points using the trained CNN model.
    Returns (fixations, saccades, avg_confidence).
    """
    point_dicts = [{'x': p.x, 'y': p.y, 'timestamp': p.timestamp} for p in gaze_points]
    labels, confidences, avg_confidence = classify_gaze_points(point_dicts)
    
    fixations = []
    saccades = []
    for i, (point, label) in enumerate(zip(gaze_points, labels)):
        if label == 0:
            fixations.append(point)
        else:
            saccades.append(point)
    
    return fixations, saccades, avg_confidence


def _classify_with_ivt(gaze_points: List[GazePoint]) -> tuple[List[GazePoint], List[GazePoint], float]:
    """
    Classify gaze points using I-VT (velocity threshold) method.
    Returns (fixations, saccades, 0.0) — no CNN confidence for I-VT.
    """
    VELOCITY_THRESHOLD = 0.5  # px/ms
    fixations = []
    saccades = []
    
    for i in range(1, len(gaze_points)):
        velocity = calculate_velocity(gaze_points[i-1], gaze_points[i])
        if velocity < VELOCITY_THRESHOLD:
            fixations.append(gaze_points[i])
        else:
            saccades.append(gaze_points[i])
    
    return fixations, saccades, 0.0

def calculate_roi_scores(fixations: List[GazePoint], screen_info: ScreenInfo, ad_id: str = None) -> dict:
    """
    Calculate interest scores using custom ROIs if available, otherwise use 3x3 grid.
    """
    # Try to get custom ROIs from database
    if ad_id:
        from database.connection import get_database
        db = get_database()
        ad_roi = db.ad_rois.find_one({"ad_id": ad_id})
        
        if ad_roi and ad_roi.get("rois"):
            return calculate_custom_roi_scores(fixations, screen_info, ad_roi["rois"])
    
    # Fall back to grid-based ROIs
    return calculate_grid_roi_scores(fixations, screen_info)

def calculate_custom_roi_scores(fixations: List[GazePoint], screen_info: ScreenInfo, rois: list) -> dict:
    """
    Calculate interest scores for custom ROIs.
    ROI coordinates are normalized (0-1), need to convert to screen pixels.
    """
    if not fixations or not rois:
        return {}
    
    scores = {}
    
    # Get ad dimensions and position
    ad_x = screen_info.ad_position_x
    ad_y = screen_info.ad_position_y
    ad_w = screen_info.ad_width
    ad_h = screen_info.ad_height
    
    if ad_w == 0 or ad_h == 0:
        return {}
    
    # Initialize scores for each ROI
    for roi in rois:
        scores[roi["name"]] = 0
    
    # Count fixations in each ROI
    for p in fixations:
        # Check if inside ad
        if not (ad_x <= p.x <= ad_x + ad_w and ad_y <= p.y <= ad_y + ad_h):
            continue
        
        # Convert to normalized coordinates relative to ad
        norm_x = (p.x - ad_x) / ad_w
        norm_y = (p.y - ad_y) / ad_h
        
        # Check each ROI
        for roi in rois:
            roi_x = roi["x"]
            roi_y = roi["y"]
            roi_w = roi["width"]
            roi_h = roi["height"]
            
            # Check if point is inside this ROI
            if (roi_x <= norm_x <= roi_x + roi_w and roi_y <= norm_y <= roi_y + roi_h):
                scores[roi["name"]] += 1
    
    return scores

def calculate_grid_roi_scores(fixations: List[GazePoint], screen_info: ScreenInfo) -> dict:
    """
    Calculate interest scores for a 3x3 grid overlay on the ad.
    Zones: Top-Left, Top-Center, Top-Right, etc.
    Score = Number of fixations in zone.
    """
    if not fixations:
        return {}
        
    scores = {
        "Top-Left": 0, "Top-Center": 0, "Top-Right": 0,
        "Mid-Left": 0, "Center": 0, "Mid-Right": 0,
        "Bottom-Left": 0, "Bottom-Center": 0, "Bottom-Right": 0
    }
    
    ad_x = screen_info.ad_position_x
    ad_y = screen_info.ad_position_y
    ad_w = screen_info.ad_width
    ad_h = screen_info.ad_height
    
    if ad_w == 0 or ad_h == 0:
        return {}
        
    col_w = ad_w / 3
    row_h = ad_h / 3
    
    for p in fixations:
        # Check if inside ad
        if not (ad_x <= p.x <= ad_x + ad_w and ad_y <= p.y <= ad_y + ad_h):
            continue
            
        # Determine Grid Cell
        rel_x = p.x - ad_x
        rel_y = p.y - ad_y
        
        col = int(rel_x // col_w)
        row = int(rel_y // row_h)
        
        # Clamp (just in case)
        col = min(col, 2)
        row = min(row, 2)
        
        row_names = ["Top", "Mid", "Bottom"]
        col_names = ["Left", "Center", "Right"]
        
        zone_name = f"{row_names[row]}-{col_names[col]}"
        if zone_name == "Mid-Center": zone_name = "Center"
        
        scores[zone_name] += 1
        
    return scores

def calculate_entropy(points: List[GazePoint], screen_info: ScreenInfo) -> float:
    """Calculate spatial entropy of the gaze distribution."""
    if not points:
        return 0.0
    
    # Create a 10x10 grid over the ad area
    grid_size = 10
    grid = np.zeros((grid_size, grid_size))
    
    ad_x = screen_info.ad_position_x
    ad_y = screen_info.ad_position_y
    ad_w = screen_info.ad_width
    ad_h = screen_info.ad_height
    
    total_points = 0
    for p in points:
        # Check if point is inside ad
        if ad_x <= p.x <= ad_x + ad_w and ad_y <= p.y <= ad_y + ad_h:
            # Normalize to 0-1 relative to ad
            norm_x = (p.x - ad_x) / ad_w
            norm_y = (p.y - ad_y) / ad_h
            
            # Map to grid
            gx = min(int(norm_x * grid_size), grid_size - 1)
            gy = min(int(norm_y * grid_size), grid_size - 1)
            
            grid[gy][gx] += 1
            total_points += 1
            
    if total_points == 0:
        return 0.0
        
    # Calculate probabilities
    probs = grid / total_points
    
    # Calculate entropy: -Sum(p * log2(p))
    entropy = 0.0
    for row in probs:
        for p in row:
            if p > 0:
                entropy -= p * math.log2(p)
                
    return entropy
