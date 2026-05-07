"""
GazeBase v2.0 Data Loader for CNN Fixation/Saccade Classification

Reads GazeBase v2.0 CSV files from zip archives, applies preprocessing,
creates sliding windows, and prepares PyTorch datasets for training.

Strategy: Work at native 1000Hz to preserve saccade samples, then use
point-level labeling (center point of window) instead of majority vote.
"""

import os
import zipfile
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Tuple, Optional
from collections import Counter

import torch
from torch.utils.data import Dataset, DataLoader


# ─── Configuration ───────────────────────────────────────────────────────────

# Label mapping: EyeLink labels → binary classification
# Original: 0=unclassified, 1=fixation, 2=saccade, -1=blink
LABEL_FIXATION = 1
LABEL_SACCADE = 2
VALID_LABELS = {LABEL_FIXATION, LABEL_SACCADE}

# Binary mapping for our model
BINARY_FIXATION = 0
BINARY_SACCADE = 1

# Task types to use for training
TRAINING_TASKS = {
    'Reading': 'TEX',
    'Random_Saccades': 'RAN',
    'Horizontal_Saccades': 'HSS',
    'Fixations': 'FXS',
}

# Sliding window parameters at 1000Hz
# 50 points @ 1000Hz = 50ms window (captures saccade transitions)
WINDOW_SIZE = 50
WINDOW_STRIDE = 25  # 25ms stride — balances saccade capture vs dataset size


# ─── Data Loading Functions ──────────────────────────────────────────────────

def read_csv_from_zip(zip_path: str, csv_path: str) -> Optional[pd.DataFrame]:
    """Read a single CSV file from a zip archive."""
    try:
        with zipfile.ZipFile(zip_path, 'r') as z:
            with z.open(csv_path) as f:
                df = pd.read_csv(f)
                return df
    except Exception as e:
        print(f"  [WARN] Error reading {csv_path} from {zip_path}: {e}")
        return None


def list_csv_files_in_zip(zip_path: str) -> List[str]:
    """List all CSV files inside a zip archive."""
    with zipfile.ZipFile(zip_path, 'r') as z:
        return [name for name in z.namelist() if name.endswith('.csv')]


def get_subject_zips(dataset_root: str, rounds: List[str] = None) -> List[str]:
    """Get all subject zip file paths from specified rounds."""
    if rounds is None:
        rounds = ['Round_1', 'Round_2']
    
    zip_paths = []
    for round_name in rounds:
        round_dir = os.path.join(dataset_root, round_name)
        if not os.path.exists(round_dir):
            print(f"  [WARN] Round directory not found: {round_dir}")
            continue
        
        for fname in sorted(os.listdir(round_dir)):
            if fname.endswith('.zip') and fname.startswith('Subject_'):
                zip_paths.append(os.path.join(round_dir, fname))
    
    return zip_paths


# ─── Preprocessing Functions ────────────────────────────────────────────────

def preprocess_gaze_data(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """
    Preprocess a single GazeBase CSV DataFrame.
    
    Works at native 1000Hz to preserve saccade samples.
    
    Steps:
    1. Filter to valid labels (fixation=1, saccade=2 only)
    2. Reset index for contiguous sequences
    3. Compute velocity and acceleration features
    4. Map labels to binary (fixation=0, saccade=1)
    """
    if 'x' not in df.columns or 'y' not in df.columns or 'lab' not in df.columns:
        return None
    
    # Filter only valid labels (fixation and saccade)
    df = df[df['lab'].isin(VALID_LABELS)].copy()
    df = df.reset_index(drop=True)
    
    if len(df) < WINDOW_SIZE * 2:
        return None
    
    # Compute derived features
    df['dx'] = df['x'].diff().fillna(0.0)
    df['dy'] = df['y'].diff().fillna(0.0)
    df['velocity'] = np.sqrt(df['dx']**2 + df['dy']**2)
    df['acceleration'] = df['velocity'].diff().fillna(0.0)
    
    # Map labels: fixation(1) -> 0, saccade(2) -> 1
    df['binary_label'] = df['lab'].map({
        LABEL_FIXATION: BINARY_FIXATION,
        LABEL_SACCADE: BINARY_SACCADE
    })
    
    return df


def normalize_features(features: np.ndarray) -> np.ndarray:
    """Z-score normalize features per-window."""
    mean = features.mean(axis=0, keepdims=True)
    std = features.std(axis=0, keepdims=True)
    std[std == 0] = 1.0
    return (features - mean) / std


def create_sliding_windows(
    df: pd.DataFrame,
    window_size: int = WINDOW_SIZE,
    stride: int = WINDOW_STRIDE,
    feature_cols: List[str] = None,
    balance_classes: bool = True
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create sliding windows from preprocessed data.
    
    Uses the CENTER POINT's label as the window label.
    Optionally oversamples saccade windows for class balance.
    
    Returns:
        X: array of shape (num_windows, window_size, num_features)
        y: array of shape (num_windows,) — label of center point
    """
    if feature_cols is None:
        feature_cols = ['x', 'y', 'dx', 'dy', 'velocity', 'acceleration']
    
    features = df[feature_cols].values.astype(np.float32)
    labels = df['binary_label'].values.astype(np.int64)
    
    num_samples = len(df)
    windows_X = []
    windows_y = []
    
    for start in range(0, num_samples - window_size, stride):
        end = start + window_size
        window_features = features[start:end]
        
        # Normalize features within this window
        window_features = normalize_features(window_features)
        
        # Label = center point label
        center_idx = start + window_size // 2
        label = labels[center_idx]
        
        windows_X.append(window_features)
        windows_y.append(label)
    
    if not windows_X:
        return np.array([]), np.array([])
    
    X = np.array(windows_X)
    y = np.array(windows_y)
    
    # Oversample saccade class if needed (to help balance)
    if balance_classes:
        fix_count = (y == BINARY_FIXATION).sum()
        sac_count = (y == BINARY_SACCADE).sum()
        
        if sac_count > 0 and fix_count > sac_count * 3:
            # Oversample saccade windows up to 1:3 ratio
            target_sac_count = fix_count // 3
            sac_indices = np.where(y == BINARY_SACCADE)[0]
            oversample_count = target_sac_count - sac_count
            
            if oversample_count > 0:
                extra_indices = np.random.choice(
                    sac_indices, size=oversample_count, replace=True
                )
                X = np.concatenate([X, X[extra_indices]], axis=0)
                y = np.concatenate([y, y[extra_indices]], axis=0)
    
    return X, y


# ─── PyTorch Dataset ─────────────────────────────────────────────────────────

class GazeBaseDataset(Dataset):
    """PyTorch Dataset for GazeBase sliding windows."""
    
    def __init__(self, X: np.ndarray, y: np.ndarray):
        self.X = torch.FloatTensor(X)
        self.y = torch.LongTensor(y)
    
    def __len__(self):
        return len(self.y)
    
    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]


# ─── Full Pipeline ───────────────────────────────────────────────────────────

def load_gazebase_dataset(
    dataset_root: str,
    rounds: List[str] = None,
    tasks: List[str] = None,
    max_subjects: int = None,
    verbose: bool = True
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Load and preprocess the full GazeBase dataset.
    
    Returns:
        X: All windows, shape (N, window_size, features)
        y: All labels, shape (N,)
        subject_ids: Subject ID for each window (for subject-based splitting)
    """
    if rounds is None:
        rounds = ['Round_1', 'Round_2']
    if tasks is None:
        tasks = list(TRAINING_TASKS.values())
    
    zip_paths = get_subject_zips(dataset_root, rounds)
    
    if max_subjects:
        zip_paths = zip_paths[:max_subjects]
    
    if verbose:
        print(f"Loading GazeBase v2.0 from {dataset_root}")
        print(f"  Rounds: {rounds}")
        print(f"  Tasks: {tasks}")
        print(f"  Subject zips found: {len(zip_paths)}")
    
    all_X = []
    all_y = []
    all_subject_ids = []
    
    for i, zip_path in enumerate(zip_paths):
        subject_name = Path(zip_path).stem
        subject_id = int(subject_name.split('_')[1])
        
        csv_files = list_csv_files_in_zip(zip_path)
        
        for csv_file in csv_files:
            file_code = csv_file.split('_')[-1].replace('.csv', '')
            if file_code not in tasks:
                continue
            
            df = read_csv_from_zip(zip_path, csv_file)
            if df is None:
                continue
            
            df = preprocess_gaze_data(df)
            if df is None:
                continue
            
            X, y = create_sliding_windows(df)
            if len(X) == 0:
                continue
            
            all_X.append(X)
            all_y.append(y)
            all_subject_ids.extend([subject_id] * len(y))
        
        if verbose and (i + 1) % 50 == 0:
            total_windows = sum(len(x) for x in all_X)
            print(f"  Processed {i+1}/{len(zip_paths)} subjects, total windows: {total_windows}")
    
    if not all_X:
        raise ValueError("No data loaded! Check dataset path and task codes.")
    
    X = np.concatenate(all_X, axis=0)
    y = np.concatenate(all_y, axis=0)
    subject_ids = np.array(all_subject_ids)
    
    if verbose:
        print(f"\n  Dataset loaded successfully!")
        print(f"  Total windows: {len(y)}")
        print(f"  Window shape: {X.shape[1:]}")
        print(f"  Fixation (0): {(y == 0).sum()} ({(y == 0).mean()*100:.1f}%)")
        print(f"  Saccade  (1): {(y == 1).sum()} ({(y == 1).mean()*100:.1f}%)")
        print(f"  Unique subjects: {len(np.unique(subject_ids))}")
    
    return X, y, subject_ids


def split_by_subject(
    X: np.ndarray,
    y: np.ndarray,
    subject_ids: np.ndarray,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    seed: int = 42
) -> dict:
    """Split data by subject ID to prevent data leakage."""
    np.random.seed(seed)
    
    unique_subjects = np.unique(subject_ids)
    np.random.shuffle(unique_subjects)
    
    n = len(unique_subjects)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)
    
    train_subjects = set(unique_subjects[:n_train])
    val_subjects = set(unique_subjects[n_train:n_train + n_val])
    test_subjects = set(unique_subjects[n_train + n_val:])
    
    train_mask = np.array([s in train_subjects for s in subject_ids])
    val_mask = np.array([s in val_subjects for s in subject_ids])
    test_mask = np.array([s in test_subjects for s in subject_ids])
    
    splits = {
        'train': (X[train_mask], y[train_mask]),
        'val': (X[val_mask], y[val_mask]),
        'test': (X[test_mask], y[test_mask]),
    }
    
    print(f"\nSubject-based split:")
    print(f"  Train: {len(train_subjects)} subjects, {train_mask.sum()} windows")
    print(f"  Val:   {len(val_subjects)} subjects, {val_mask.sum()} windows")
    print(f"  Test:  {len(test_subjects)} subjects, {test_mask.sum()} windows")
    
    for name, (Xi, yi) in splits.items():
        if len(yi) > 0:
            fix_pct = (yi == 0).mean() * 100
            sac_pct = (yi == 1).mean() * 100
            print(f"  {name}: Fix {fix_pct:.1f}% | Sac {sac_pct:.1f}%")
        else:
            print(f"  {name}: EMPTY")
    
    return splits


def compute_class_weights(y: np.ndarray) -> torch.Tensor:
    """Compute inverse frequency class weights for imbalanced classes."""
    counts = Counter(y.tolist())
    total = len(y)
    
    # Ensure both classes are present
    for cls in [0, 1]:
        if cls not in counts:
            counts[cls] = 1
    
    n_classes = 2
    weights = []
    for cls in range(n_classes):
        count = counts.get(cls, 1)
        weight = total / (n_classes * count)
        weights.append(weight)
    
    weights = torch.FloatTensor(weights)
    print(f"\nClass weights: Fixation={weights[0]:.3f}, Saccade={weights[1]:.3f}")
    return weights


# ─── Main (for testing) ──────────────────────────────────────────────────────

if __name__ == "__main__":
    dataset_root = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "GazeBase_v2_0"
    )
    
    print("=" * 60)
    print("GazeBase v2.0 Data Loader -- Quick Test")
    print("=" * 60)
    
    # Load a small subset for testing
    X, y, subject_ids = load_gazebase_dataset(
        dataset_root,
        rounds=['Round_1'],
        max_subjects=5
    )
    
    # Test split
    splits = split_by_subject(X, y, subject_ids)
    
    # Test DataLoader
    train_dataset = GazeBaseDataset(*splits['train'])
    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    
    batch_X, batch_y = next(iter(train_loader))
    print(f"\nBatch test:")
    print(f"  X shape: {batch_X.shape}")
    print(f"  y shape: {batch_y.shape}")
    print(f"  X dtype: {batch_X.dtype}")
    print(f"  y values: {batch_y.tolist()[:10]}...")
    
    # Test class weights
    weights = compute_class_weights(splits['train'][1])
    
    print("\nData loader test passed!")
