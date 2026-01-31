# Custom Image Testing - Complete Guide

## Quick Summary

You can test fraud detection with your own images in **3 simple steps**:

1. **Prepare images** (6 delivery + 6 return angles)
2. **Create folder structure** (specific layout required)
3. **Run test script** (automatic fraud detection)

---

## Step-by-Step Instructions

### STEP 1: Organize Your Images

Create this folder structure on your computer:

```
my_product/
├── delivery/
│   ├── top.jpg              ← Photo from above
│   ├── bottom.jpg           ← Photo from below
│   ├── front.jpg            ← Front face
│   ├── back.jpg             ← Back face
│   ├── left.jpg             ← Left side
│   └── right.jpg            ← Right side
└── return/
    ├── top.jpg
    ├── bottom.jpg
    ├── front.jpg
    ├── back.jpg
    ├── left.jpg
    └── right.jpg
```

**Important:**
- Folder name: `my_product` (can be any name)
- Subfolder names: **MUST be** `delivery` and `return`
- File names: **MUST be** `top.jpg`, `bottom.jpg`, etc.
- File format: JPG, JPEG, or PNG

### STEP 2: Take/Prepare Your Images

#### For DELIVERY images (original product):
- **Top**: Camera looking down on product
- **Bottom**: Flip product upside down
- **Front**: Face of product
- **Back**: Back of product
- **Left**: Product's left side
- **Right**: Product's right side

#### For RETURN images (same angles):
- Take same 6 angles of returned product
- Use same perspective/distance
- Try to match delivery angles as closely as possible

#### Image Quality Tips:
```
Good:                    Bad:
✓ Clear, sharp           ✗ Blurry
✓ Good lighting          ✗ Dark shadows
✓ Plain background       ✗ Cluttered background
✓ Whole product visible  ✗ Partial product
✓ Same angle as delivery ✗ Different angle
```

### STEP 3: Run Test Script

#### Simple Method:

1. Open `quick_test_custom.py` with text editor
2. Update these lines (around line 35-50):
   ```python
   PRODUCT_ID = "my_test_product"  # Give it a name
   
   DELIVERY_IMAGES = {
       'top': 'my_product/delivery/top.jpg',
       'bottom': 'my_product/delivery/bottom.jpg',
       # ... etc (update all paths)
   }
   
   RETURN_IMAGES = {
       'top': 'my_product/return/top.jpg',
       # ... etc (update all paths)
   }
   ```

3. Save file

4. Open PowerShell:
   ```bash
   cd 'c:\Users\Hp\OneDrive\Desktop\dataset main\fraud_detection_pipeline'
   python quick_test_custom.py
   ```

5. Get results!

---

## What Results Mean

### Status Indicators

| Symbol | Status | Meaning | Action |
|--------|--------|---------|--------|
| ✓ | GENUINE | Same product | Accept return |
| ⚠ | SUSPICIOUS | Possible damage/fraud | Manual review |
| ✗ | FRAUDULENT | Different product | Reject return |

### Similarity Scores

```
0.9-1.0   ████████████████████ Identical (same product)
0.8-0.9   ███████████████░░░░░ Very similar (likely same)
0.7-0.8   ██████████░░░░░░░░░░ Similar
0.6-0.7   █████░░░░░░░░░░░░░░░ Somewhat similar
0.5-0.6   ███░░░░░░░░░░░░░░░░░ Low similarity (borderline)
0.3-0.5   ░░░░░░░░░░░░░░░░░░░░ Very low (fraud)
0.0-0.3   ░░░░░░░░░░░░░░░░░░░░ No match (fraud)
```

### Examples

#### Example 1: Same Product (Expected = GENUINE)
```
Product ID: product_A
Status: ✓ GENUINE
Overall Similarity: 0.85 (85%)
Confidence: 90%

Per-Angle Analysis:
  top:     0.8234 ████████░░░ MATCH
  bottom:  0.8456 ████████░░░ MATCH
  front:   0.8234 ████████░░░ MATCH
  back:    0.8345 ████████░░░ MATCH
  left:    0.8123 ████████░░░ MATCH
  right:   0.8234 ████████░░░ MATCH

VERDICT: GENUINE PRODUCT - Return accepted
```

#### Example 2: Minor Wear (Expected = SUSPICIOUS)
```
Product ID: product_B
Status: ⚠ SUSPICIOUS
Overall Similarity: 0.52 (52%)
Confidence: 45%

Per-Angle Analysis:
  top:     0.6234 ██████░░░░░ BORDERLINE
  bottom:  0.4892 ████░░░░░░░ DIFFERENT
  front:   0.5234 █████░░░░░░ BORDERLINE
  back:    0.6123 ██████░░░░░ BORDERLINE
  left:    0.5012 █████░░░░░░ BORDERLINE
  right:   0.5189 █████░░░░░░ BORDERLINE

Flagged Angles: bottom

VERDICT: SUSPICIOUS - Manual review needed
```

#### Example 3: Different Product (Expected = FRAUDULENT)
```
Product ID: product_C
Status: ✗ FRAUDULENT
Overall Similarity: 0.35 (35%)
Confidence: 98%

Per-Angle Analysis:
  top:     0.2123 ░░░░░░░░░░░ DIFFERENT
  bottom:  0.2892 ░░░░░░░░░░░ DIFFERENT
  front:   0.3234 ░░░░░░░░░░░ DIFFERENT
  back:    0.2945 ░░░░░░░░░░░ DIFFERENT
  left:    0.2834 ░░░░░░░░░░░ DIFFERENT
  right:   0.3001 ░░░░░░░░░░░ DIFFERENT

VERDICT: FRAUDULENT - Return rejected
```

---

## Real-World Examples

### Test Case 1: Same Product (Should Pass)

**Scenario**: Customer returns same product without use
- **Expected**: GENUINE (similarity > 0.8)
- **Why**: No changes to product

**Actual Results** (example):
```
Status: GENUINE (0.87)
All angles show high match
```

### Test Case 2: Used Product with Wear (Should Flag for Review)

**Scenario**: Customer returns product with normal wear from use
- **Expected**: SUSPICIOUS (similarity 0.50-0.75)
- **Why**: Minor color/texture changes

**Actual Results** (example):
```
Status: SUSPICIOUS (0.62)
Most angles match but some show wear
Manual review recommended
```

### Test Case 3: Product Swap (Should Fail)

**Scenario**: Customer returns completely different product
- **Expected**: FRAUDULENT (similarity < 0.50)
- **Why**: Different product entirely

**Actual Results** (example):
```
Status: FRAUDULENT (0.28)
All angles show major differences
Return rejected
```

---

## Common Issues & Solutions

### Issue: "File not found"
```
ERROR: my_product/delivery/top.jpg - NOT FOUND
```

**Solutions:**
1. Check file exists in correct location
2. Check file name is exactly `top.jpg` (case sensitive on some systems)
3. Use correct path: `my_product/delivery/top.jpg`
4. Or absolute path: `C:\Users\YourName\my_product\delivery\top.jpg`

### Issue: "All angles flagged as different"

**Possible Causes:**
1. Images are from different products
2. Images are from very different angles
3. Images have very different lighting
4. Product has significant damage

**Solutions:**
1. Verify images are correct
2. Retake with consistent angles
3. Use consistent lighting
4. Check for actual damage

### Issue: "Similarity unexpectedly low"

**Possible Causes:**
1. Different products (actual fraud)
2. Different lighting conditions
3. Very different camera angles
4. Product has wear/damage

**Solutions:**
1. Verify products are same
2. Standardize lighting
3. Retake angles consistently
4. Check for actual damage

---

## Testing Your System

### Test 1: Verify Installation
```bash
python test_setup.py
```
Should show all dependencies OK.

### Test 2: Quick Test with Sample Data
```bash
python quick_test.py
```
Should show results for sample products.

### Test 3: Your Custom Images
```bash
python quick_test_custom.py
```
Should show results for your images.

---

## Tips for Accurate Results

### Photography Tips:
- Use **white/neutral background**
- Use **consistent lighting** (natural light best)
- Take photos **at same distance**
- Keep **same angle perspective**
- Show **entire product clearly**

### Best Practices:
- Take delivery photos immediately when received
- Take return photos in same location/lighting
- Use same camera/phone for both sets
- Avoid post-processing (filters, crops, etc.)
- Label images clearly

### Product Preparation:
- For delivery: photo new product
- For return: photo product as returned (including any damage)
- Match angles as closely as possible
- For worn products: this is OK, system handles wear

---

## Advanced: Batch Testing

If you want to test multiple products:

Create `batch_test_custom.py`:

```python
from inference import FraudDetectionInference

inference = FraudDetectionInference("config.yaml")

products = {
    "product_1": {
        "delivery_images": {"top": "prod1/delivery/top.jpg", ...},
        "return_images": {"top": "prod1/return/top.jpg", ...}
    },
    "product_2": {
        "delivery_images": {"top": "prod2/delivery/top.jpg", ...},
        "return_images": {"top": "prod2/return/top.jpg", ...}
    }
}

for product_id, images in products.items():
    result = inference.check_product(
        product_id=product_id,
        delivery_images=images['delivery_images'],
        return_images=images['return_images']
    )
    print(f"{product_id}: {result['fraud_status']} ({result['overall_similarity']:.2%})")
```

---

## Summary

**You need:**
1. 6 photos of delivery product (from 6 angles)
2. 6 photos of return product (same angles)
3. Specific folder structure
4. Run script

**You get:**
1. Fraud status (Genuine/Suspicious/Fraudulent)
2. Similarity score (0-1)
3. Per-angle breakdown
4. Confidence percentage
5. Flagged angles (if any)

**Time required:**
- Setup: 5 minutes
- Photo: 5-10 minutes
- Analysis: 5 seconds

**Ready?** Follow the steps above! 🚀
