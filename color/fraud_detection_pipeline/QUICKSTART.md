# Quick Start Guide

## 5-Minute Setup

### 1. Install Dependencies
```bash
cd fraud_detection_pipeline
pip install -r requirements.txt
```

### 2. Run Pipeline on Your Dataset
```bash
python run_pipeline.py --config config.yaml --batch-size 1
```

### 3. Check Results
```bash
cat results/fraud_detection_results.json
```

---

## Use Cases

### Use Case 1: Check a Single Return

```python
from inference import FraudDetectionInference

# Initialize
inference = FraudDetectionInference("config.yaml")

# Check product
result = inference.check_product(
    product_id="order_12345",
    delivery_images={
        'top': '/path/to/delivery/top.png',
        'bottom': '/path/to/delivery/bottom.png',
        'front': '/path/to/delivery/front.png',
        'back': '/path/to/delivery/back.png',
        'left': '/path/to/delivery/left.png',
        'right': '/path/to/delivery/right.png',
    },
    return_images={
        'top': '/path/to/return/top.png',
        'bottom': '/path/to/return/bottom.png',
        'front': '/path/to/return/front.png',
        'back': '/path/to/return/back.png',
        'left': '/path/to/return/left.png',
        'right': '/path/to/return/right.png',
    }
)

# Make decision
if result['fraud_status'] == 'genuine':
    print("✓ Accept return - Product is genuine")
elif result['fraud_status'] == 'suspicious':
    print("⚠ Manual review needed")
else:
    print("✗ Reject return - Fraud detected")
```

### Use Case 2: Process Batch of Returns

```python
from inference import FraudDetectionInference

inference = FraudDetectionInference("config.yaml")

# Define batch
products = {
    'order_12345': {
        'delivery_images': {...},
        'return_images': {...}
    },
    'order_12346': {
        'delivery_images': {...},
        'return_images': {...}
    },
}

# Process
results = inference.batch_check(products)

# View summary
print(f"Total: {results['summary']['total_products']}")
print(f"Genuine: {results['summary']['genuine']}")
print(f"Fraudulent: {results['summary']['fraudulent']}")
```

### Use Case 3: Deploy as REST API

```bash
# Start API server
python api.py --config config.yaml --port 5000

# Check product via curl
curl -X POST http://localhost:5000/api/v1/check-fraud \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": "order_12345",
    "delivery_images": {
      "top": "/path/to/delivery/top.png",
      ...
    },
    "return_images": {
      "top": "/path/to/return/top.png",
      ...
    }
  }'

# Health check
curl http://localhost:5000/health
```

---

## Configuration Quick Reference

### Fraud Thresholds

```yaml
# Conservative (low false positives, more manual reviews)
thresholds:
  fraud_detection: 0.75      # Higher threshold = stricter
  warning_threshold: 0.80

# Balanced (recommended)
thresholds:
  fraud_detection: 0.70
  warning_threshold: 0.75

# Aggressive (high false positives, fewer reviews)
thresholds:
  fraud_detection: 0.60
  warning_threshold: 0.65
```

### Model Selection

```yaml
# Fast (CPU-friendly)
model:
  name: "dinov2_vits14"    # 384-dim, fastest

# Balanced (recommended)
model:
  name: "dinov2_vitb14"    # 768-dim, good quality

# High Quality (GPU recommended)
model:
  name: "dinov2_vitl14"    # 1024-dim, better accuracy
```

### GPU Configuration

```yaml
# Enable GPU
device:
  use_gpu: true
  gpu_device: 0    # First GPU

# Force CPU
device:
  use_gpu: false
```

---

## Understanding Results

### Result Fields

```json
{
  "product_id": "product_001",           // Your product ID
  "fraud_status": "genuine",             // genuine/suspicious/fraudulent
  "overall_similarity": 0.8234,          // 0-1 score (higher = more similar)
  "angle_similarities": {                // Per-angle scores
    "top": 0.8123,
    "bottom": 0.8456,
    "front": 0.8234,
    "back": 0.8345,
    "left": 0.8123,
    "right": 0.8234
  },
  "confidence": 0.87,                    // 0-1 confidence in decision
  "flagged_angles": []                   // Angles below threshold
}
```

### Decision Rules

| Overall Similarity | Status | Meaning | Action |
|---|---|---|---|
| > 0.75 | GENUINE | Product is authentic | ✓ Accept |
| 0.70-0.75 | SUSPICIOUS | Possible damage/wear | ⚠ Review |
| < 0.70 | FRAUDULENT | Significant differences | ✗ Reject |

### Example Interpretations

**High Similarity (0.92)**
```json
{
  "fraud_status": "genuine",
  "overall_similarity": 0.92,
  "flagged_angles": [],
  "confidence": 0.95
}
// Interpretation: Product returned as-is, no fraud
// Action: Accept return
```

**Suspicious Similarity (0.73)**
```json
{
  "fraud_status": "suspicious",
  "overall_similarity": 0.73,
  "flagged_angles": ["front", "back"],
  "confidence": 0.60
}
// Interpretation: Front/back views show minor differences
// Could be: Wear, dust, or attempted swap
// Action: Manual inspection of front/back images
```

**Low Similarity (0.54)**
```json
{
  "fraud_status": "fraudulent",
  "overall_similarity": 0.54,
  "flagged_angles": ["top", "bottom", "front", "back"],
  "confidence": 0.98
}
// Interpretation: Multiple angles show significant differences
// Likely: Completely different product
// Action: Reject return, investigate
```

---

## Common Issues & Solutions

### Issue: "Out of Memory"
```yaml
# Solution: Use smaller model
model:
  name: "dinov2_vits14"   # Instead of vitl14

# Or reduce batch size
batch:
  batch_size: 1
```

### Issue: "GPU not detected"
```bash
# Check GPU availability
python -c "import torch; print(torch.cuda.is_available())"

# Solution: Force CPU in config
device:
  use_gpu: false
```

### Issue: "Missing image files"
```
Error: FileNotFoundError: Delivery image not found
Solution: 
  1. Check paths are correct
  2. Verify images exist
  3. Check file permissions
  4. Use absolute paths, not relative
```

### Issue: "Slow processing"
```
# Enable GPU for speed boost
device:
  use_gpu: true

# Use smaller model (still good quality)
model:
  name: "dinov2_vits14"

# Increase batch size (if memory allows)
batch:
  batch_size: 32
```

---

## Example Workflow

### Step 1: Capture Images
```
During Delivery:
└─ product_001/
   ├─ top.png (camera overhead)
   ├─ bottom.png (flip product)
   ├─ front.png
   ├─ back.png
   ├─ left.png (90° rotation)
   └─ right.png (90° rotation)

During Return:
└─ product_001/
   ├─ top.png (same angles as delivery)
   ├─ bottom.png
   ├─ front.png
   ├─ back.png
   ├─ left.png
   └─ right.png
```

### Step 2: Run Detection
```bash
python -c "
from inference import FraudDetectionInference

inference = FraudDetectionInference('config.yaml')
result = inference.check_product(
    product_id='product_001',
    delivery_images={...},
    return_images={...}
)
print(f'Status: {result[\"fraud_status\"]}')"
```

### Step 3: Make Decision
```python
if result['fraud_status'] == 'genuine':
    # Accept return, refund customer
    process_refund(order_id)
elif result['fraud_status'] == 'suspicious':
    # Send to QA team for manual review
    create_qa_ticket(order_id, result)
else:
    # Reject return, investigate
    create_fraud_ticket(order_id, result)
```

---

## Performance Tips

### For Speed
```yaml
# Fast setup
model:
  name: "dinov2_vits14"     # Fastest model
device:
  use_gpu: true             # GPU acceleration
batch:
  batch_size: 32            # Process multiple at once
```

### For Accuracy
```yaml
# High accuracy
model:
  name: "dinov2_vitl14"     # Better features
comparison:
  metric: "cosine"          # More stable
  aggregate_method: "mean"  # Robust aggregation
```

### For Balanced
```yaml
# Recommended setup
model:
  name: "dinov2_vitb14"     # Good quality/speed
device:
  use_gpu: true             # GPU if available
batch:
  batch_size: 8             # Reasonable batch
```

---

## Next Steps

1. **Adjust Thresholds**: Test different values on your data
2. **Monitor Results**: Track false positives/negatives
3. **Collect Feedback**: Improve decision rules
4. **Deploy to Production**: Use REST API
5. **Integrate with System**: Connect to your order management

---

## Support

- **Documentation**: See README.md and ARCHITECTURE.md
- **Examples**: Run example_usage.py for demonstrations
- **Configuration**: Edit config.yaml for parameters
- **Logging**: Check logs for debugging
