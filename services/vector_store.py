"""
Vector store service for the AI Meeting Minutes Tracker.
Handles direct integration with Pinecone for vector storage and retrieval.
"""

import logging
from typing import List, Dict, Any, Optional
from pinecone import Pinecone, ServerlessSpec
from services.embedding_service import get_embedding_service
from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorStoreService:
    """Service for storing and retrieving vector embeddings using direct Pinecone API."""
    
    def __init__(self):
        """Initialize direct connection to Pinecone."""
        try:
            # Initialize Pinecone client with API key
            self.pc = Pinecone(api_key=settings.pinecone_api_key)
            
            # Check if our index exists
            available_indexes = self.pc.list_indexes()
            
            # Create index if needed
            if settings.pinecone_index_name not in available_indexes.names():
                self.pc.create_index(
                    name=settings.pinecone_index_name,
                    dimension=settings.pinecone_dimension,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=settings.pinecone_environment
                    )
                )
                logger.info(f"Created new Pinecone index: {settings.pinecone_index_name}")
            
            # Connect to the index
            self.index = self.pc.Index(settings.pinecone_index_name)
            
            # Get embedding service
            self.embedding_service = get_embedding_service()
            
            logger.info(f"Connected to Pinecone index: {settings.pinecone_index_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {e}")
            raise
    
    def store_meeting(self, meeting_id: int, transcript: str, summary: str, 
                     metadata: Dict[str, Any]) -> bool:
        """
        Store meeting transcript and summary with metadata.
        
        Args:
            meeting_id: Unique ID of the meeting
            transcript: Meeting transcript text
            summary: Meeting summary text
            metadata: Additional meeting metadata
            
        Returns:
            Success status
        """
        try:
            # Generate embeddings
            transcript_embedding = self.embedding_service.embed(transcript)[0]
            summary_embedding = self.embedding_service.embed(summary)[0]
            
            if not transcript_embedding or not summary_embedding:
                logger.error(f"Failed to generate embeddings for meeting {meeting_id}")
                return False
            
            # Prepare vectors for Pinecone
            vectors = [
                {
                    "id": f"meeting-transcript-{meeting_id}",
                    "values": transcript_embedding,
                    "metadata": {
                        **metadata,
                        "meeting_id": meeting_id,
                        "content_type": "transcript"
                    }
                },
                {
                    "id": f"meeting-summary-{meeting_id}",
                    "values": summary_embedding,
                    "metadata": {
                        **metadata,
                        "meeting_id": meeting_id,
                        "content_type": "summary"
                    }
                }
            ]
            
            # Insert vectors into Pinecone
            self.index.upsert(vectors=vectors)
            
            logger.info(f"Stored meeting {meeting_id} in vector database")
            return True
        except Exception as e:
            logger.error(f"Failed to store meeting in vector database: {e}")
            return False
    
    def search(self, query: str, top_k: int = 5, 
              filter_criteria: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant content based on query.
        
        Args:
            query: Search query text
            top_k: Number of results to return
            filter_criteria: Optional metadata filters
            
        Returns:
            List of search results with metadata
        """
        try:
            # Generate embedding for query
            query_embedding = self.embedding_service.embed(query)[0]
            
            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []
            
            # Search in Pinecone
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                filter=filter_criteria
            )
            
            # Format results
            formatted_results = []
            for match in results.matches:
                formatted_results.append({
                    "id": match.id,
                    "score": match.score,
                    "metadata": match.metadata
                })
            
            logger.info(f"Search for '{query}' returned {len(formatted_results)} results")
            return formatted_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def store_meeting_chunks(self, meeting_id: int, chunks: List[str], 
                           metadata: Dict[str, Any]) -> bool:
        """
        Store chunked meeting transcript for better retrieval.
        
        Args:
            meeting_id: Unique ID of the meeting
            chunks: List of transcript text chunks
            metadata: Additional meeting metadata
            
        Returns:
            Success status
        """
        try:
            # Generate embeddings for chunks
            chunk_embeddings = self.embedding_service.embed_chunks(chunks)
            
            if not chunk_embeddings:
                logger.error(f"Failed to generate chunk embeddings for meeting {meeting_id}")
                return False
            
            # Prepare vectors to upsert
            vectors = []
            for i, embedding in enumerate(chunk_embeddings):
                if not embedding:
                    continue
                    
                vectors.append({
                    "id": f"meeting-chunk-{meeting_id}-{i}",
                    "values": embedding,
                    "metadata": {
                        **metadata,
                        "meeting_id": meeting_id,
                        "content_type": "chunk",
                        "chunk_index": i,
                        "chunk_text": chunks[i][:1000] if i < len(chunks) else ""
                    }
                })
            
            # Upsert vectors to Pinecone in batches
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i+batch_size]
                self.index.upsert(vectors=batch)
            
            logger.info(f"Stored {len(vectors)} chunks for meeting {meeting_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to store meeting chunks: {e}")
            return False
    
    def delete_meeting(self, meeting_id: int) -> bool:
        """
        Delete all vectors related to a meeting.
        
        Args:
            meeting_id: ID of meeting to delete
            
        Returns:
            Success status
        """
        try:
            # Delete by metadata filter
            self.index.delete(
                filter={"meeting_id": {"$eq": meeting_id}}
            )
            logger.info(f"Deleted meeting {meeting_id} from vector database")
            return True
        except Exception as e:
            logger.error(f"Failed to delete meeting from vector database: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector database.
        
        Returns:
            Dictionary of statistics
        """
        try:
            # Get stats from index
            stats = self.index.describe_index_stats()
            
            # Create dictionary for stats
            result = {}
            result["total_vectors"] = stats.total_vector_count
            result["dimension"] = getattr(stats, "dimension", settings.pinecone_dimension)
            result["namespaces"] = getattr(stats, "namespaces", {})
            
            return result
        except Exception as e:
            logger.error(f"Failed to get vector database stats: {e}")
            error_dict = {}
            error_dict["error"] = str(e)
            return error_dict


# Create singleton pattern for vector store service
_vector_store = None

def get_vector_store() -> VectorStoreService:
    """Get or create the vector store service singleton instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStoreService()
    return _vector_store
