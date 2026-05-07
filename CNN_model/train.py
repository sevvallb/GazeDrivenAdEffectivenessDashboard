"""
Training Pipeline for CNN Fixation/Saccade Classification

Handles:
- Data loading and splitting (subject-based)
- Model training with class weighting
- Early stopping and learning rate scheduling
- Checkpoint saving
- Training metrics logging
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, 
    f1_score, confusion_matrix, classification_report
)

from data_loader import (
    load_gazebase_dataset, split_by_subject, 
    compute_class_weights, GazeBaseDataset
)
from model import get_model, count_parameters


# ─── Configuration ───────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    # Data
    'dataset_root': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'GazeBase_v2_0'),
    'rounds': ['Round_1', 'Round_2'],
    'tasks': ['TEX', 'RAN', 'HSS', 'FXS'],
    'max_subjects': None,  # None = use all
    
    # Model
    'model_type': 'cnn',
    'input_features': 6,
    'seq_len': 50,
    'num_classes': 2,
    'dropout': 0.3,
    
    # Training
    'batch_size': 256,
    'learning_rate': 1e-3,
    'weight_decay': 1e-4,
    'epochs': 50,
    'early_stopping_patience': 10,
    'lr_scheduler_patience': 5,
    'lr_scheduler_factor': 0.5,
    
    # Output
    'output_dir': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'checkpoints'),
    'save_best': True,
    
    # Device
    'device': 'auto',  # 'auto', 'cuda', 'cpu'
}


def get_device(device_config: str) -> torch.device:
    """Determine the best available device."""
    if device_config == 'auto':
        if torch.cuda.is_available():
            device = torch.device('cuda')
            print(f"  Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            device = torch.device('cpu')
            print(f"  Using CPU (CUDA not available)")
    else:
        device = torch.device(device_config)
        print(f"  Using device: {device}")
    return device


# ─── Training Functions ──────────────────────────────────────────────────────

def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    optimizer: optim.Optimizer,
    device: torch.device
) -> dict:
    """Train for one epoch. Returns metrics dict."""
    model.train()
    
    total_loss = 0.0
    all_preds = []
    all_labels = []
    num_batches = 0
    
    for batch_X, batch_y in loader:
        batch_X = batch_X.to(device)
        batch_y = batch_y.to(device)
        
        # Forward pass
        logits = model(batch_X)
        loss = criterion(logits, batch_y)
        
        # Backward pass
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        # Track metrics
        total_loss += loss.item()
        preds = torch.argmax(logits, dim=1).cpu().numpy()
        labels = batch_y.cpu().numpy()
        all_preds.extend(preds)
        all_labels.extend(labels)
        num_batches += 1
    
    avg_loss = total_loss / num_batches
    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)
    
    return {
        'loss': avg_loss,
        'accuracy': accuracy_score(all_labels, all_preds),
        'f1': f1_score(all_labels, all_preds, average='macro', zero_division=0),
        'f1_fixation': f1_score(all_labels, all_preds, pos_label=0, average='binary', zero_division=0),
        'f1_saccade': f1_score(all_labels, all_preds, pos_label=1, average='binary', zero_division=0),
    }


@torch.no_grad()
def evaluate(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device
) -> dict:
    """Evaluate model on a dataset. Returns metrics dict."""
    model.eval()
    
    total_loss = 0.0
    all_preds = []
    all_labels = []
    num_batches = 0
    
    for batch_X, batch_y in loader:
        batch_X = batch_X.to(device)
        batch_y = batch_y.to(device)
        
        logits = model(batch_X)
        loss = criterion(logits, batch_y)
        
        total_loss += loss.item()
        preds = torch.argmax(logits, dim=1).cpu().numpy()
        labels = batch_y.cpu().numpy()
        all_preds.extend(preds)
        all_labels.extend(labels)
        num_batches += 1
    
    avg_loss = total_loss / max(num_batches, 1)
    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)
    
    return {
        'loss': avg_loss,
        'accuracy': accuracy_score(all_labels, all_preds),
        'precision': precision_score(all_labels, all_preds, average='macro', zero_division=0),
        'recall': recall_score(all_labels, all_preds, average='macro', zero_division=0),
        'f1': f1_score(all_labels, all_preds, average='macro', zero_division=0),
        'f1_fixation': f1_score(all_labels, all_preds, pos_label=0, average='binary', zero_division=0),
        'f1_saccade': f1_score(all_labels, all_preds, pos_label=1, average='binary', zero_division=0),
        'confusion_matrix': confusion_matrix(all_labels, all_preds).tolist(),
        'predictions': all_preds,
        'labels': all_labels,
    }


# ─── Main Training Loop ─────────────────────────────────────────────────────

def train(config: dict = None):
    """Full training pipeline."""
    if config is None:
        config = DEFAULT_CONFIG.copy()
    
    print("=" * 70)
    print("  CNN Fixation/Saccade Classification — Training Pipeline")
    print("=" * 70)
    
    # ─── Device ───
    device = get_device(config['device'])
    
    # ─── Data Loading ───
    print("\n📦 Loading GazeBase v2.0 dataset...")
    start_time = time.time()
    
    X, y, subject_ids = load_gazebase_dataset(
        dataset_root=config['dataset_root'],
        rounds=config['rounds'],
        tasks=config['tasks'],
        max_subjects=config.get('max_subjects'),
    )
    
    load_time = time.time() - start_time
    print(f"  Data loading took {load_time:.1f} seconds")
    
    # ─── Split ───
    print("\n✂️ Splitting data by subject...")
    splits = split_by_subject(X, y, subject_ids)
    
    # ─── Datasets & Loaders ───
    train_dataset = GazeBaseDataset(*splits['train'])
    val_dataset = GazeBaseDataset(*splits['val'])
    test_dataset = GazeBaseDataset(*splits['test'])
    
    train_loader = DataLoader(
        train_dataset, batch_size=config['batch_size'], 
        shuffle=True, num_workers=0, pin_memory=True
    )
    val_loader = DataLoader(
        val_dataset, batch_size=config['batch_size'],
        shuffle=False, num_workers=0, pin_memory=True
    )
    test_loader = DataLoader(
        test_dataset, batch_size=config['batch_size'],
        shuffle=False, num_workers=0, pin_memory=True
    )
    
    # ─── Class Weights ───
    class_weights = compute_class_weights(splits['train'][1]).to(device)
    
    # ─── Model ───
    print(f"\n🏗️ Building {config['model_type'].upper()} model...")
    model = get_model(
        model_type=config['model_type'],
        input_features=config['input_features'],
        seq_len=config['seq_len'],
        num_classes=config['num_classes'],
        dropout=config['dropout'],
    ).to(device)
    
    print(f"  Total parameters: {count_parameters(model):,}")
    
    # ─── Loss, Optimizer, Scheduler ───
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = optim.Adam(
        model.parameters(),
        lr=config['learning_rate'],
        weight_decay=config['weight_decay']
    )
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode='min',
        patience=config['lr_scheduler_patience'],
        factor=config['lr_scheduler_factor'],
        verbose=True
    )
    
    # ─── Output directory ───
    output_dir = config['output_dir']
    os.makedirs(output_dir, exist_ok=True)
    
    # ─── Training Loop ───
    print(f"\n🚀 Starting training ({config['epochs']} epochs, batch_size={config['batch_size']})...")
    print(f"{'─' * 90}")
    print(f"{'Epoch':>5} | {'Train Loss':>10} | {'Train Acc':>9} | {'Val Loss':>8} | {'Val Acc':>7} | {'Val F1':>6} | {'F1-Sac':>6} | {'LR':>10}")
    print(f"{'─' * 90}")
    
    best_val_loss = float('inf')
    patience_counter = 0
    history = []
    
    training_start = time.time()
    
    for epoch in range(1, config['epochs'] + 1):
        epoch_start = time.time()
        
        # Train
        train_metrics = train_one_epoch(model, train_loader, criterion, optimizer, device)
        
        # Validate
        val_metrics = evaluate(model, val_loader, criterion, device)
        
        # Learning rate scheduling
        scheduler.step(val_metrics['loss'])
        current_lr = optimizer.param_groups[0]['lr']
        
        # Log
        epoch_time = time.time() - epoch_start
        print(
            f"{epoch:5d} | {train_metrics['loss']:10.4f} | {train_metrics['accuracy']:9.4f} | "
            f"{val_metrics['loss']:8.4f} | {val_metrics['accuracy']:7.4f} | "
            f"{val_metrics['f1']:6.4f} | {val_metrics['f1_saccade']:6.4f} | {current_lr:10.2e}"
        )
        
        # History
        history.append({
            'epoch': epoch,
            'train_loss': train_metrics['loss'],
            'train_accuracy': train_metrics['accuracy'],
            'train_f1': train_metrics['f1'],
            'val_loss': val_metrics['loss'],
            'val_accuracy': val_metrics['accuracy'],
            'val_f1': val_metrics['f1'],
            'val_f1_saccade': val_metrics['f1_saccade'],
            'val_f1_fixation': val_metrics['f1_fixation'],
            'lr': current_lr,
            'epoch_time': epoch_time,
        })
        
        # Early stopping / checkpoint
        if val_metrics['loss'] < best_val_loss:
            best_val_loss = val_metrics['loss']
            patience_counter = 0
            
            if config['save_best']:
                # Save best model
                checkpoint = {
                    'epoch': epoch,
                    'model_state_dict': model.state_dict(),
                    'optimizer_state_dict': optimizer.state_dict(),
                    'val_loss': val_metrics['loss'],
                    'val_accuracy': val_metrics['accuracy'],
                    'val_f1': val_metrics['f1'],
                    'config': config,
                }
                checkpoint_path = os.path.join(output_dir, 'best_model.pth')
                torch.save(checkpoint, checkpoint_path)
        else:
            patience_counter += 1
            if patience_counter >= config['early_stopping_patience']:
                print(f"\n⏹️ Early stopping at epoch {epoch} (patience={config['early_stopping_patience']})")
                break
    
    total_time = time.time() - training_start
    print(f"{'─' * 90}")
    print(f"Training completed in {total_time:.1f} seconds ({total_time/60:.1f} min)")
    
    # ─── Final Test Evaluation ───
    print(f"\n📊 Final Evaluation on Test Set...")
    
    # Load best model
    if config['save_best']:
        checkpoint = torch.load(
            os.path.join(output_dir, 'best_model.pth'),
            map_location=device,
            weights_only=False
        )
        model.load_state_dict(checkpoint['model_state_dict'])
        print(f"  Loaded best model from epoch {checkpoint['epoch']}")
    
    test_metrics = evaluate(model, test_loader, criterion, device)
    
    print(f"\n{'=' * 50}")
    print(f"  TEST RESULTS")
    print(f"{'=' * 50}")
    print(f"  Accuracy:  {test_metrics['accuracy']:.4f}")
    print(f"  Precision: {test_metrics['precision']:.4f}")
    print(f"  Recall:    {test_metrics['recall']:.4f}")
    print(f"  F1 Score:  {test_metrics['f1']:.4f}")
    print(f"  F1 (Fix):  {test_metrics['f1_fixation']:.4f}")
    print(f"  F1 (Sac):  {test_metrics['f1_saccade']:.4f}")
    print(f"\n  Confusion Matrix:")
    cm = test_metrics['confusion_matrix']
    print(f"                Pred Fix  Pred Sac")
    print(f"    True Fix    {cm[0][0]:>8}  {cm[0][1]:>8}")
    print(f"    True Sac    {cm[1][0]:>8}  {cm[1][1]:>8}")
    
    # ─── Save Results ───
    results = {
        'config': {k: str(v) if not isinstance(v, (int, float, bool, list, dict, type(None))) else v 
                   for k, v in config.items()},
        'training_time_seconds': total_time,
        'best_epoch': checkpoint['epoch'] if config['save_best'] else epoch,
        'test_metrics': {
            'accuracy': test_metrics['accuracy'],
            'precision': test_metrics['precision'],
            'recall': test_metrics['recall'],
            'f1': test_metrics['f1'],
            'f1_fixation': test_metrics['f1_fixation'],
            'f1_saccade': test_metrics['f1_saccade'],
            'confusion_matrix': test_metrics['confusion_matrix'],
        },
        'history': history,
        'timestamp': datetime.now().isoformat(),
    }
    
    results_path = os.path.join(output_dir, 'training_results.json')
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n💾 Results saved to {results_path}")
    
    # Also save the final model for backend integration
    final_model_path = os.path.join(output_dir, 'gaze_classifier_final.pth')
    torch.save({
        'model_state_dict': model.state_dict(),
        'config': {
            'model_type': config['model_type'],
            'input_features': config['input_features'],
            'seq_len': config['seq_len'],
            'num_classes': config['num_classes'],
            'dropout': config['dropout'],
        },
        'test_metrics': {
            'accuracy': test_metrics['accuracy'],
            'f1': test_metrics['f1'],
        }
    }, final_model_path)
    print(f"💾 Final model saved to {final_model_path}")
    
    return model, test_metrics, history


# ─── CLI Entry Point ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train CNN Fixation/Saccade Classifier")
    parser.add_argument('--epochs', type=int, default=50, help='Max epochs')
    parser.add_argument('--batch-size', type=int, default=256, help='Batch size')
    parser.add_argument('--lr', type=float, default=1e-3, help='Learning rate')
    parser.add_argument('--model', type=str, default='cnn', choices=['cnn', 'lstm'], help='Model type')
    parser.add_argument('--max-subjects', type=int, default=None, help='Limit subjects (for testing)')
    parser.add_argument('--device', type=str, default='auto', help='Device: auto/cuda/cpu')
    parser.add_argument('--rounds', type=str, nargs='+', default=['Round_1', 'Round_2'], help='Rounds to use')
    
    args = parser.parse_args()
    
    config = DEFAULT_CONFIG.copy()
    config.update({
        'epochs': args.epochs,
        'batch_size': args.batch_size,
        'learning_rate': args.lr,
        'model_type': args.model,
        'max_subjects': args.max_subjects,
        'device': args.device,
        'rounds': args.rounds,
    })
    
    model, test_metrics, history = train(config)
