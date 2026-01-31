"""Entry point for fraud detection pipeline."""

import logging
import argparse
from pathlib import Path

from config import PipelineConfig
from utils import setup_logging
from pipeline import FraudDetectionPipeline

# Setup logging
setup_logging(log_level="INFO")
logger = logging.getLogger(__name__)


def main(config_path: str, batch_size: int = 1):
    """
    Run fraud detection pipeline.
    
    Args:
        config_path: Path to configuration YAML file
        batch_size: Batch size for processing
    """
    # Load configuration
    logger.info(f"Loading configuration from {config_path}")
    config = PipelineConfig.from_yaml(config_path)
    
    # Create and run pipeline
    pipeline = FraudDetectionPipeline(config)
    results = pipeline.run(batch_size=batch_size)
    
    logger.info(f"\nProcessed {len(results)} products")
    logger.info(f"Results saved to {pipeline.output_dirs['results']}")
    
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run fraud detection pipeline")
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to configuration YAML file"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1,
        help="Batch size for processing"
    )
    
    args = parser.parse_args()
    
    # Validate config file
    if not Path(args.config).exists():
        logger.error(f"Config file not found: {args.config}")
        exit(1)
    
    # Run pipeline
    try:
        main(args.config, batch_size=args.batch_size)
        logger.info("Pipeline completed successfully!")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        exit(1)
