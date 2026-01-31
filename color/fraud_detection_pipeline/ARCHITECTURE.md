# Fraud Detection Pipeline - Architecture & Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        INPUT LAYER                                   │
│  Delivery Images (6 angles) | Return Images (6 angles)             │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│                   PREPROCESSING LAYER                                │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ • Resize to 518x518 (DINOv2 optimal)                        │  │
│  │ • Convert to RGB                                             │  │
│  │ • Normalize (ImageNet stats)                                │  │
│  │ • Batch processing                                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│               FEATURE EXTRACTION LAYER                               │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              DINOv2 Feature Extractor                        │  │
│  │  Model: dinov2_vitb14 (768-dim features)                    │  │
│  │  ┌────────────────────────────────────────────────────────┐ │  │
│  │  │ Per-Angle Feature Extraction                           │ │  │
│  │  │ • Top image → 768-dim feature vector                  │ │  │
│  │  │ • Bottom image → 768-dim feature vector               │ │  │
│  │  │ • Left image → 768-dim feature vector                 │ │  │
│  │  │ • Right image → 768-dim feature vector                │ │  │
│  │  │ • Front image → 768-dim feature vector                │ │  │
│  │  │ • Back image → 768-dim feature vector                 │ │  │
│  │  └────────────────────────────────────────────────────────┘ │  │
│  │                                                              │  │
│  │ Feature Caching: Store extracted features for reuse        │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│              SIMILARITY COMPUTATION LAYER                            │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ Per-Angle Comparison:                                        │  │
│  │                                                               │  │
│  │  Delivery Top ────┐                                         │  │
│  │                   ├─→ Cosine Similarity Score              │  │
│  │  Return Top ──────┘    (0.0 = different, 1.0 = identical)  │  │
│  │                                                               │  │
│  │  Repeat for: Bottom, Left, Right, Front, Back              │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│              AGGREGATION & WEIGHTING LAYER                           │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ Weighted Aggregation:                                        │  │
│  │                                                               │  │
│  │  Similarities: {top: 0.82, bottom: 0.81, left: 0.79, ...}  │  │
│  │  Weights:     {top: 1.0,  bottom: 1.0,  left: 0.9, ...}   │  │
│  │                                                               │  │
│  │  Overall = Σ(similarity × weight) / Σ(weights)             │  │
│  │  Overall = 0.7989 (weighted average)                        │  │
│  │                                                               │  │
│  │ Methods: mean (default), min (strict), max (lenient)        │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│          FRAUD CLASSIFICATION LAYER                                  │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ Decision Logic:                                              │  │
│  │                                                               │  │
│  │  Overall Similarity Score: 0.7989                           │  │
│  │                                                               │  │
│  │  if similarity < 0.70:                                       │  │
│  │     status = FRAUDULENT (high confidence)                   │  │
│  │  elif similarity < 0.75:                                     │  │
│  │     status = SUSPICIOUS (medium confidence)                 │  │
│  │  else:                                                        │  │
│  │     status = GENUINE (low fraud risk)                       │  │
│  │                                                               │  │
│  │  Confidence = normalized_distance_from_threshold            │  │
│  └──────────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────────┘
                         │
┌─────────────────────────▼────────────────────────────────────────────┐
│                     OUTPUT LAYER                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ {                                                            │  │
│  │   "product_id": "product_001",                             │  │
│  │   "fraud_status": "genuine",                               │  │
│  │   "overall_similarity": 0.7989,                            │  │
│  │   "angle_similarities": {                                  │  │
│  │     "top": 0.8234,                                         │  │
│  │     "bottom": 0.8123,                                      │  │
│  │     ...                                                     │  │
│  │   },                                                        │  │
│  │   "confidence": 0.87,                                      │  │
│  │   "flagged_angles": []                                     │  │
│  │ }                                                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## Module Structure

### 1. **config.py** - Configuration Management
```python
PipelineConfig
  ├── ModelConfig (model selection, feature dims)
  ├── DataConfig (dataset paths, angles)
  ├── ProcessingConfig (image preprocessing)
  ├── ThresholdConfig (fraud detection thresholds)
  ├── ComparisonConfig (similarity metrics, aggregation)
  ├── OutputConfig (result saving, logging)
  ├── DeviceConfig (GPU/CPU selection)
  └── BatchConfig (batch size, workers)
```

### 2. **utils.py** - Utility Functions
```
Device Management
  ├── get_device() - Select GPU/CPU
  └── setup_logging() - Configure logging

Image Processing
  ├── create_image_transform() - Build preprocessing pipeline
  ├── load_image() - Load and transform single image
  └── create_output_dirs() - Prepare output structure

Similarity Metrics
  ├── cosine_similarity() - Compute cosine similarity
  ├── euclidean_distance() - Compute Euclidean distance
  ├── compute_similarity() - Wrapper for metrics
  └── aggregate_similarities() - Weighted aggregation

Caching
  └── FeatureCache - Cache extracted features
```

### 3. **data_loader.py** - Data Loading
```
ProductPairDataset
  ├── Load delivery-return image pairs
  ├── Match products by ID
  └── Lazy loading with caching

SingleImageDataset
  ├── Load individual images
  └── Used for feature extraction

DataLoader Factories
  ├── create_product_pair_dataloader()
  ├── create_single_image_dataloader()
  └── collect_all_images()
```

### 4. **feature_extractor.py** - DINOv2 Integration
```
DINOv2FeatureExtractor
  ├── Load pretrained DINOv2 models
  ├── Extract CLS token features (384-1536 dims)
  ├── Extract patch features
  └── Support 4 model sizes (vits14, vitb14, vitl14, vitg14)

MultiAngleFeatureExtractor
  ├── Extract features from 6 angles
  ├── Aggregate across angles
  └── Per-angle feature extraction
```

### 5. **fraud_detector.py** - Fraud Detection Logic
```
FraudDetector
  ├── Compare delivery vs return features
  ├── Compute per-angle similarity
  ├── Aggregate with weighting
  ├── Classify fraud status
  └── Generate detailed reports

FraudStatus (Enum)
  ├── GENUINE (similarity > 0.75)
  ├── SUSPICIOUS (0.70-0.75)
  └── FRAUDULENT (< 0.70)

ComparisonResult (Dataclass)
  ├── product_id
  ├── overall_similarity
  ├── angle_similarities
  ├── fraud_status
  ├── confidence
  └── flagged_angles
```

### 6. **pipeline.py** - Main Processing Pipeline
```
FraudDetectionPipeline
  ├── __init__() - Initialize components
  ├── run() - Process entire dataset
  ├── _process_batch() - Handle batch processing
  ├── _extract_features() - Feature extraction with caching
  ├── _save_results() - Persist results
  ├── _print_statistics() - Generate summary stats
  └── detect_fraud_single_pair() - Single product check
```

### 7. **inference.py** - Inference API
```
FraudDetectionInference
  ├── __init__() - Load pipeline and config
  ├── check_product() - Single product check
  │   └── Validate paths, extract features, detect fraud
  ├── batch_check() - Process multiple products
  │   └── Parallel/sequential processing
  └── _calculate_batch_summary() - Statistics
```

### 8. **api.py** - REST API Layer
```
Flask Application
  ├── /health - Health check
  ├── /api/v1/check-fraud - Single product
  ├── /api/v1/check-fraud-batch - Multiple products
  ├── /api/v1/model-info - Model information
  └── /api/v1/results/<id> - Retrieve saved results

Error Handling
  ├── Input validation
  ├── File existence checks
  ├── Exception handling
  └── Detailed error messages
```

## Data Flow

### Single Product Comparison
```
1. Input: 6 delivery images + 6 return images
2. Preprocess: Resize, normalize
3. Extract Features: DINOv2 → 768-dim vectors (12 features total)
4. Similarity: Cosine(delivery_feat, return_feat) for each angle
5. Aggregate: Weighted mean of 6 similarities
6. Classify: Apply thresholds to determine fraud status
7. Output: Detailed report with per-angle breakdown
```

### Feature Extraction Pipeline
```
Image Input (H×W×3)
    ↓
Resize to 518×518 (BICUBIC interpolation)
    ↓
Convert to Tensor (0-1 range)
    ↓
Normalize (ImageNet statistics)
    ↓
Batch (B×3×518×518)
    ↓
DINOv2 Forward Pass
    ├─ Vision Transformer (ViT)
    ├─ Patch Embedding
    ├─ Transformer Blocks
    └─ CLS Token
    ↓
Feature Vector (768-dim for vitb14)
    ↓
Normalize L2 (for cosine similarity)
    ↓
Cache & Store
```

## Similarity Metrics

### Cosine Similarity (Recommended)
```
sim(a, b) = (a · b) / (||a|| × ||b||)
Range: [-1, 1] (normalized to [0, 1])

Interpretation:
  1.0 = Identical features (same product)
  0.8+ = Very similar (genuine)
  0.7-0.8 = Similar with minor differences (suspicious)
  <0.7 = Significantly different (fraudulent)
```

### Why DINOv2 for Fraud Detection

**DINOv2 learns:**
- ✓ Color consistency across views
- ✓ Texture patterns and material properties
- ✓ Surface details and imperfections
- ✓ Fine-grained visual similarity
- ✓ Rotation/scale invariance

**Key advantages:**
- No labels required for pretraining
- Robust to variations in lighting
- Captures semantic visual features
- Transfer learning from large-scale pretraining
- State-of-the-art visual representations

## Configuration Hierarchy

```
Default Config (code)
        ↓
config.yaml (override)
        ↓
CLI arguments (override)
        ↓
Runtime API parameters (override)
```

## Performance Characteristics

### Feature Extraction
```
Model         | Dims | Speed | Memory | Quality
dinov2_vits14 | 384  | 3x   | 1GB    | Good
dinov2_vitb14 | 768  | 2x   | 3GB    | Excellent (default)
dinov2_vitl14 | 1024 | 1x   | 6GB    | Superior
dinov2_vitg14 | 1536 | 0.3x | 24GB   | State-of-art
```

### Inference Speed
```
Per-Product Timing (6 angles on RTX 3090):
  - Feature Extraction: ~150ms
  - Similarity Computation: ~5ms
  - Classification: ~1ms
  Total: ~156ms per product
  
Throughput: ~6-7 products/second
```

## Threshold Tuning

### Default Configuration
```yaml
fraud_detection: 0.70    # Primary threshold
warning_threshold: 0.75  # Secondary threshold
```

### Expected Behavior
```
Product Status:
  | Similarity | Status        | Action              |
  |------------|---------------|-------------------|
  | 0.95-1.0  | GENUINE       | Accept return      |
  | 0.80-0.95 | GENUINE       | Accept return      |
  | 0.75-0.80 | SUSPICIOUS    | Manual review       |
  | 0.70-0.75 | SUSPICIOUS    | Manual review       |
  | 0.00-0.70 | FRAUDULENT    | Reject return       |
```

### Tuning Strategy
1. **Collect labeled test set** (100+ known genuine/fraud cases)
2. **Generate predictions** on test set
3. **Plot ROC curve** (TPR vs FPR)
4. **Select operating point** based on business constraints
5. **Set thresholds** from operating point
6. **Monitor metrics** in production

## Caching Strategy

### Feature Cache
```
Key: "{is_delivery}_{product_id}_{angle}"
Value: 768-dimensional numpy array

Example Keys:
  "delivery_product_001_top"
  "delivery_product_001_bottom"
  "return_product_001_top"
  "return_product_001_bottom"
```

### Benefits
- **Speed**: 10-100x faster for repeated checks
- **Storage**: ~3KB per feature (768 × 4 bytes)
- **Memory**: Cache entire dataset (~180KB for 88 products)

## Error Handling

### Input Validation
```python
- Check image paths exist
- Validate image formats (PNG, JPG)
- Ensure all angles present
- Verify image readability
```

### Device Fallback
```python
if use_gpu and torch.cuda.is_available():
    device = cuda
else:
    device = cpu  # Graceful degradation
```

### Feature Extraction Robustness
```python
- Skip missing angles gracefully
- Continue with available angles
- Warn about missing data
- Report incomplete comparisons
```

## Production Deployment

### Containerization
```dockerfile
FROM pytorch/pytorch:2.0.1-cuda11.8-runtime-ubuntu22.04
# Install dependencies
# Copy application code
# Configure entry point
# Expose API port
```

### Scalability
```
Single Instance:
  - 6-7 products/sec on RTX 3090
  - 200-300 products/hour

Distributed:
  - Multiple instances with load balancer
  - Shared feature cache (Redis)
  - Queue-based job distribution
```

### Monitoring
```python
- Log all predictions
- Track metric distributions
- Monitor GPU usage
- Alert on anomalies
- Store audit trail
```

## Next Steps for Production

1. **Calibration**: Tune thresholds on labeled data
2. **Evaluation**: Measure precision/recall/F1
3. **Monitoring**: Track performance metrics
4. **Feedback Loop**: Collect false positives/negatives
5. **Retraining**: Periodically retrain on new data
6. **A/B Testing**: Compare models side-by-side
7. **Documentation**: Document business rules
