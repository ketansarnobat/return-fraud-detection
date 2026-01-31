# Step-by-Step Instructions to Run Fraud Detection Pipeline

## STEP 1: Update Configuration File

### Open config.yaml
1. Open file: `config.yaml`
2. Find this section:
```yaml
thresholds:
  fraud_detection: 0.70
  warning_threshold: 0.75
```

### Change to New Thresholds
Replace with:
```yaml
thresholds:
  fraud_detection: 0.50
  warning_threshold: 0.55
```

### Save File
- Save the file (Ctrl+S)

---

## STEP 2: Run Pipeline with New Settings

### Open Command Prompt
1. Open PowerShell/CMD
2. Navigate to pipeline directory:
```bash
cd "c:\Users\Hp\OneDrive\Desktop\dataset main\fraud_detection_pipeline"
```

### Run Pipeline
Execute this command:
```bash
python run_pipeline.py --config config.yaml --batch-size 1
```

### Wait for Completion
- You will see progress bar
- Processing takes ~3 minutes
- Should say "Pipeline completed successfully!" at end

**Expected Output:**
```
Processing products: 100%|████████████| 42/42 [03:00<00:00, 4.3s/it]
Total Products: 42
Genuine: 7 (16.7%)
Suspicious: 6 (14.3%)
Fraudulent: 29 (69.0%)
```

---

## STEP 3: Check Results

### View Full Results
```bash
cat results/results/fraud_detection_results.json
```

### Analyze Distribution
```bash
python calibrate_thresholds.py
```

### Expected Output (from calibration):
```
Loaded 42 results

SIMILARITY DISTRIBUTION
Min:    0.0924
Max:    0.6847
Mean:   0.4165
Median: 0.4065

SIMILARITY BINS
  < 0.30    :   7 ( 16.7%)
  0.30-0.40 :  14 ( 33.3%)
  0.40-0.50 :   8 ( 19.0%)
  0.50-0.60 :  11 ( 26.2%)
  0.60-0.70 :   2 (  4.8%)

With thresholds 0.50/0.55:
  Genuine:    7 (16.7%)
  Suspicious: 6 (14.3%)
  Fraudulent: 29 (69.0%)
```

---

## STEP 4: Test REST API

### Make Sure API is Running
Check if Flask API is still running. If not:
```bash
python api.py --config config.yaml --port 5000
```

### Test Health Endpoint (New Terminal)
```bash
curl http://localhost:5000/health
```

**Should return:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-28T...",
  "model": "dinov2_vitb14"
}
```

### Test Model Info
```bash
curl http://localhost:5000/api/v1/model-info
```

---

## STEP 5: Run Single Product Test (Optional)

### Option A: Using Python API
Create file `test_single.py`:
```python
from inference import FraudDetectionInference
from pathlib import Path

inference = FraudDetectionInference("config.yaml")
base = Path("c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset")

result = inference.check_product(
    product_id="test_product_001",
    delivery_images={
        'top': str(base / "delivery/product_001/top.png"),
        'bottom': str(base / "delivery/product_001/bottom.png"),
        'front': str(base / "delivery/product_001/front.png"),
        'back': str(base / "delivery/product_001/back.png"),
        'left': str(base / "delivery/product_001/left.png"),
        'right': str(base / "delivery/product_001/top.png"),
    },
    return_images={
        'top': str(base / "return/product_001/top.png"),
        'bottom': str(base / "return/product_001/bottom.png"),
        'front': str(base / "return/product_001/front.png"),
        'back': str(base / "return/product_001/back.png"),
        'left': str(base / "return/product_001/left.png"),
        'right': str(base / "return/product_001/top.png"),
    }
)

print(f"Status: {result['fraud_status']}")
print(f"Similarity: {result['overall_similarity']:.4f}")
print(f"Confidence: {result['confidence']:.2%}")
```

Run:
```bash
python test_single.py
```

### Option B: Using REST API
```bash
curl -X POST http://localhost:5000/api/v1/check-fraud ^
  -H "Content-Type: application/json" ^
  -d "{\"product_id\": \"test\", \"delivery_images\": {\"top\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/top.png\", \"bottom\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/bottom.png\", \"front\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/front.png\", \"back\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/back.png\", \"left\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/left.png\", \"right\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001/top.png\"}, \"return_images\": {\"top\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/top.png\", \"bottom\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/bottom.png\", \"front\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/front.png\", \"back\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/back.png\", \"left\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/left.png\", \"right\": \"c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001/top.png\"}}"
```

---

## COMPLETE CHECKLIST

### Before Running
- [ ] Python 3.12 installed
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] config.yaml updated with new thresholds
- [ ] Dataset directory exists
- [ ] Results directory exists

### During Running
- [ ] Pipeline shows progress bar
- [ ] No error messages
- [ ] Process completes successfully
- [ ] Results saved to JSON

### After Running
- [ ] View results with `cat results/results/fraud_detection_results.json`
- [ ] Run calibration analysis
- [ ] Verify expected results
- [ ] Check API health
- [ ] Review per-product similarities

---

## QUICK REFERENCE COMMANDS

### One-Time Setup
```bash
cd "c:\Users\Hp\OneDrive\Desktop\dataset main\fraud_detection_pipeline"
pip install -r requirements.txt
```

### Update Thresholds
Edit `config.yaml`:
- `fraud_detection: 0.50`
- `warning_threshold: 0.55`

### Run Pipeline
```bash
python run_pipeline.py --config config.yaml --batch-size 1
```

### Analyze Results
```bash
python calibrate_thresholds.py
```

### View Results
```bash
cat results/results/fraud_detection_results.json
```

### Start API
```bash
python api.py --config config.yaml --port 5000
```

### Test API
```bash
curl http://localhost:5000/health
curl http://localhost:5000/api/v1/model-info
```

---

## TROUBLESHOOTING

### Issue: "Module not found"
**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: "Config file not found"
**Solution:**
```bash
# Make sure you're in the right directory
cd "c:\Users\Hp\OneDrive\Desktop\dataset main\fraud_detection_pipeline"
```

### Issue: "Dataset not found"
**Solution:**
```bash
# Verify dataset exists:
dir "c:\Users\Hp\OneDrive\Desktop\dataset main\ve2dataset\fraud_detection_dataset"
```

### Issue: "API already running on port 5000"
**Solution:**
```bash
# Kill existing process
taskkill /F /IM python.exe
# Or use different port:
python api.py --config config.yaml --port 5001
```

### Issue: "Out of memory"
**Solution:**
- Use smaller model: Change `config.yaml` to `dinov2_vits14`
- Or use GPU if available
- Or reduce batch size

---

## UNDERSTANDING THE RESULTS

### Fraud Status Values
| Value | Meaning | Action |
|-------|---------|--------|
| genuine | Product matches (similarity > 0.55) | Accept return |
| suspicious | Possible differences (0.50-0.55) | Manual review |
| fraudulent | Significant differences (< 0.50) | Reject return |

### Similarity Score
- **1.0**: Identical
- **0.75**: Very similar
- **0.50**: Moderate difference
- **0.25**: Very different
- **0.0**: Completely different

### Example Result
```json
{
  "product_id": "product_001",
  "fraud_status": "suspicious",
  "overall_similarity": 0.5919,
  "confidence": 0.1544,
  "angle_similarities": {
    "top": 0.6724,
    "bottom": 0.5031,
    "front": 0.3616,
    "back": 0.7688,
    "left": 0.6724
  },
  "flagged_angles": ["top", "bottom", "left", "front"]
}
```

**Interpretation:**
- Similarity 0.5919 = between suspicious (0.50) and normal (0.55) boundary
- Status: SUSPICIOUS = needs manual review
- Flagged angles: front has lowest similarity (0.3616)

---

## NEXT STEPS AFTER RUNNING

### 1. Review Results
- Check which products are genuine/suspicious/fraudulent
- Look at per-angle similarities
- Identify patterns

### 2. Validate Accuracy
- Manually check some suspicious products
- Verify if classifications make sense
- Adjust thresholds if needed

### 3. Fine-Tune Thresholds
If needed:
- More false positives: Lower thresholds
- More false negatives: Raise thresholds
- Then re-run pipeline

### 4. Integrate with System
- Use Python API to check individual products
- Or use REST API for HTTP requests
- Or batch process large sets

### 5. Deploy to Production
- See DEPLOYMENT.md for Docker/K8s
- Set up monitoring
- Configure error handling

---

## SUPPORT

### Documentation
- **QUICKSTART.md** - Quick reference
- **README.md** - Full guide
- **API_USAGE.md** - REST API details
- **RESULTS_ANALYSIS.md** - Understanding results

### Files
- **config.yaml** - Configuration
- **results/** - Output directory
- **example_usage.py** - Code examples

### Commands
```bash
python test_setup.py          # Verify installation
python quick_test.py          # Test functionality
python test_api.py            # Test REST API
python calibrate_thresholds.py # Analyze results
```

---

**You're all set! Follow the steps above and your fraud detection system will be running. Good luck!** 🚀
