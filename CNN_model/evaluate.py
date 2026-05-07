"""
Evaluation & Visualization for CNN Fixation/Saccade Classifier

Generates:
- Classification report
- Confusion matrix heatmap
- Training curves (loss, accuracy, F1)
- ROC curve
- Sample predictions visualization
- I-VT vs CNN comparison analysis
"""

import os
import json
import argparse

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    classification_report, confusion_matrix, 
    roc_curve, auc, precision_recall_curve
)

import torch
from torch.utils.data import DataLoader

from data_loader import (
    load_gazebase_dataset, split_by_subject, GazeBaseDataset
)
from model import get_model


# ─── Plot Styling ────────────────────────────────────────────────────────────

plt.style.use('seaborn-v0_8-darkgrid')
COLORS = {
    'fixation': '#4CAF50',
    'saccade': '#FF5722',
    'train': '#2196F3',
    'val': '#FF9800',
    'primary': '#1976D2',
    'secondary': '#D32F2F',
}

LABEL_NAMES = ['Fixation', 'Saccade']


# ─── Visualization Functions ────────────────────────────────────────────────

def plot_training_curves(history: list, output_dir: str):
    """Plot training and validation loss, accuracy, and F1 curves."""
    epochs = [h['epoch'] for h in history]
    
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    # Loss
    axes[0].plot(epochs, [h['train_loss'] for h in history], 
                label='Train', color=COLORS['train'], linewidth=2)
    axes[0].plot(epochs, [h['val_loss'] for h in history], 
                label='Validation', color=COLORS['val'], linewidth=2)
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Loss')
    axes[0].set_title('Training & Validation Loss')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Accuracy
    axes[1].plot(epochs, [h['train_accuracy'] for h in history], 
                label='Train', color=COLORS['train'], linewidth=2)
    axes[1].plot(epochs, [h['val_accuracy'] for h in history], 
                label='Validation', color=COLORS['val'], linewidth=2)
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Accuracy')
    axes[1].set_title('Training & Validation Accuracy')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].set_ylim([0.5, 1.0])
    
    # F1 Score
    axes[2].plot(epochs, [h['val_f1'] for h in history], 
                label='Macro F1', color=COLORS['primary'], linewidth=2)
    axes[2].plot(epochs, [h['val_f1_fixation'] for h in history], 
                label='Fixation F1', color=COLORS['fixation'], linewidth=2)
    axes[2].plot(epochs, [h['val_f1_saccade'] for h in history], 
                label='Saccade F1', color=COLORS['saccade'], linewidth=2)
    axes[2].set_xlabel('Epoch')
    axes[2].set_ylabel('F1 Score')
    axes[2].set_title('Validation F1 Scores')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    axes[2].set_ylim([0.0, 1.0])
    
    plt.tight_layout()
    path = os.path.join(output_dir, 'training_curves.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {path}")


def plot_confusion_matrix(cm: np.ndarray, output_dir: str):
    """Plot confusion matrix as a heatmap."""
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Normalize
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True) * 100
    
    # Annotations: count + percentage
    annot = np.empty_like(cm, dtype=object)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            annot[i, j] = f"{cm[i,j]:,}\n({cm_norm[i,j]:.1f}%)"
    
    sns.heatmap(
        cm_norm, annot=annot, fmt='', cmap='Blues',
        xticklabels=LABEL_NAMES, yticklabels=LABEL_NAMES,
        ax=ax, vmin=0, vmax=100, linewidths=1, linecolor='white',
        annot_kws={'size': 14}
    )
    ax.set_xlabel('Predicted Label', fontsize=12)
    ax.set_ylabel('True Label', fontsize=12)
    ax.set_title('Confusion Matrix — CNN Fixation/Saccade Classifier', fontsize=14)
    
    plt.tight_layout()
    path = os.path.join(output_dir, 'confusion_matrix.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {path}")


def plot_roc_curve(labels: np.ndarray, probs: np.ndarray, output_dir: str):
    """Plot ROC curve for the saccade class."""
    fpr, tpr, _ = roc_curve(labels, probs[:, 1])
    roc_auc = auc(fpr, tpr)
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # ROC Curve
    axes[0].plot(fpr, tpr, color=COLORS['primary'], linewidth=2, 
                label=f'ROC Curve (AUC = {roc_auc:.3f})')
    axes[0].plot([0, 1], [0, 1], 'k--', alpha=0.3)
    axes[0].set_xlabel('False Positive Rate')
    axes[0].set_ylabel('True Positive Rate')
    axes[0].set_title('ROC Curve — Saccade Detection')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Precision-Recall Curve
    precision, recall, _ = precision_recall_curve(labels, probs[:, 1])
    axes[1].plot(recall, precision, color=COLORS['secondary'], linewidth=2)
    axes[1].set_xlabel('Recall')
    axes[1].set_ylabel('Precision')
    axes[1].set_title('Precision-Recall Curve — Saccade Detection')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    path = os.path.join(output_dir, 'roc_pr_curves.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {path}")


def plot_sample_predictions(X_test: np.ndarray, y_test: np.ndarray, 
                            y_pred: np.ndarray, output_dir: str, n_samples: int = 6):
    """Plot sample windows with true vs predicted labels."""
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    axes = axes.flatten()
    
    # Find interesting samples (mix of correct and incorrect)
    correct_mask = y_test == y_pred
    incorrect_indices = np.where(~correct_mask)[0]
    correct_indices = np.where(correct_mask)[0]
    
    # Select samples
    n_incorrect = min(2, len(incorrect_indices))
    n_correct = n_samples - n_incorrect
    
    sample_indices = []
    if len(incorrect_indices) > 0:
        sample_indices.extend(np.random.choice(incorrect_indices, n_incorrect, replace=False))
    if len(correct_indices) > 0:
        sample_indices.extend(np.random.choice(correct_indices, n_correct, replace=False))
    
    for i, idx in enumerate(sample_indices[:n_samples]):
        ax = axes[i]
        window = X_test[idx]  # (50, 6)
        
        # Plot x and y trajectories
        time_steps = np.arange(window.shape[0])
        ax.plot(time_steps, window[:, 0], label='x', color='#2196F3', alpha=0.8)
        ax.plot(time_steps, window[:, 1], label='y', color='#FF9800', alpha=0.8)
        ax.plot(time_steps, window[:, 4], label='velocity', color='#9C27B0', alpha=0.5, linestyle='--')
        
        true_label = LABEL_NAMES[y_test[idx]]
        pred_label = LABEL_NAMES[y_pred[idx]]
        is_correct = y_test[idx] == y_pred[idx]
        
        color = 'green' if is_correct else 'red'
        symbol = '✓' if is_correct else '✗'
        
        ax.set_title(f'{symbol} True: {true_label} | Pred: {pred_label}', 
                     color=color, fontweight='bold')
        ax.set_xlabel('Time Step')
        ax.set_ylabel('Normalized Value')
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(True, alpha=0.3)
    
    plt.suptitle('Sample Predictions — CNN Fixation/Saccade Classifier', fontsize=14)
    plt.tight_layout()
    path = os.path.join(output_dir, 'sample_predictions.png')
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {path}")


def generate_report(test_metrics: dict, history: list, config: dict, output_dir: str):
    """Generate a text-based evaluation report."""
    report_lines = [
        "=" * 60,
        "  CNN Fixation/Saccade Classification — Evaluation Report",
        "=" * 60,
        "",
        f"Model Type: {config.get('model_type', 'cnn').upper()}",
        f"Dataset: GazeBase v2.0 (Rounds: {config.get('rounds', [])})",
        f"Training Time: {config.get('training_time', 'N/A')}",
        f"Best Epoch: {config.get('best_epoch', 'N/A')}",
        "",
        "─" * 40,
        "  Test Set Performance",
        "─" * 40,
        f"  Accuracy:           {test_metrics['accuracy']:.4f}",
        f"  Precision (macro):  {test_metrics['precision']:.4f}",
        f"  Recall (macro):     {test_metrics['recall']:.4f}",
        f"  F1 Score (macro):   {test_metrics['f1']:.4f}",
        f"  F1 (Fixation):      {test_metrics['f1_fixation']:.4f}",
        f"  F1 (Saccade):       {test_metrics['f1_saccade']:.4f}",
        "",
        "  Confusion Matrix:",
        f"                    Pred Fix  Pred Sac",
    ]
    
    cm = test_metrics['confusion_matrix']
    report_lines.append(f"    True Fix        {cm[0][0]:>8}  {cm[0][1]:>8}")
    report_lines.append(f"    True Sac        {cm[1][0]:>8}  {cm[1][1]:>8}")
    report_lines.append("")
    report_lines.append("=" * 60)
    
    report_text = "\n".join(report_lines)
    
    path = os.path.join(output_dir, 'evaluation_report.txt')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(report_text)
    
    print(report_text)
    print(f"\n  Report saved to: {path}")


# ─── Main Evaluation Pipeline ───────────────────────────────────────────────

def evaluate_model(checkpoint_dir: str = None):
    """Full evaluation pipeline."""
    if checkpoint_dir is None:
        checkpoint_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'checkpoints')
    
    print("=" * 60)
    print("  CNN Evaluation Pipeline")
    print("=" * 60)
    
    # Load training results
    results_path = os.path.join(checkpoint_dir, 'training_results.json')
    if not os.path.exists(results_path):
        print(f"ERROR: Training results not found at {results_path}")
        print("Please run train.py first!")
        return
    
    with open(results_path, 'r') as f:
        results = json.load(f)
    
    history = results['history']
    test_metrics = results['test_metrics']
    config = results['config']
    
    # Create output directory for plots
    plots_dir = os.path.join(checkpoint_dir, 'plots')
    os.makedirs(plots_dir, exist_ok=True)
    
    print("\n📊 Generating visualizations...")
    
    # 1. Training curves
    plot_training_curves(history, plots_dir)
    
    # 2. Confusion matrix
    cm = np.array(test_metrics['confusion_matrix'])
    plot_confusion_matrix(cm, plots_dir)
    
    # 3. Load model and compute ROC/PR curves on test data
    model_path = os.path.join(checkpoint_dir, 'best_model.pth')
    if os.path.exists(model_path):
        print("\n🔄 Loading model for detailed evaluation...")
        
        checkpoint = torch.load(model_path, map_location='cpu', weights_only=False)
        model_config = checkpoint['config']
        
        # Parse config values (they may have been serialized as strings)
        dataset_root = model_config.get('dataset_root', 
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'GazeBase_v2_0'))
        rounds = model_config.get('rounds', ['Round_1', 'Round_2'])
        tasks = model_config.get('tasks', ['TEX', 'RAN', 'HSS', 'FXS'])
        
        # Recreate model
        model = get_model(
            model_type=model_config.get('model_type', 'cnn'),
            input_features=int(model_config.get('input_features', 6)),
            seq_len=int(model_config.get('seq_len', 50)),
            num_classes=int(model_config.get('num_classes', 2)),
            dropout=float(model_config.get('dropout', 0.3)),
        )
        model.load_state_dict(checkpoint['model_state_dict'])
        model.eval()
        
        # Load test data
        max_subjects = model_config.get('max_subjects')
        if isinstance(max_subjects, str) and max_subjects == 'None':
            max_subjects = None
        elif max_subjects is not None:
            max_subjects = int(max_subjects)
            
        X, y, subject_ids = load_gazebase_dataset(
            dataset_root=dataset_root,
            rounds=rounds if isinstance(rounds, list) else eval(rounds),
            tasks=tasks if isinstance(tasks, list) else eval(tasks),
            max_subjects=max_subjects,
            verbose=False
        )
        splits = split_by_subject(X, y, subject_ids)
        
        X_test, y_test = splits['test']
        test_dataset = GazeBaseDataset(X_test, y_test)
        test_loader = DataLoader(test_dataset, batch_size=256, shuffle=False)
        
        # Get probabilities
        all_probs = []
        all_preds = []
        with torch.no_grad():
            for batch_X, _ in test_loader:
                probs = torch.softmax(model(batch_X), dim=1).numpy()
                all_probs.append(probs)
                all_preds.append(np.argmax(probs, axis=1))
        
        all_probs = np.concatenate(all_probs)
        all_preds = np.concatenate(all_preds)
        
        # ROC and PR curves
        plot_roc_curve(y_test, all_probs, plots_dir)
        
        # Sample predictions
        plot_sample_predictions(X_test, y_test, all_preds, plots_dir)
    
    # 4. Generate text report
    config_for_report = config.copy()
    config_for_report['training_time'] = f"{results.get('training_time_seconds', 0):.0f}s"
    config_for_report['best_epoch'] = results.get('best_epoch', 'N/A')
    generate_report(test_metrics, history, config_for_report, plots_dir)
    
    print(f"\n✅ All evaluation outputs saved to: {plots_dir}")


# ─── CLI Entry Point ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate CNN Fixation/Saccade Classifier")
    parser.add_argument('--checkpoint-dir', type=str, default=None, help='Checkpoint directory')
    
    args = parser.parse_args()
    evaluate_model(args.checkpoint_dir)
