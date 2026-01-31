#!/usr/bin/env python
"""Test the REST API."""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:5000"
DATASET = Path("c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset")

print("\n" + "="*70)
print("REST API TESTING")
print("="*70 + "\n")

# Test 1: Health Check
print("1. Health Check")
print("-" * 70)
try:
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
except Exception as e:
    print(f"ERROR: {e}\n")

# Test 2: Model Info
print("2. Model Information")
print("-" * 70)
try:
    response = requests.get(f"{BASE_URL}/api/v1/model-info")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")
except Exception as e:
    print(f"ERROR: {e}\n")

# Test 3: Single Product Fraud Check
print("3. Single Product Fraud Detection")
print("-" * 70)
try:
    delivery_images = {
        'top': str(DATASET / "delivery/product_001/top.png"),
        'bottom': str(DATASET / "delivery/product_001/bottom.png"),
        'front': str(DATASET / "delivery/product_001/front.png"),
        'back': str(DATASET / "delivery/product_001/back.png"),
        'left': str(DATASET / "delivery/product_001/left.png"),
        'right': str(DATASET / "delivery/product_001/top.png"),
    }
    
    return_images = {
        'top': str(DATASET / "return/product_001/top.png"),
        'bottom': str(DATASET / "return/product_001/bottom.png"),
        'front': str(DATASET / "return/product_001/front.png"),
        'back': str(DATASET / "return/product_001/back.png"),
        'left': str(DATASET / "return/product_001/left.png"),
        'right': str(DATASET / "return/product_001/top.png"),
    }
    
    payload = {
        "product_id": "product_001_api_test",
        "delivery_images": delivery_images,
        "return_images": return_images
    }
    
    response = requests.post(
        f"{BASE_URL}/api/v1/check-fraud",
        json=payload,
        timeout=60
    )
    
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"\nFraud Detection Result:")
    print(f"  Product ID: {result.get('product_id')}")
    print(f"  Status: {result.get('fraud_status').upper()}")
    print(f"  Similarity: {result.get('overall_similarity'):.4f}")
    print(f"  Confidence: {result.get('confidence'):.2%}")
    print(f"\n  Per-angle similarities:")
    for angle, sim in sorted(result.get('angle_similarities', {}).items()):
        print(f"    {angle}: {sim:.4f}")
    
    if result.get('flagged_angles'):
        print(f"\n  Flagged angles: {', '.join(result['flagged_angles'])}")
    print()

except Exception as e:
    print(f"ERROR: {e}\n")

print("="*70)
print("API TESTING COMPLETE")
print("="*70)
print("\nAPI Endpoints Available:")
print("  GET  /health")
print("  GET  /api/v1/model-info")
print("  POST /api/v1/check-fraud")
print("  POST /api/v1/check-fraud-batch")
print("  GET  /api/v1/results/<product_id>")
print("\nServer: http://localhost:5000")
print()
