# api/routes.py
from flask import Blueprint, request, jsonify
from api.models import QueryRequest
from rag.query_engine import QueryEngine
from database.neo4j_connection import Neo4jConnection
from embedding.service import EmbeddingService
from rag.retriever import GraphRetriever
from datetime import datetime
import logging
import time

logger = logging.getLogger(__name__)

# Initialize components (lazy initialization to avoid circular imports)
neo4j_conn = None
embedder = None
retriever = None
query_engine = None

def init_components():
    """Initialize components lazily"""
    global neo4j_conn, embedder, retriever, query_engine
    if neo4j_conn is None:
        neo4j_conn = Neo4jConnection()
        embedder = EmbeddingService()
        retriever = GraphRetriever(neo4j_conn, embedder)
        query_engine = QueryEngine(retriever)

# Create blueprint
api_bp = Blueprint('api', __name__)

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        init_components()
        
        # Check Neo4j
        neo4j_conn.driver.verify_connectivity()
        neo4j_status = "connected"
        
        return jsonify({
            "status": "healthy",
            "neo4j": neo4j_status,
            "groq": "available",
            "embedding_model": embedder.model_name if embedder else "unknown",
            "timestamp": datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }), 503

@api_bp.route('/query', methods=['POST'])
def query():
    """Process a natural language query about Kafka cluster"""
    start_time = time.time()
    
    try:
        init_components()
        
        # Parse request
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        query_req = QueryRequest(**data)
        
        # Process query
        result = query_engine.process_query(query_req.question)
        
        # Add processing time
        result['processing_time'] = round(time.time() - start_time, 2)
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Query error: {str(e)}")
        return jsonify({
            "error": str(e),
            "query": data.get('question', 'unknown') if data else 'unknown'
        }), 500

@api_bp.route('/metrics/recent', methods=['GET'])
def get_recent_metrics():
    """Get recent metrics"""
    try:
        init_components()
        
        limit = int(request.args.get('limit', 20))
        
        query = """
        MATCH (m:Metric)
        OPTIONAL MATCH (m)-[:MEASURED_ON]->(b:Broker)
        OPTIONAL MATCH (m)-[:BELONGS_TO]->(t:Topic)
        RETURN m.description as description,
               m.sample_value as value,
               m.unit as unit,
               m.timestamp as timestamp,
               COALESCE(b.id, 'unknown') as broker,
               COALESCE(t.name, 'N/A') as topic
        ORDER BY m.timestamp DESC
        LIMIT $limit
        """
        
        results = neo4j_conn.execute_query(query, {'limit': limit})
        return jsonify(results), 200
        
    except Exception as e:
        logger.error(f"Error fetching recent metrics: {str(e)}")
        return jsonify({"error": str(e)}), 500

@api_bp.route('/metrics/anomalies', methods=['GET'])
def get_anomalies():
    """Get detected anomalies"""
    try:
        init_components()
        
        hours = int(request.args.get('hours', 24))
        metric = request.args.get('metric', None)
        
        anomalies = retriever.detect_anomalies(metric, hours)
        return jsonify(anomalies), 200
        
    except Exception as e:
        logger.error(f"Error fetching anomalies: {str(e)}")
        return jsonify({"error": str(e)}), 500

@api_bp.route('/cluster/summary', methods=['GET'])
def cluster_summary():
    """Get cluster summary"""
    try:
        init_components()
        
        summary = retriever.get_cluster_summary()
        return jsonify(summary), 200
        
    except Exception as e:
        logger.error(f"Error fetching cluster summary: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Optional: Add a simple test endpoint
@api_bp.route('/test', methods=['GET'])
def test():
    """Test endpoint"""
    return jsonify({
        "message": "API is working",
        "timestamp": datetime.utcnow().isoformat()
    })
