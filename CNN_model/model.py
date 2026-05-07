"""
1D-CNN Model for Fixation/Saccade Classification

Architecture:
    Input: (batch, window_size=50, features=6)
    → 3 × Conv1D blocks with BatchNorm + ReLU
    → Global Average Pooling
    → Dropout → FC layers → Binary Classification
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class GazeClassifierCNN(nn.Module):
    """
    1D Convolutional Neural Network for classifying gaze sequences
    as fixation or saccade.
    
    Input:  (batch, seq_len, features) — e.g., (B, 50, 6)
    Output: (batch, 2) — logits for [fixation, saccade]
    """
    
    def __init__(
        self,
        input_features: int = 6,
        seq_len: int = 50,
        num_classes: int = 2,
        dropout: float = 0.3
    ):
        super().__init__()
        
        self.input_features = input_features
        self.seq_len = seq_len
        self.num_classes = num_classes
        
        # Conv1D expects (batch, channels, seq_len)
        # We'll permute input from (batch, seq_len, features) → (batch, features, seq_len)
        
        # Block 1: Capture local patterns
        self.conv1 = nn.Conv1d(input_features, 32, kernel_size=5, padding=2)
        self.bn1 = nn.BatchNorm1d(32)
        
        # Block 2: Capture medium-range patterns
        self.conv2 = nn.Conv1d(32, 64, kernel_size=5, padding=2)
        self.bn2 = nn.BatchNorm1d(64)
        
        # Block 3: Capture broader patterns
        self.conv3 = nn.Conv1d(64, 128, kernel_size=3, padding=1)
        self.bn3 = nn.BatchNorm1d(128)
        
        # Global Average Pooling → reduces (B, 128, seq_len) to (B, 128)
        self.global_pool = nn.AdaptiveAvgPool1d(1)
        
        # Classifier head
        self.dropout = nn.Dropout(dropout)
        self.fc1 = nn.Linear(128, 64)
        self.fc2 = nn.Linear(64, num_classes)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            x: Input tensor of shape (batch, seq_len, features)
        
        Returns:
            Logits of shape (batch, num_classes)
        """
        # Permute: (B, seq_len, features) → (B, features, seq_len)
        x = x.permute(0, 2, 1)
        
        # Conv blocks
        x = F.relu(self.bn1(self.conv1(x)))
        x = F.relu(self.bn2(self.conv2(x)))
        x = F.relu(self.bn3(self.conv3(x)))
        
        # Global average pooling
        x = self.global_pool(x)  # (B, 128, 1)
        x = x.squeeze(-1)       # (B, 128)
        
        # Classifier
        x = self.dropout(x)
        x = F.relu(self.fc1(x))
        x = self.fc2(x)
        
        return x
    
    def predict(self, x: torch.Tensor) -> torch.Tensor:
        """Get predicted class labels."""
        with torch.no_grad():
            logits = self.forward(x)
            return torch.argmax(logits, dim=1)
    
    def predict_proba(self, x: torch.Tensor) -> torch.Tensor:
        """Get class probabilities."""
        with torch.no_grad():
            logits = self.forward(x)
            return F.softmax(logits, dim=1)


class GazeClassifierLSTM(nn.Module):
    """
    Alternative LSTM-based model for comparison.
    Better at capturing long-range temporal dependencies.
    """
    
    def __init__(
        self,
        input_features: int = 6,
        hidden_size: int = 64,
        num_layers: int = 2,
        num_classes: int = 2,
        dropout: float = 0.3
    ):
        super().__init__()
        
        self.lstm = nn.LSTM(
            input_size=input_features,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=True
        )
        
        self.dropout = nn.Dropout(dropout)
        self.fc1 = nn.Linear(hidden_size * 2, 64)  # *2 for bidirectional
        self.fc2 = nn.Linear(64, num_classes)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: (batch, seq_len, features)
        Returns:
            logits: (batch, num_classes)
        """
        # LSTM output: (batch, seq_len, hidden*2)
        lstm_out, _ = self.lstm(x)
        
        # Take the last timestep output
        x = lstm_out[:, -1, :]  # (batch, hidden*2)
        
        x = self.dropout(x)
        x = F.relu(self.fc1(x))
        x = self.fc2(x)
        
        return x


def get_model(model_type: str = 'cnn', **kwargs) -> nn.Module:
    """
    Factory function to create a model.
    
    Args:
        model_type: 'cnn' or 'lstm'
        **kwargs: Model-specific arguments
    
    Returns:
        nn.Module instance
    """
    if model_type == 'cnn':
        return GazeClassifierCNN(**kwargs)
    elif model_type == 'lstm':
        return GazeClassifierLSTM(**kwargs)
    else:
        raise ValueError(f"Unknown model type: {model_type}")


def count_parameters(model: nn.Module) -> int:
    """Count total trainable parameters."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# ─── Main (for testing) ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("Model Architecture Test")
    print("=" * 60)
    
    # Test CNN
    cnn = GazeClassifierCNN(input_features=6, seq_len=50, num_classes=2)
    print(f"\nCNN Model:")
    print(cnn)
    print(f"  Parameters: {count_parameters(cnn):,}")
    
    # Test with dummy input
    dummy_input = torch.randn(4, 50, 6)  # batch=4, seq=50, features=6
    output = cnn(dummy_input)
    print(f"  Input shape:  {dummy_input.shape}")
    print(f"  Output shape: {output.shape}")
    print(f"  Output: {output}")
    
    # Test predictions
    preds = cnn.predict(dummy_input)
    probs = cnn.predict_proba(dummy_input)
    print(f"  Predictions: {preds}")
    print(f"  Probabilities: {probs}")
    
    # Test LSTM
    lstm = GazeClassifierLSTM(input_features=6, num_classes=2)
    print(f"\nLSTM Model:")
    print(f"  Parameters: {count_parameters(lstm):,}")
    output_lstm = lstm(dummy_input)
    print(f"  Output shape: {output_lstm.shape}")
    
    print("\n✅ Model test passed!")
