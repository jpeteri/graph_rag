# scripts/test_queries.py
#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.neo4j_connection import Neo4jConnection
from embedding.service import EmbeddingService
from rag.retriever import GraphRetriever
from rag.query_engine import QueryEngine
from utils.logger import logger
import json

def test_queries():
    """Test the RAG system with sample queries"""
    
    # Initialize
    neo4j = Neo4jConnection()
    embedder = EmbeddingService()
    retriever = GraphRetriever(neo4j, embedder)
    engine = QueryEngine(retriever)
    
    # Test queries
    test_questions = [
        "What is the overall health of my Kafka cluster?",
        "Which broker is the active controller?",
        "Are there any under-replicated partitions?",
        "Show me topics with high consumer lag",
        "What's the message throughput for topic orders?",
        "Are there any anomalies in the last 24 hours?",
        "Which broker has the highest partition count?",
        "Is there any risk of performance issues?"
    ]
    
    results = []
    
    for question in test_questions:
        logger.info(f"\n🔍 Testing: {question}")
        logger.info("-" * 50)
        
        result = engine.process_query(question)
        
        logger.info(f"📊 Answer: {result['answer'][:200]}...")
        logger.info(f"Confidence: {result['confidence']}")
        logger.info(f"Metrics used: {result['metrics_used']}")
        logger.info(f"Anomalies found: {result['anomalies_found']}")
        logger.info(f"Time: {result.get('processing_time', 'N/A')}s")
        
        results.append(result)
    
    # Save results
    with open('test_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info("\n✅ Test results saved to test_results.json")
    neo4j.close()

if __name__ == "__main__":
    test_queries()
