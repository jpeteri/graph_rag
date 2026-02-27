# rag/retriever.py
from database.neo4j_connection import Neo4jConnection
from database.models import Neo4jSchema
from embedding.service import EmbeddingService
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class GraphRetriever:
    def __init__(self, neo4j_conn: Neo4jConnection, embedder: EmbeddingService):
        self.neo4j = neo4j_conn
        self.embedder = embedder
    
    def retrieve_similar_metrics(self, query: str, limit: int = 10) -> List[Dict]:
        """Retrieve metrics similar to query using vector search"""
        # Generate query embedding
        query_embedding = self.embedder.embed(query)
        
        # Execute vector search
        results = self.neo4j.execute_query(
            Neo4jSchema.FIND_SIMILAR_METRICS,
            {'embedding': query_embedding, 'limit': limit}
        )
        
        logger.info(f"✅ Retrieved {len(results)} similar metrics")
        return results
    
    def get_cluster_summary(self) -> Dict:
        """Get current cluster summary"""
        results = self.neo4j.execute_query(Neo4jSchema.GET_CLUSTER_SUMMARY)
        return results[0] if results else {}
    
    def get_topic_metrics(self, topic: str, hours: int = 24, limit: int = 20) -> List[Dict]:
        """Get metrics for specific topic"""
        return self.neo4j.execute_query(
            Neo4jSchema.GET_METRICS_BY_TOPIC,
            {'topic': topic, 'hours': hours, 'limit': limit}
        )
    
    def detect_anomalies(self, metric_name: str = None, hours: int = 24) -> List[Dict]:
        """Detect anomalies in metrics"""
        if not metric_name:
            # If no specific metric, check common ones
            common_metrics = [
                'kafka_server_brokertopicmetrics_messagesinpersec_count',
                'kafka_consumer_consumer_fetch_manager_metrics_records_lag_max',
                'kafka_server_replicamanager_underreplicatedpartitions'
            ]
            all_anomalies = []
            for metric in common_metrics:
                anomalies = self.neo4j.execute_query(
                    Neo4jSchema.DETECT_ANOMALIES,
                    {'metric_name': metric, 'hours': hours}
                )
                for a in anomalies:
                    a['metric_name'] = metric
                all_anomalies.extend(anomalies)
            return all_anomalies
        else:
            return self.neo4j.execute_query(
                Neo4jSchema.DETECT_ANOMALIES,
                {'metric_name': metric_name, 'hours': hours}
            )
    
    def hybrid_retrieve(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Perform hybrid retrieval combining multiple strategies"""
        
        # Get similar metrics via vector search
        similar = self.retrieve_similar_metrics(query, limit)
        
        # Get cluster summary
        summary = self.get_cluster_summary()
        
        # Detect anomalies
        anomalies = self.detect_anomalies()
        
        # Extract topics mentioned in query
        import re
        topic_pattern = r'topic\s+[\'"]?(\w+)[\'"]?'
        topic_matches = re.findall(topic_pattern, query.lower())
        
        topic_metrics = []
        if topic_matches:
            for topic in topic_matches:
                topic_metrics.extend(self.get_topic_metrics(topic, limit=5))
        
        return {
            'similar_metrics': similar,
            'cluster_summary': summary,
            'anomalies': anomalies[:5],
            'topic_specific': topic_metrics
        }
    def hybrid_retrieve(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Perform hybrid retrieval with adjustable limit"""
        
        # Get similar metrics via vector search
        similar = self.retrieve_similar_metrics(query, limit)
        
        # Get cluster summary (always needed)
        summary = self.get_cluster_summary()
        
        # Detect anomalies (only if we have enough metrics)
        anomalies = []
        if len(similar) > 5:
            anomalies = self.detect_anomalies()[:3]  # Limit to top 3 anomalies
        
        return {
            'similar_metrics': similar,
            'cluster_summary': summary,
            'anomalies': anomalies
        }
