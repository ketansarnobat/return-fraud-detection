# How to Test Fraud Detection with Your Own Images

## Overview
You will:
1. Prepare your own delivery images (6 angles)
2. Prepare your own return images (6 angles)
3. Run fraud detection
4. Get results showing if it's genuine or fraudulent

---

## OPTION 1: Quick Test Script (Easiest)

### Step 1: Create Test Images Directory
```bash
mkdir my_test_product
```

### Step 2: Prepare Your Images
Place your images in this structure:
```
my_test_product/
├── delivery/
│   ├── top.jpg
│   ├── bottom.jpg
│   ├── front.jpg
│   ├── back.jpg
│   ├── left.jpg
│   └── right.jpg
└── return/
    ├── top.jpg
    ├── bottom.jpg
    ├── front.jpg
    ├── back.jpg
    ├── left.jpg
    └── right.jpg
```

**Image Guidelines:**
- Format: JPG, PNG, or JPEG
- Size: Any size (will be resized automatically)
- Quality: Clear, well-lit images work best
- Angles: Each angle should show different side of product

### Step 3: Create Test Script
Create file `test_my_images.py`:

```python
from inference import FraudDetectionInference
from pathlib import Path

# Initialize inference engine
inference = FraudDetectionInference("config.yaml")

# Define paths to YOUR images
delivery_images = {
    'top': 'my_test_product/delivery/top.jpg',
    'bottom': 'my_test_product/delivery/bottom.jpg',
    'front': 'my_test_product/delivery/front.jpg',
    'back': 'my_test_product/delivery/back.jpg',
    'left': 'my_test_product/delivery/left.jpg',
    'right': 'my_test_product/delivery/right.jpg',
}

return_images = {
    'top': 'my_test_product/return/top.jpg',
    'bottom': 'my_test_product/return/bottom.jpg',
    'front': 'my_test_product/return/front.jpg',
    'back': 'my_test_product/return/back.jpg',
    'left': 'my_test_product/return/left.jpg',
    'right': 'my_test_product/return/right.jpg',
}

# Check if all files exist
for angle, path in delivery_images.items():
    if not Path(path).exists():
        print(f"ERROR: Missing delivery image: {path}")
        exit(1)

for angle, path in return_images.items():
    if not Path(path).exists():
        print(f"ERROR: Missing return image: {path}")
        exit(1)

# Run fraud detection
print("\nRunning fraud detection...")
print("=" * 70)

result = inference.check_product(
    product_id="my_custom_product",
    delivery_images=delivery_images,
    return_images=return_images,
    save_result=True
)

# Display results
print(f"\nProduct ID: {result['product_id']}")
print(f"Fraud Status: {result['fraud_status'].upper()}")
print(f"Overall Similarity: {result['overall_similarity']:.4f}")
print(f"Confidence: {result['confidence']:.2%}")

print("\nPer-Angle Similarities:")
for angle, similarity in sorted(result['angle_similarities'].items()):
    status = "OK" if similarity > 0.55 else "LOW"
    print(f"  {angle:8s}: {similarity:.4f} [{status}]")

if result['flagged_angles']:
    print(f"\nFlagged Angles (differences detected): {', '.join(result['flagged_angles'])}")

print("\n" + "=" * 70)

# Interpretation
if result['fraud_status'] == 'genuine':
    print("✓ RESULT: Product is GENUINE - Return accepted")
elif result['fraud_status'] == 'suspicious':
    print("⚠ RESULT: Product is SUSPICIOUS - Manual review needed")
else:
    print("✗ RESULT: Product is FRAUDULENT - Return rejected")

print("\nResult saved to: results/results/my_custom_product_result.json")
```

### Step 4: Run Test
```bash
python test_my_images.py
```

### Expected Output
```
Running fraud detection...
======================================================================

Product ID: my_custom_product
Fraud Status: GENUINE
Overall Similarity: 0.8234
Confidence: 87.34%

Per-Angle Similarities:
  back    : 0.8345 [OK]
  bottom  : 0.8456 [OK]
  front   : 0.8234 [OK]
  left    : 0.8123 [OK]
  right   : 0.8234 [OK]
  top     : 0.8123 [OK]

======================================================================
✓ RESULT: Product is GENUINE - Return accepted

Result saved to: results/results/my_custom_product_result.json
```

---

## OPTION 2: Interactive Python Script

Create file `interactive_test.py`:

```python
from inference import FraudDetectionInference
from pathlib import Path

# Initialize
inference = FraudDetectionInference("config.yaml")

# Get inputs from user
print("\n" + "="*70)
print("FRAUD DETECTION - INTERACTIVE TEST")
print("="*70)

product_id = input("\nEnter Product ID: ").strip()

print("\nEnter paths for DELIVERY images:")
delivery_images = {}
for angle in ['top', 'bottom', 'front', 'back', 'left', 'right']:
    path = input(f"  {angle.upper()} image path: ").strip()
    delivery_images[angle] = path

print("\nEnter paths for RETURN images:")
return_images = {}
for angle in ['top', 'bottom', 'front', 'back', 'left', 'right']:
    path = input(f"  {angle.upper()} image path: ").strip()
    return_images[angle] = path

# Validate files
print("\nValidating files...")
for angle, path in delivery_images.items():
    if not Path(path).exists():
        print(f"ERROR: Delivery {angle} not found: {path}")
        exit(1)

for angle, path in return_images.items():
    if not Path(path).exists():
        print(f"ERROR: Return {angle} not found: {path}")
        exit(1)

print("All files found!")

# Run detection
print("\nAnalyzing product...")
result = inference.check_product(
    product_id=product_id,
    delivery_images=delivery_images,
    return_images=return_images,
    save_result=True
)

# Show results
print("\n" + "="*70)
print("RESULTS")
print("="*70)
print(f"Product: {result['product_id']}")
print(f"Status: {result['fraud_status'].upper()}")
print(f"Similarity: {result['overall_similarity']:.2%}")
print(f"Confidence: {result['confidence']:.2%}")

print("\nAngle Details:")
for angle, sim in sorted(result['angle_similarities'].items()):
    bar = "████" if sim > 0.55 else "░░░░"
    print(f"  {angle:8s}: {bar} {sim:.4f}")

print("="*70)
```

Run with:
```bash
python interactive_test.py
```

---

## OPTION 3: REST API (HTTP Request)

### If API is running on port 5000:

**Create file `test_api_custom.py`:**

```python
import requests
import json

BASE_URL = "http://localhost:5000"

# Define your image paths
payload = {
    "product_id": "my_test_product_001",
    "delivery_images": {
        "top": "my_test_product/delivery/top.jpg",
        "bottom": "my_test_product/delivery/bottom.jpg",
        "front": "my_test_product/delivery/front.jpg",
        "back": "my_test_product/delivery/back.jpg",
        "left": "my_test_product/delivery/left.jpg",
        "right": "my_test_product/delivery/right.jpg",
    },
    "return_images": {
        "top": "my_test_product/return/top.jpg",
        "bottom": "my_test_product/return/bottom.jpg",
        "front": "my_test_product/return/front.jpg",
        "back": "my_test_product/return/back.jpg",
        "left": "my_test_product/return/left.jpg",
        "right": "my_test_product/return/right.jpg",
    }
}

# Send request
print("Sending request to API...")
response = requests.post(
    f"{BASE_URL}/api/v1/check-fraud",
    json=payload,
    timeout=60
)

# Display results
if response.status_code == 200:
    result = response.json()
    
    print("\n" + "="*70)
    print("API RESPONSE")
    print("="*70)
    print(f"Product: {result['product_id']}")
    print(f"Status: {result['fraud_status'].upper()}")
    print(f"Similarity: {result['overall_similarity']:.4f}")
    print(f"Confidence: {result['confidence']:.2%}")
    
    print("\nAngles:")
    for angle, sim in sorted(result['angle_similarities'].items()):
        print(f"  {angle}: {sim:.4f}")
    
    print("="*70)
else:
    print(f"ERROR: {response.status_code}")
    print(response.text)
```

Run:
```bash
python test_api_custom.py
```

---

## OPTION 4: Batch Test Multiple Products

Create file `batch_test.py`:

```python
from inference import FraudDetectionInference
from pathlib import Path

inference = FraudDetectionInference("config.yaml")

# Define multiple products to test
test_products = {
    "product_A": {
        "delivery_images": {
            "top": "products/A/delivery/top.jpg",
            "bottom": "products/A/delivery/bottom.jpg",
            "front": "products/A/delivery/front.jpg",
            "back": "products/A/delivery/back.jpg",
            "left": "products/A/delivery/left.jpg",
            "right": "products/A/delivery/right.jpg",
        },
        "return_images": {
            "top": "products/A/return/top.jpg",
            "bottom": "products/A/return/bottom.jpg",
            "front": "products/A/return/front.jpg",
            "back": "products/A/return/back.jpg",
            "left": "products/A/return/left.jpg",
            "right": "products/A/return/right.jpg",
        }
    },
    "product_B": {
        # ... similar structure for product B
    }
}

# Process each product
results = {}
for product_id, images in test_products.items():
    print(f"\nProcessing {product_id}...")
    
    result = inference.check_product(
        product_id=product_id,
        delivery_images=images['delivery_images'],
        return_images=images['return_images'],
        save_result=True
    )
    
    results[product_id] = {
        'status': result['fraud_status'],
        'similarity': result['overall_similarity'],
        'confidence': result['confidence']
    }
    
    print(f"  Status: {result['fraud_status']}")
    print(f"  Similarity: {result['overall_similarity']:.4f}")

# Summary
print("\n" + "="*70)
print("BATCH TEST SUMMARY")
print("="*70)

for product_id, data in results.items():
    status_symbol = "✓" if data['status'] == 'genuine' else "⚠" if data['status'] == 'suspicious' else "✗"
    print(f"{status_symbol} {product_id:20s} {data['status']:12s} ({data['similarity']:.4f})")
```

---

## Image Preparation Tips

### Recommended Angles:
1. **Top**: Camera looking down at product from above
2. **Bottom**: Flip product upside down
3. **Front**: Face of product
4. **Back**: Back of product
5. **Left**: Left side of product
6. **Right**: Right side of product

### Image Quality:
- **Good lighting**: Avoid shadows
- **Clear view**: Focus on product, not surroundings
- **Clean background**: Plain white/neutral background helps
- **Same angles**: Both delivery and return should be taken from same perspective

### File Format:
- Supported: JPG, JPEG, PNG
- Size: Any (automatically resized)
- Quality: Higher is better

---

## Understanding Your Results

### Similarity Score Meanings:

```
Similarity     Status        Meaning              Action
───────────────────────────────────────────────────────
0.90 - 1.0     GENUINE       Nearly identical      ✓ Accept
0.80 - 0.90    GENUINE       Very similar          ✓ Accept
0.65 - 0.80    GENUINE       Similar               ✓ Accept
0.55 - 0.65    GENUINE       Slightly similar      ✓ Accept
0.50 - 0.55    SUSPICIOUS    Borderline            ⚠ Review
0.40 - 0.50    FRAUDULENT    Different             ✗ Reject
0.20 - 0.40    FRAUDULENT    Very different        ✗ Reject
0.00 - 0.20    FRAUDULENT    Completely different  ✗ Reject
```

### Per-Angle Interpretation:

If **front angle** has low similarity but **back angle** is high:
- Product was rotated/photographed differently
- Or front suffered more wear/damage
- Check flagged angles for patterns

---

## Example: Test with Same Product (Should Be Genuine)

### Directory Structure:
```
my_test_product/
├── delivery/
│   ├── top.jpg
│   ├── bottom.jpg
│   ├── front.jpg
│   ├── back.jpg
│   ├── left.jpg
│   └── right.jpg
└── return/
    ├── top.jpg
    ├── bottom.jpg
    ├── front.jpg
    ├── back.jpg
    ├── left.jpg
    └── right.jpg
```

### Script:
```python
from inference import FraudDetectionInference

inference = FraudDetectionInference("config.yaml")

result = inference.check_product(
    product_id="test_same_product",
    delivery_images={
        'top': 'my_test_product/delivery/top.jpg',
        'bottom': 'my_test_product/delivery/bottom.jpg',
        'front': 'my_test_product/delivery/front.jpg',
        'back': 'my_test_product/delivery/back.jpg',
        'left': 'my_test_product/delivery/left.jpg',
        'right': 'my_test_product/delivery/right.jpg',
    },
    return_images={
        'top': 'my_test_product/return/top.jpg',
        'bottom': 'my_test_product/return/bottom.jpg',
        'front': 'my_test_product/return/front.jpg',
        'back': 'my_test_product/return/back.jpg',
        'left': 'my_test_product/return/left.jpg',
        'right': 'my_test_product/return/right.jpg',
    }
)

print(f"Status: {result['fraud_status']}")
print(f"Similarity: {result['overall_similarity']:.4f}")
```

### Expected Result:
```
Status: GENUINE
Similarity: 0.85+
```

(High similarity because same product)

---

## Example: Test with Different Products (Should Be Fraudulent)

Use different products for delivery vs return:

```python
result = inference.check_product(
    product_id="test_different_products",
    delivery_images={
        'top': 'product_A/delivery/top.jpg',
        'bottom': 'product_A/delivery/bottom.jpg',
        # ... more A images
    },
    return_images={
        'top': 'product_B/delivery/top.jpg',  # Different product!
        'bottom': 'product_B/delivery/bottom.jpg',
        # ... more B images
    }
)
```

### Expected Result:
```
Status: FRAUDULENT
Similarity: 0.20-0.40
```

(Low similarity because different products)

---

## Troubleshooting

### Issue: "Image file not found"
**Solution:**
- Check file path is correct
- Use absolute paths: `c:/Users/...` or `C:\Users\...`
- Check image file exists

### Issue: "Permission denied"
**Solution:**
- Make sure file is not open in another program
- Image file should be readable

### Issue: "All flagged angles"
**Solution:**
- Check images are from same product
- Verify lighting conditions similar
- Check image quality

### Issue: "Unexpected low/high similarity"
**Solution:**
- Same product = high similarity (0.7+)
- Different products = low similarity (0.2-0.5)
- Wear/damage = medium similarity (0.4-0.7)

---

## Summary

**3 Easy Ways to Test:**

1. **Quick Script** (Recommended)
   - Create `test_my_images.py`
   - Update image paths
   - Run: `python test_my_images.py`

2. **Interactive Script**
   - Create `interactive_test.py`
   - Enter paths when prompted
   - Run: `python interactive_test.py`

3. **REST API**
   - Use `requests` library
   - POST to http://localhost:5000/api/v1/check-fraud
   - Get JSON response

**All methods show:**
- ✓ Fraud status (genuine/suspicious/fraudulent)
- ✓ Overall similarity score
- ✓ Per-angle breakdown
- ✓ Confidence percentage

**Ready to test!** 🚀
