# Model Training Guide

## Overview

You now have a complete training pipeline to fine-tune the fraud detection model on your dataset.

## What Gets Trained?

- **Comparison Head**: A small neural network (512 → 256 → 1 neurons) that learns to compare delivery vs return product features
- **Feature Extractor**: Pre-trained DINOv2 is frozen (not trained), only the comparison head is trained
- **Architecture**: Uses DINOv2 for feature extraction + custom comparison layer

## Before Training

### 1. Prepare Your Dataset

Your dataset structure:
```
ve2dataset/fraud_detection_dataset/
├── delivery/
│   ├── product_001/
│   │   ├── top.png
│   │   ├── bottom.png
│   │   ├── front.png
│   │   ├── back.png
│   │   ├── left.png
│   │   └── right.png
│   ├── product_002/
│   └── ...
└── return/
    ├── product_001/
    ├── product_002/
    └── ...
```

**Current**: ~13 products ✓

### 2. (Optional) Create Labels File

Create `labels.json` for ground truth:
```json
{
  "product_001": 1,
  "product_002": 1,
  "product_003": 0,
  "...": "..."
}
```
- `1` = Genuine (same product returned)
- `0` = Fraudulent (different product)

If not provided: assumes all products are genuine (1).

## Training

### Start Training

```bash
python train_model.py
```

### What Happens

1. **Load dataset** - Finds all product pairs from delivery/return directories
2. **Initialize model** - Creates DINOv2 feature extractor + comparison head
3. **Training loop** (10 epochs):
   - Extract features from 6 angles each
   - Compare delivery vs return features
   - Train comparison head with Binary Cross-Entropy loss
   - Validate accuracy
4. **Save weights** - Saves to `results/models/best_model.pth`

### Output Files

After training completes:
```
results/models/
├── best_model.pth (best weights)
├── final_model.pth (final epoch weights)
└── training_history.json (loss/accuracy curves)
```

## Using Trained Model

The inference system automatically detects trained weights:

```bash
python web_ui.py
```

It will:
- ✓ Use trained model if `results/models/best_model.pth` exists
- ✓ Fall back to pre-trained DINOv2 if no trained weights found

## Training Configuration

Adjust in `config.yaml`:

```yaml
batch:
  batch_size: 32  # Reduce if out of memory
  num_workers: 4

device:
  use_gpu: false  # Set true if you have GPU
  gpu_device: 0
```

## Monitoring Training

The training script prints:
```
Epoch 1/10
Training: [████████████░░░░] 9/13
Train Loss: 0.4321 | Val Loss: 0.3891 | Val Accuracy: 0.7692

Epoch 2/10
Training: [████████████░░░░] 9/13
Train Loss: 0.3456 | Val Loss: 0.2934 | Val Accuracy: 0.8462
```

Watch for:
- **Train loss**: Should decrease
- **Val accuracy**: Should increase
- **Overfitting**: If val_loss increases while train_loss decreases

## Hardware Requirements

- **CPU**: ~5-10 minutes per epoch (with 13 products)
- **GPU**: ~30-60 seconds per epoch
- **Memory**: ~4GB RAM (CPU) or ~2GB VRAM (GPU)

## Next Steps After Training

### 1. Evaluate Model
```bash
python test_api.py
```

### 2. Adjust Thresholds
Update `config.yaml` thresholds based on results:
```yaml
thresholds:
  fraud_detection: 0.50
  warning_threshold: 0.55
```

### 3. Add More Data
To improve training:
- Collect more product images
- Label genuine vs fraudulent returns
- Re-run training

### 4. Deploy
Once satisfied with results:
```bash
python api.py --host 0.0.0.0 --port 5000
```

## Troubleshooting

### Out of Memory
- Reduce `batch_size` in config.yaml
- Use CPU instead of GPU

### Training stops with error
- Check all products have 6 images each
- Verify image file names: top.png, bottom.png, etc.
- Check file permissions

### Low accuracy
- Add more labeled data
- Train for more epochs
- Adjust learning rate in train_model.py (line 242)

## Architecture Details

```
Input Images (6 angles each)
        ↓
DINOv2 Feature Extractor (frozen)
        ↓
768-dim features (per angle)
        ↓
Mean aggregation across angles
        ↓
Concatenate delivery + return features (1536-dim)
        ↓
Comparison Head (trainable)
        ↓
Binary classification: Genuine/Fraudulent
```

## Model Files

- **best_model.pth**: Best validation weights (use for inference)
- **final_model.pth**: Final epoch weights
- **training_history.json**: Loss and accuracy per epoch

To load trained model manually:
```python
import torch
model_weights = torch.load("results/models/best_model.pth")
```

## Questions?

See the inline comments in `train_model.py` for detailed explanations.
