"""Example usage of the fraud detection pipeline."""

import logging
from pathlib import Path
from inference import FraudDetectionInference
from utils import setup_logging

# Setup logging
setup_logging("INFO")
logger = logging.getLogger(__name__)


def example_1_single_product_check():
    """Example 1: Check a single product pair."""
    print("\n" + "="*70)
    print("EXAMPLE 1: Single Product Fraud Check")
    print("="*70)
    
    inference = FraudDetectionInference("config.yaml")
    
    # Product paths from your dataset
    product_id = "product_001"
    delivery_base = "c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/delivery/product_001"
    return_base = "c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset/return/product_001"
    
    delivery_images = {
        'top': f"{delivery_base}/top.png",
        'bottom': f"{delivery_base}/bottom.png",
        'front': f"{delivery_base}/front.png",
        'back': f"{delivery_base}/back.png",
        'left': f"{delivery_base}/left.png",
        'right': f"{delivery_base}/top.png",  # Using top as placeholder
    }
    
    return_images = {
        'top': f"{return_base}/top.png",
        'bottom': f"{return_base}/bottom.png",
        'front': f"{return_base}/front.png",
        'back': f"{return_base}/back.png",
        'left': f"{return_base}/left.png",
        'right': f"{return_base}/top.png",
    }
    
    # Check product
    try:
        result = inference.check_product(
            product_id=product_id,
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
        for angle, sim in sorted(result['angle_similarities'].items()):
            status = "✓" if sim > 0.75 else "⚠" if sim > 0.70 else "✗"
            print(f"  {status} {angle:8s}: {sim:.4f}")
        
        if result['flagged_angles']:
            print(f"\n⚠ Flagged Angles (low similarity): {', '.join(result['flagged_angles'])}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Please verify image paths in the example")


def example_2_batch_processing():
    """Example 2: Batch check multiple products."""
    print("\n" + "="*70)
    print("EXAMPLE 2: Batch Processing Multiple Products")
    print("="*70)
    
    inference = FraudDetectionInference("config.yaml")
    
    # Prepare batch - check multiple products
    base_path = "c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset"
    
    products = {}
    for prod_num in range(1, 4):  # Check first 3 products
        product_id = f"product_{prod_num:03d}"
        delivery_base = f"{base_path}/delivery/{product_id}"
        return_base = f"{base_path}/return/{product_id}"
        
        # Check if files exist
        if not Path(f"{delivery_base}/top.png").exists():
            logger.warning(f"Skipping {product_id} - files not found")
            continue
        
        products[product_id] = {
            'delivery_images': {
                'top': f"{delivery_base}/top.png",
                'bottom': f"{delivery_base}/bottom.png",
                'front': f"{delivery_base}/front.png",
                'back': f"{delivery_base}/back.png",
                'left': f"{delivery_base}/left.png",
                'right': f"{delivery_base}/top.png",
            },
            'return_images': {
                'top': f"{return_base}/top.png",
                'bottom': f"{return_base}/bottom.png",
                'front': f"{return_base}/front.png",
                'back': f"{return_base}/back.png",
                'left': f"{return_base}/left.png",
                'right': f"{return_base}/top.png",
            }
        }
    
    if products:
        try:
            results = inference.batch_check(products, save_results=True)
            
            # Display summary
            print(f"\nBatch Summary:")
            print(f"  Total Products: {results['summary']['total_products']}")
            print(f"  Genuine: {results['summary']['genuine']}")
            print(f"  Suspicious: {results['summary']['suspicious']}")
            print(f"  Fraudulent: {results['summary']['fraudulent']}")
            print(f"  Average Similarity: {results['summary']['avg_similarity']:.4f}")
            
            # Display individual results
            print(f"\nIndividual Results:")
            for result in results['results']:
                status_symbol = "✓" if result['fraud_status'] == 'genuine' else "⚠" if result['fraud_status'] == 'suspicious' else "✗"
                print(f"  {status_symbol} {result['product_id']}: {result['fraud_status']:12s} (sim: {result['overall_similarity']:.4f})")
        
        except Exception as e:
            print(f"Error processing batch: {e}")
    else:
        print("No products found - check dataset paths")


def example_3_compare_different_products():
    """Example 3: Compare delivery of one product with return of another (fraud case)."""
    print("\n" + "="*70)
    print("EXAMPLE 3: Cross-product Comparison (Simulated Fraud)")
    print("="*70)
    
    inference = FraudDetectionInference("config.yaml")
    
    base_path = "c:/Users/Hp/OneDrive/Desktop/dataset main/ve2dataset/fraud_detection_dataset"
    
    # Use product_001 delivery with product_002 return (should show fraud)
    product_id = "product_001_vs_product_002"
    
    delivery_images = {
        'top': f"{base_path}/delivery/product_001/top.png",
        'bottom': f"{base_path}/delivery/product_001/bottom.png",
        'front': f"{base_path}/delivery/product_001/front.png",
        'back': f"{base_path}/delivery/product_001/back.png",
        'left': f"{base_path}/delivery/product_001/left.png",
        'right': f"{base_path}/delivery/product_001/top.png",
    }
    
    return_images = {
        'top': f"{base_path}/return/product_002/top.png",
        'bottom': f"{base_path}/return/product_002/bottom.png",
        'front': f"{base_path}/return/product_002/front.png",
        'back': f"{base_path}/return/product_002/back.png",
        'left': f"{base_path}/return/product_002/left.png",
        'right': f"{base_path}/return/product_002/top.png",
    }
    
    try:
        result = inference.check_product(
            product_id=product_id,
            delivery_images=delivery_images,
            return_images=return_images,
            save_result=True
        )
        
        print(f"\nComparison Result:")
        print(f"  Product ID: {result['product_id']}")
        print(f"  Fraud Status: {result['fraud_status'].upper()}")
        print(f"  Overall Similarity: {result['overall_similarity']:.4f}")
        print(f"  Confidence: {result['confidence']:.2%}")
        print(f"\n  This comparison should show FRAUDULENT status")
        print(f"  because we're comparing different products")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")


def example_4_programmatic_usage():
    """Example 4: Programmatic usage in your own code."""
    print("\n" + "="*70)
    print("EXAMPLE 4: Programmatic Integration")
    print("="*70)
    
    code = '''
from inference import FraudDetectionInference

# Initialize
inference = FraudDetectionInference("config.yaml")

# Function to check if product should be accepted
def should_accept_return(product_id, delivery_images, return_images):
    """Decide whether to accept product return."""
    result = inference.check_product(
        product_id=product_id,
        delivery_images=delivery_images,
        return_images=return_images
    )
    
    # Business logic
    if result['fraud_status'] == 'genuine':
        return True, "Product accepted - genuine"
    elif result['fraud_status'] == 'suspicious':
        return None, "Product needs manual review"
    else:
        return False, "Product rejected - fraud detected"

# Usage
accepted, reason = should_accept_return(
    product_id="product_123",
    delivery_images={...},
    return_images={...}
)

if accepted:
    print(f"✓ {reason}")
elif accepted is None:
    print(f"⚠ {reason}")
else:
    print(f"✗ {reason}")
'''
    print(code)


if __name__ == "__main__":
    # Run examples
    try:
        example_1_single_product_check()
    except Exception as e:
        logger.error(f"Example 1 failed: {e}")
    
    try:
        example_2_batch_processing()
    except Exception as e:
        logger.error(f"Example 2 failed: {e}")
    
    try:
        example_3_compare_different_products()
    except Exception as e:
        logger.error(f"Example 3 failed: {e}")
    
    example_4_programmatic_usage()
    
    print("\n" + "="*70)
    print("Examples completed!")
    print("="*70 + "\n")
