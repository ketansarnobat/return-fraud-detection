#!/usr/bin/env python
"""Calibrate fraud detection thresholds based on your dataset."""

import json
from pathlib import Path
from collections import defaultdict

print("\n" + "="*70)
print("FRAUD DETECTION THRESHOLD CALIBRATION")
print("="*70 + "\n")

# Load results
results_file = Path("results/results/fraud_detection_results.json")

if not results_file.exists():
    print(f"ERROR: Results file not found: {results_file}")
    print("Run: python run_pipeline.py --config config.yaml")
    exit(1)

with open(results_file) as f:
    results = json.load(f)

print(f"Loaded {len(results)} results\n")

# Analyze similarity distribution
similarities = [r['overall_similarity'] for r in results]
similarities.sort()

print("SIMILARITY DISTRIBUTION")
print("-" * 70)
print(f"Min:    {min(similarities):.4f}")
print(f"Max:    {max(similarities):.4f}")
print(f"Mean:   {sum(similarities)/len(similarities):.4f}")
print(f"Median: {similarities[len(similarities)//2]:.4f}")
print()

# Percentiles
for p in [10, 25, 50, 75, 90]:
    idx = int(len(similarities) * p / 100)
    print(f"P{p:2d}: {similarities[idx]:.4f}")

print()

# Show bins
print("SIMILARITY BINS")
print("-" * 70)
bins = {
    "< 0.30": 0,
    "0.30-0.40": 0,
    "0.40-0.50": 0,
    "0.50-0.60": 0,
    "0.60-0.70": 0,
    "0.70-0.80": 0,
    "0.80-0.90": 0,
    "> 0.90": 0,
}

for sim in similarities:
    if sim < 0.30:
        bins["< 0.30"] += 1
    elif sim < 0.40:
        bins["0.30-0.40"] += 1
    elif sim < 0.50:
        bins["0.40-0.50"] += 1
    elif sim < 0.60:
        bins["0.50-0.60"] += 1
    elif sim < 0.70:
        bins["0.60-0.70"] += 1
    elif sim < 0.80:
        bins["0.70-0.80"] += 1
    elif sim < 0.90:
        bins["0.80-0.90"] += 1
    else:
        bins["> 0.90"] += 1

for bin_range, count in bins.items():
    pct = 100 * count / len(similarities)
    bar = "#" * int(pct / 2)
    print(f"  {bin_range:10s}: {count:3d} ({pct:5.1f}%) {bar}")

print()

# Recommended thresholds
print("RECOMMENDED THRESHOLD CONFIGURATIONS")
print("-" * 70)

configs = [
    ("Strict (High Confidence)", 0.60, 0.65),
    ("Balanced (Recommended)", 0.50, 0.55),
    ("Lenient (Low False Negatives)", 0.40, 0.45),
]

for name, fraud_thresh, warn_thresh in configs:
    genuine = sum(1 for s in similarities if s > warn_thresh)
    suspicious = sum(1 for s in similarities if fraud_thresh <= s <= warn_thresh)
    fraudulent = sum(1 for s in similarities if s < fraud_thresh)
    
    print(f"\n{name}")
    print(f"  Fraud Threshold: {fraud_thresh:.2f}")
    print(f"  Warning Threshold: {warn_thresh:.2f}")
    print(f"  Results:")
    print(f"    Genuine:    {genuine} ({100*genuine/len(similarities):.1f}%)")
    print(f"    Suspicious: {suspicious} ({100*suspicious/len(similarities):.1f}%)")
    print(f"    Fraudulent: {fraudulent} ({100*fraudulent/len(similarities):.1f}%)")

print()

# How to update config
print("HOW TO UPDATE CONFIG.YAML")
print("-" * 70)
print("""
1. Choose recommended configuration above
2. Edit config.yaml
3. Update thresholds section:

   thresholds:
     fraud_detection: 0.50     # Change this
     warning_threshold: 0.55   # And this

4. Save and run pipeline again:
   python run_pipeline.py --config config.yaml --batch-size 1

5. Check new results:
   cat results/results/fraud_detection_results.json
""")

print("="*70)
print("CALIBRATION COMPLETE")
print("="*70 + "\n")
