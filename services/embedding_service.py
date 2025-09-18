"""
Embedding service for the AI Meeting Tracker application.
Handles text embeddings using LangChain and Google Gemini API.
"""

import logging
from typing import List, Union, Optional
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class EmbeddingService:
    """Service for generating embeddings using Google Gemini API through LangChain."""

    def __init__(self):
        """Initialize the embedding service with LangChain's Google embedding wrapper."""
        try:
            self._embeddings = GoogleGenerativeAIEmbeddings(
                model=settings.gemini_embedding_model,
                google_api_key=settings.google_api_key,
                task_type="SEMANTIC_SIMILARITY",
            )
            logger.info(
                f"Embedding service initialized with model: {settings.gemini_embedding_model}"
            )
        except Exception as e:
            logger.error(f"Failed to initialize embedding service: {e}")
            raise

    def embed(self, text: Union[str, List[str]]) -> List[List[float]]:
        """
        Generate embeddings for a text or list of texts using LangChain.

        Args:
            text: String or list of strings to embed

        Returns:
            List of embedding vectors
        """
        try:
            if isinstance(text, str):
                # Single text embedding
                return [self._embeddings.embed_query(text)]
            else:
                # Filter empty strings
                text = [t for t in text if t.strip()]
                if not text:
                    return []

                # Use LangChain's batch embedding
                return self._embeddings.embed_documents(text)

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            # Return empty embeddings on error
            return [[] for _ in range(len(text) if isinstance(text, list) else 1)]

    def embed_chunks(self, chunks: List[str], batch_size: int = 5) -> List[List[float]]:
        """
        Generate embeddings for chunks of text in batches.

        Args:
            chunks: List of text chunks
            batch_size: Number of chunks to process in each batch

        Returns:
            List of embedding vectors
        """
        all_embeddings = []

        # Process in batches
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            batch_embeddings = []
            for text in batch:
                # Process one at a time to avoid errors affecting the whole batch
                embedding = self.embed(text)
                if embedding and embedding[0]:
                    batch_embeddings.append(embedding[0])
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score between 0 and 1
        """
        import numpy as np

        try:
            # Generate embeddings
            emb1 = self.embed(text1)[0]
            emb2 = self.embed(text2)[0]

            if not emb1 or not emb2:
                logger.warning(
                    "Could not generate embeddings for similarity calculation"
                )
                return 0.0

            # Calculate cosine similarity
            dot_product = np.dot(emb1, emb2)
            norm1 = np.linalg.norm(emb1)
            norm2 = np.linalg.norm(emb2)

            if norm1 == 0 or norm2 == 0:
                return 0.0

            return dot_product / (norm1 * norm2)
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0


# Singleton instance
_embedding_service = None


def get_embedding_service() -> EmbeddingService:
    """Get the embedding service instance."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
