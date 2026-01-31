#!/usr/bin/env python
"""Quick test of fraud detection on a single product."""

import sys
import json
from pathlib import Path

print("\n" + "="*70)
print("QUICK FRAUD DETECTION TEST")
print("="*70 + "\n")

try:
    print("Loading inference engine...")
    from inference import FraudDetectionInference
    
    inference = FraudDetectionInference("config.yaml")
    print("Inference engine loaded successfully\n")
    
    # Define paths
    base_path = Path("c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset")
    
    # Test Case 1: Same product (should be genuine)
    print("TEST 1: Comparing product_001 delivery vs return (GENUINE case)")
    print("-" * 70)
    
    delivery_images = {
        'top': str(base_path / "delivery/product_001/top.png"),
        'bottom': str(base_path / "delivery/product_001/bottom.png"),
        'front': str(base_path / "delivery/product_001/front.png"),
        'back': str(base_path / "delivery/product_001/back.png"),
        'left': str(base_path / "delivery/product_001/left.png"),
        'right': str(base_path / "delivery/product_001/top.png"),
    }
    
    return_images = {
        'top': str(base_path / "return/product_001/top.png"),
        'bottom': str(base_path / "return/product_001/bottom.png"),
        'front': str(base_path / "return/product_001/front.png"),
        'back': str(base_path / "return/product_001/back.png"),
        'left': str(base_path / "return/product_001/left.png"),
        'right': str(base_path / "return/product_001/top.png"),
    }
    
    # Verify images exist
    all_exist = True
    for angle, path in delivery_images.items():
        if not Path(path).exists():
            print(f"WARNING: Missing delivery image: {path}")
            all_exist = False
    
    if not all_exist:
        print("\nERROR: Some images are missing. Skipping test.\n")
        sys.exit(1)
    
    result = inference.check_product(
        product_id="product_001_test",
        delivery_images=delivery_images,
        return_images=return_images,
        save_result=False
    )
    
    print(f"Result: {result['fraud_status'].upper()}")
    print(f"Overall Similarity: {result['overall_similarity']:.4f}")
    print(f"Confidence: {result['confidence']:.2%}\n")
    print("Per-angle similarities:")
    for angle, sim in sorted(result['angle_similarities'].items()):
        print(f"  {angle:8s}: {sim:.4f}")
    
    if result['flagged_angles']:
        print(f"\nFlagged angles (low similarity): {', '.join(result['flagged_angles'])}")
    print()
    
    # Test Case 2: Different products (should be fraudulent)
    print("\n" + "="*70)
    print("TEST 2: Comparing product_001 delivery vs product_002 return (FRAUD case)")
    print("-" * 70)
    
    delivery_images2 = {
        'top': str(base_path / "delivery/product_001/top.png"),
        'bottom': str(base_path / "delivery/product_001/bottom.png"),
        'front': str(base_path / "delivery/product_001/front.png"),
        'back': str(base_path / "delivery/product_001/back.png"),
        'left': str(base_path / "delivery/product_001/left.png"),
        'right': str(base_path / "delivery/product_001/top.png"),
    }
    
    return_images2 = {
        'top': str(base_path / "return/product_002/top.png"),
        'bottom': str(base_path / "return/product_002/bottom.png"),
        'front': str(base_path / "return/product_002/front.png"),
        'back': str(base_path / "return/product_002/back.png"),
        'left': str(base_path / "return/product_002/left.png"),
        'right': str(base_path / "return/product_002/top.png"),
    }
    
    result2 = inference.check_product(
        product_id="product_001_vs_002_test",
        delivery_images=delivery_images2,
        return_images=return_images2,
        save_result=False
    )
    
    print(f"Result: {result2['fraud_status'].upper()}")
    print(f"Overall Similarity: {result2['overall_similarity']:.4f}")
    print(f"Confidence: {result2['confidence']:.2%}\n")
    print("Per-angle similarities:")
    for angle, sim in sorted(result2['angle_similarities'].items()):
        print(f"  {angle:8s}: {sim:.4f}")
    
    if result2['flagged_angles']:
        print(f"\nFlagged angles (low similarity): {', '.join(result2['flagged_angles'])}")
    
    print("\n" + "="*70)
    print("QUICK TEST: SUCCESS")
    print("="*70)
    print("\nNotes:")
    print("- Test 1: Same products should show high similarity (genuine)")
    print("- Test 2: Different products should show low similarity (fraud)")
    print("\nNext steps:")
    print("- Run full pipeline: python run_pipeline.py --config config.yaml")
    print("- Start API server: python api.py --config config.yaml --port 5000")
    print("- See QUICKSTART.md for more examples")
    print()

except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
