import math
from typing import List
from models.session import GazePoint, Metrics, ScreenInfo
import numpy as np

def calculate_velocity(p1: GazePoint, p2: GazePoint) -> float:
    """Calculate velocity between two points in pixels per millisecond."""
    dist = math.sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2)
    time_diff = p2.timestamp - p1.timestamp
    if time_diff <= 0:
        return 0.0
    return dist / time_diff

def process_gaze_data(gaze_points: List[GazePoint], screen_info: ScreenInfo, ad_id: str = None) -> tuple[List[GazePoint], List[GazePoint], Metrics]:
    """
    Process raw gaze data to classify fixations/saccades and calculate metrics.
    Algorithm:
    1. Calculate velocities between consecutive points.
    2. Thresholding: velocity < threshold => Fixation, else Saccade.
    3. Calculate metrics based on these classifications.
    """
    if not gaze_points:
        return [], [], Metrics()

    fixations = []
    saccades = []

    # Velocity threshold (pixels/ms). 
    # Typical saccade speeds are > 30 deg/sec. Converted to pixels depends on distance/DPI.
    # Assuming a rough estimate for now: 0.5 px/ms (500 px/sec) as a simplistic threshold.
    VELOCITY_THRESHOLD = 0.5 

    # 1. Classification
    # We iterate through points. First point is always a starting point.
    # For subsequent points, we check velocity from previous point.
    
    current_fixation_group = []
    
    for i in range(1, len(gaze_points)):
        prev_p = gaze_points[i-1]
        curr_p = gaze_points[i]
        
        velocity = calculate_velocity(prev_p, curr_p)
        
        if velocity < VELOCITY_THRESHOLD:
            # Low velocity -> Potential Fixation
            fixations.append(curr_p)
        else:
            # High velocity -> Saccade
            saccades.append(curr_p)

    # 2. Metric Calculations
    
    # Filter valid fixations (min duration > 100ms usually, but we have raw points here)
    # For simplicity, we count "fixation points" for now. 
    # Real fixation analysis often clusters points.
    # Let's assume 'fixations' list represents points belonging to fixations.
    
    fixation_count = len(fixations)
    saccade_count = len(saccades)
    
    # Duration calculation
    # Sum of time differences for fixation points
    total_fixation_duration = 0.0
    if len(fixations) > 1:
        # Approximate: (last timestamp - first timestamp) of contiguous chunks?
        # Simpler approach: count points * average sampling rate?
        # Better: sum of (p[i].time - p[i-1].time) for all fixation points provided they are continuous
        # For this implementation, we'll just take the count * avg time diff of the whole session?
        # Let's stick to: sum of delta-t for points classified as fixation.
        pass

    # Re-calculating duration properly:
    # Iterate again to sum durations
    total_time = 0
    if len(gaze_points) > 1:
        total_time = gaze_points[-1].timestamp - gaze_points[0].timestamp

    # Entropy calculation
    # Discretize screen into grid and calculate Shannon entropy of gaze distribution
    entropy = calculate_entropy(gaze_points, screen_info)

    # ROI Interest Scores - Use custom ROIs if available, otherwise fall back to 3x3 grid
    roi_scores = calculate_roi_scores(fixations, screen_info, ad_id)

    # Return metrics
    metrics = Metrics(
        total_fixation_duration=len(fixations) * 30, # Approx 30ms per sample if 30Hz generally
        avg_fixation_duration=0, # Need clustering for this
        fixation_count=fixation_count,
        saccade_count=saccade_count,
        heatmap_entropy=entropy,
        roi_interest_scores=roi_scores
    )
    
    return fixations, saccades, metrics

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
