#!/usr/bin/env python
"""Quick setup verification script."""

import sys
import os
from pathlib import Path

print("\n" + "="*70)
print("FRAUD DETECTION PIPELINE - SETUP VERIFICATION")
print("="*70 + "\n")

# 1. Check Python version
print("1. Python Version")
print(f"   Version: {sys.version.split()[0]}")
if sys.version_info >= (3, 8):
    print("   Status: OK (3.8+)\n")
else:
    print("   Status: ERROR (needs 3.8+)\n")
    sys.exit(1)

# 2. Check dependencies
print("2. Dependencies")
deps = {
    'torch': 'PyTorch',
    'torchvision': 'TorchVision',
    'PIL': 'Pillow',
    'numpy': 'NumPy',
    'sklearn': 'scikit-learn',
    'cv2': 'OpenCV',
    'yaml': 'PyYAML',
    'pandas': 'pandas',
    'matplotlib': 'matplotlib'
}

missing = []
for module, name in deps.items():
    try:
        __import__(module)
        print(f"   {name:20s} - OK")
    except ImportError:
        print(f"   {name:20s} - MISSING")
        missing.append(name)

if missing:
    print(f"\n   ERROR: Missing packages: {', '.join(missing)}")
    print("   Run: pip install -r requirements.txt")
    sys.exit(1)
else:
    print()

# 3. Check device
print("3. Device Configuration")
import torch
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"   Device: {device}")
if torch.cuda.is_available():
    print(f"   GPU: {torch.cuda.get_device_name(0)}\n")
else:
    print(f"   GPU: Not available (using CPU)\n")

# 4. Check dataset
print("4. Dataset Structure")
dataset_root = Path("c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset")
if dataset_root.exists():
    print(f"   Root: {dataset_root}")
    
    delivery = dataset_root / "delivery"
    if delivery.exists():
        prod_count = len(list(delivery.glob("product_*")))
        print(f"   Delivery products: {prod_count}")
    
    return_dir = dataset_root / "return"
    if return_dir.exists():
        prod_count = len(list(return_dir.glob("product_*")))
        print(f"   Return products: {prod_count}")
    print()
else:
    print(f"   ERROR: Dataset not found at {dataset_root}\n")

# 5. Check config
print("5. Configuration File")
config_file = Path("config.yaml")
if config_file.exists():
    print(f"   Status: OK ({config_file})")
    from config import PipelineConfig
    try:
        config = PipelineConfig.from_yaml(str(config_file))
        print(f"   Model: {config.model.name}")
        print(f"   GPU enabled: {config.device.use_gpu}")
        print()
    except Exception as e:
        print(f"   ERROR: {e}\n")
        sys.exit(1)
else:
    print(f"   ERROR: {config_file} not found\n")
    sys.exit(1)

# 6. Check modules
print("6. Module Files")
modules = [
    'config.py',
    'utils.py',
    'data_loader.py',
    'feature_extractor.py',
    'fraud_detector.py',
    'pipeline.py',
    'inference.py',
    'api.py',
    'run_pipeline.py'
]

missing_modules = []
for module in modules:
    if Path(module).exists():
        print(f"   {module:25s} - OK")
    else:
        print(f"   {module:25s} - MISSING")
        missing_modules.append(module)

if missing_modules:
    print(f"\n   ERROR: Missing modules: {', '.join(missing_modules)}\n")
    sys.exit(1)
else:
    print()

print("="*70)
print("SETUP VERIFICATION: SUCCESS")
print("="*70)
print("\nNext steps:")
print("1. Run example: python example_usage.py")
print("2. Run pipeline: python run_pipeline.py --config config.yaml")
print("3. Start API: python api.py --config config.yaml --port 5000")
print("\nFor help, see: QUICKSTART.md or README.md\n")
