#!/usr/bin/env python
"""
Quick test script for custom images.
Follow the instructions below to test with your own images.
"""

from inference import FraudDetectionInference
from pathlib import Path

print("\n" + "="*70)
print("FRAUD DETECTION - CUSTOM IMAGE TEST")
print("="*70 + "\n")

print("INSTRUCTIONS:")
print("=" * 70)
print("""
1. Create a folder structure like this:

   my_product/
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

2. Update the image paths below (lines 35-50)

3. Run: python quick_test_custom.py

4. See results!
""")
print("=" * 70 + "\n")

# ========================================================================
# CONFIGURE YOUR IMAGE PATHS HERE
# ========================================================================

# Change these paths to your image locations
# Example: 'my_product/delivery/top.jpg' or 'C:/Users/YourName/images/top.jpg'

PRODUCT_ID = "my_test_product"  # Give your product a name

DELIVERY_IMAGES = {
    'top': 'my_product/delivery/top.jpg',
    'bottom': 'my_product/delivery/bottom.jpg',
    'front': 'my_product/delivery/front.jpg',
    'back': 'my_product/delivery/back.jpg',
    'left': 'my_product/delivery/left.jpg',
    'right': 'my_product/delivery/right.jpg',
}

RETURN_IMAGES = {
    'top': 'my_product/return/top.jpg',
    'bottom': 'my_product/return/bottom.jpg',
    'front': 'my_product/return/front.jpg',
    'back': 'my_product/return/back.jpg',
    'left': 'my_product/return/left.jpg',
    'right': 'my_product/return/right.jpg',
}

# ========================================================================
# VALIDATION
# ========================================================================

print("Validating image files...")
print("-" * 70)

missing_files = []

for angle, path in DELIVERY_IMAGES.items():
    if Path(path).exists():
        print(f"  ✓ Delivery {angle}: {path}")
    else:
        print(f"  ✗ Delivery {angle}: NOT FOUND - {path}")
        missing_files.append(path)

for angle, path in RETURN_IMAGES.items():
    if Path(path).exists():
        print(f"  ✓ Return {angle}: {path}")
    else:
        print(f"  ✗ Return {angle}: NOT FOUND - {path}")
        missing_files.append(path)

if missing_files:
    print("\n" + "!"*70)
    print("ERROR: Some files are missing!")
    print("!"*70)
    print("\nMissing files:")
    for f in missing_files:
        print(f"  - {f}")
    print("\nPlease:")
    print("  1. Create the folder structure shown in INSTRUCTIONS")
    print("  2. Add your image files")
    print("  3. Update paths in this script (lines 35-50)")
    print("  4. Run again")
    exit(1)

print("\n" + "="*70)
print("All files found! Running fraud detection...")
print("="*70 + "\n")

# ========================================================================
# RUN FRAUD DETECTION
# ========================================================================

try:
    # Initialize inference
    inference = FraudDetectionInference("config.yaml")
    
    # Run detection
    result = inference.check_product(
        product_id=PRODUCT_ID,
        delivery_images=DELIVERY_IMAGES,
        return_images=RETURN_IMAGES,
        save_result=True
    )
    
    # ====================================================================
    # DISPLAY RESULTS
    # ====================================================================
    
    print("\n" + "="*70)
    print("FRAUD DETECTION RESULTS")
    print("="*70 + "\n")
    
    # Status
    status = result['fraud_status'].upper()
    if status == 'GENUINE':
        status_symbol = "✓"
        interpretation = "Product is authentic - Return accepted"
    elif status == 'SUSPICIOUS':
        status_symbol = "⚠"
        interpretation = "Minor differences detected - Manual review recommended"
    else:  # FRAUDULENT
        status_symbol = "✗"
        interpretation = "Significant differences detected - Return rejected"
    
    print(f"Product ID: {result['product_id']}")
    print(f"Status: {status_symbol} {status}")
    print(f"Interpretation: {interpretation}\n")
    
    # Similarity
    overall = result['overall_similarity']
    print(f"Overall Similarity: {overall:.4f} ({overall*100:.1f}%)")
    print(f"Confidence: {result['confidence']:.2%}\n")
    
    # Per-angle breakdown
    print("Per-Angle Analysis:")
    print("-" * 70)
    print(f"{'Angle':<10} {'Similarity':<15} {'Status':<15} {'Chart'}")
    print("-" * 70)
    
    for angle in ['top', 'bottom', 'front', 'back', 'left', 'right']:
        if angle in result['angle_similarities']:
            sim = result['angle_similarities'][angle]
            pct = int(sim * 50)
            bar = "█" * pct + "░" * (50 - pct)
            
            if sim > 0.55:
                status_text = "MATCH"
            elif sim > 0.50:
                status_text = "BORDERLINE"
            else:
                status_text = "DIFFERENT"
            
            print(f"{angle:<10} {sim:>7.4f}      {status_text:<15} {bar}")
        else:
            print(f"{angle:<10} {'N/A':<7}      {'MISSING':<15}")
    
    # Flagged angles
    if result['flagged_angles']:
        print("\n" + "-" * 70)
        print(f"Flagged Angles (differences detected): {', '.join(result['flagged_angles'])}")
        print("-" * 70)
    
    # Detailed interpretation
    print("\n" + "="*70)
    print("DETAILED INTERPRETATION")
    print("="*70 + "\n")
    
    if status == 'GENUINE':
        print("✓ VERDICT: GENUINE PRODUCT")
        print("\nWhat this means:")
        print("  • The returned product matches the delivered product")
        print("  • All angles show high similarity")
        print("  • No significant damage or wear detected")
        print("  • Return should be accepted")
        
    elif status == 'SUSPICIOUS':
        print("⚠ VERDICT: REQUIRES MANUAL REVIEW")
        print("\nWhat this means:")
        print("  • Some angles show differences")
        print("  • Could be product wear, damage, or fraud")
        print("  • Recommend manual inspection")
        print("  • Check flagged angles especially closely")
        
        if result['flagged_angles']:
            print(f"\n  Angles with low similarity: {', '.join(result['flagged_angles'])}")
        
    else:  # FRAUDULENT
        print("✗ VERDICT: LIKELY FRAUDULENT")
        print("\nWhat this means:")
        print("  • The returned product differs significantly from delivered")
        print("  • Multiple angles show low similarity")
        print("  • Could be product swap or substantial damage")
        print("  • Return should be rejected")
        
        if result['flagged_angles']:
            print(f"\n  Angles with low similarity: {', '.join(result['flagged_angles'])}")
    
    print("\n" + "="*70)
    print("TECHNICAL DETAILS")
    print("="*70 + "\n")
    
    print(f"Model: DINOv2 ViT-B14 (768-dimensional features)")
    print(f"Similarity Metric: Cosine Similarity (0-1 scale)")
    print(f"Thresholds: Genuine > 0.55, Suspicious 0.50-0.55, Fraudulent < 0.50")
    print(f"Processing Time: ~4 seconds")
    print(f"Result saved to: results/results/{PRODUCT_ID}_result.json")
    
    print("\n" + "="*70)
    print("TEST COMPLETE!")
    print("="*70 + "\n")

except FileNotFoundError as e:
    print(f"\nERROR: File not found - {e}")
    print("Please make sure all image paths are correct")
    exit(1)
except Exception as e:
    print(f"\nERROR: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
