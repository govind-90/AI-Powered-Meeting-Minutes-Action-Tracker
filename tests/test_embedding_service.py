"""
Test script for verifying the EmbeddingService functionality.
"""

import sys
import os
from pathlib import Path
import logging

# Add project root to Python path for imports to work
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure basic logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def test_embedding_service():
    """Test the embedding service functionality."""
    try:
        from services.embedding_service import get_embedding_service
        from config.settings import get_settings

        # Get settings
        settings = get_settings()
        logger.info(
            f"Google API Key: {settings.google_api_key[:5]}...{settings.google_api_key[-5:] if len(settings.google_api_key) > 10 else ''}"
        )
        logger.info(f"Using embedding model: {settings.gemini_embedding_model}")

        # Initialize embedding service
        logger.info("Initializing embedding service...")
        embedding_service = get_embedding_service()

        # Test with a single text
        test_text = (
            "This is a test of the embedding service for AI Meeting Minutes Tracker"
        )
        logger.info(f"Generating embedding for text: '{test_text}'")

        embedding = embedding_service.embed(test_text)

        if embedding and len(embedding) > 0 and len(embedding[0]) > 0:
            logger.info(
                f"Successfully generated embedding with dimension: {len(embedding[0])}"
            )
            logger.info(f"First 5 values: {embedding[0][:5]}")
            logger.info("Embedding service is working correctly!")
        else:
            logger.error("Failed to generate valid embedding")

        # Test similarity
        text1 = "Discuss project deadlines and milestones"
        text2 = "Review project timeline and key deliverables"
        logger.info(f"Calculating similarity between '{text1}' and '{text2}'")

        similarity = embedding_service.similarity(text1, text2)
        logger.info(f"Similarity score: {similarity:.4f}")

        return True
    except Exception as e:
        logger.error(f"Error testing embedding service: {e}")
        return False


if __name__ == "__main__":
    logger.info("Starting embedding service test...")
    success = test_embedding_service()
    logger.info(f"Test {'completed successfully' if success else 'failed'}")
