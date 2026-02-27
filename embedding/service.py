# embedding/service.py
from sentence_transformers import SentenceTransformer
from typing import List, Union
import numpy as np
from config.settings import Config
import logging

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.model_name = Config.EMBEDDING_MODEL
        self.dimension = Config.EMBEDDING_DIMENSION
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load the sentence transformer model"""
        try:
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Loaded embedding model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {str(e)}")
            raise
    
    def embed(self, text: str) -> List[float]:
        """Generate embedding for single text"""
        if not text:
            text = "empty"
        embedding = self.model.encode(text)
        return embedding.tolist()
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if not texts:
            return []
        embeddings = self.model.encode(texts, show_progress_bar=True)
        return [emb.tolist() for emb in embeddings]
    
    def embed_rich_description(self, metric_data: dict) -> str:
        """Create rich text description for embedding"""
        parts = [
            f"{metric_data.get('component', 'unknown')} metric",
            f"for broker {metric_data.get('broker_id', 'unknown')}",
        ]
        
        if metric_data.get('topic') and metric_data['topic'] != 'N/A':
            parts.append(f"topic {metric_data['topic']}")
        
        if metric_data.get('partition') and metric_data['partition'] != '0':
            parts.append(f"partition {metric_data['partition']}")
        
        parts.append(f"value {metric_data.get('sample_value', 0)} {metric_data.get('unit', '')}")
        parts.append(f"alert: {metric_data.get('typical_alert', 'none')}")
        
        return " ".join(parts)
