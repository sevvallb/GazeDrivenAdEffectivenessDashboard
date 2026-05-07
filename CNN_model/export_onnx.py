"""
Export trained CNN model to ONNX format for lightweight inference.
Usage: python export_onnx.py
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
import os

class GazeClassifierCNN(nn.Module):
    """Same architecture as training — must match exactly."""
    def __init__(self, in_f=6, nc=2, drop=0.3):
        super().__init__()
        self.conv1 = nn.Conv1d(in_f, 32, 5, padding=2)
        self.bn1 = nn.BatchNorm1d(32)
        self.conv2 = nn.Conv1d(32, 64, 5, padding=2)
        self.bn2 = nn.BatchNorm1d(64)
        self.conv3 = nn.Conv1d(64, 128, 3, padding=1)
        self.bn3 = nn.BatchNorm1d(128)
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.drop = nn.Dropout(drop)
        self.fc1 = nn.Linear(128, 64)
        self.fc2 = nn.Linear(64, nc)

    def forward(self, x):
        x = x.permute(0, 2, 1)
        x = F.relu(self.bn1(self.conv1(x)))
        x = F.relu(self.bn2(self.conv2(x)))
        x = F.relu(self.bn3(self.conv3(x)))
        x = self.pool(x).squeeze(-1)
        return self.fc2(F.relu(self.fc1(self.drop(x))))


def export():
    # Load checkpoint
    ckpt_path = os.path.join(os.path.dirname(__file__), 'checkpoints', 'gaze_classifier_final.pth')
    if not os.path.exists(ckpt_path):
        print(f"Checkpoint bulunamadi: {ckpt_path}")
        return

    ckpt = torch.load(ckpt_path, map_location='cpu', weights_only=False)
    
    # Create model and load weights
    model = GazeClassifierCNN()
    model.load_state_dict(ckpt['model_state_dict'])
    model.eval()
    
    # Dummy input: (batch=1, seq_len=50, features=6)
    dummy = torch.randn(1, 50, 6)
    
    # Export
    onnx_path = os.path.join(os.path.dirname(__file__), 'checkpoints', 'gaze_classifier.onnx')
    torch.onnx.export(
        model,
        dummy,
        onnx_path,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        },
        opset_version=14,
        dynamo=False
    )
    
    pth_size = os.path.getsize(ckpt_path) / 1024
    onnx_size = os.path.getsize(onnx_path) / 1024
    print(f"PyTorch: {pth_size:.0f} KB")
    print(f"ONNX:    {onnx_size:.0f} KB")
    print(f"Kaydedildi: {onnx_path}")

    # Verify
    try:
        import onnxruntime as ort
        import numpy as np
        sess = ort.InferenceSession(onnx_path)
        result = sess.run(None, {'input': dummy.numpy()})
        
        # Compare with PyTorch output
        with torch.no_grad():
            pt_out = model(dummy).numpy()
        
        diff = abs(pt_out - result[0]).max()
        print(f"PyTorch vs ONNX max diff: {diff:.8f}")
        print("✅ ONNX export basarili!" if diff < 1e-5 else "⚠️ Buyuk fark var!")
    except ImportError:
        print("onnxruntime yuklu degil, dogrulama atlandi.")
        print("pip install onnxruntime ile yukleyebilirsin.")


if __name__ == '__main__':
    export()
