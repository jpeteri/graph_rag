# ingestion/graph_builder.py
from database.neo4j_connection import Neo4jConnection
from database.models import Neo4jSchema
from embedding.service import EmbeddingService
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class GraphBuilder:
    def __init__(self, neo4j_conn: Neo4jConnection, embedder: EmbeddingService):
        self.neo4j = neo4j_conn
        self.embedder = embedder
        self._init_schema()
    
    def _init_schema(self):
        """Initialize database schema - execute each statement separately"""
        try:
            # Create constraints one by one
            logger.info("Creating constraints...")
            constraint_queries = [
                Neo4jSchema.CREATE_BROKER_CONSTRAINT,
                Neo4jSchema.CREATE_TOPIC_CONSTRAINT,
                Neo4jSchema.CREATE_COMPONENT_CONSTRAINT,
                Neo4jSchema.CREATE_METRIC_CONSTRAINT
            ]
            
            for query in constraint_queries:
                try:
                    self.neo4j.execute_query(query)
                    logger.info(f"✅ Created constraint: {query[:50]}...")
                except Exception as e:
                    logger.warning(f"Constraint may already exist: {str(e)}")
            
            # Create indexes one by one
            logger.info("Creating indexes...")
            index_queries = [
                Neo4jSchema.CREATE_BROKER_INDEX,
                Neo4jSchema.CREATE_TOPIC_INDEX,
                Neo4jSchema.CREATE_TIMESTAMP_INDEX,
                Neo4jSchema.CREATE_METRIC_NAME_INDEX
            ]
            
            for query in index_queries:
                try:
                    self.neo4j.execute_query(query)
                    logger.info(f"✅ Created index: {query[:50]}...")
                except Exception as e:
                    logger.warning(f"Index may already exist: {str(e)}")
            
            # Create vector index
            logger.info("Creating vector index...")
            try:
                self.neo4j.execute_query(Neo4jSchema.CREATE_VECTOR_INDEX)
                logger.info("✅ Created vector index")
            except Exception as e:
                logger.warning(f"Vector index may already exist: {str(e)}")
            
            logger.info("✅ Schema initialization completed")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize schema: {str(e)}")
            # Don't raise - allow continuing if schema already exists
    
    def insert_metric(self, record: Dict) -> str:
        """Insert a single metric with embedding"""
        try:
            # Create rich text for embedding
            rich_text = self.embedder.embed_rich_description(record)
            
            # Generate embedding
            embedding = self.embedder.embed(rich_text)
            
            # Prepare parameters
            params = {
                'broker_id': record.get('broker_id', 'unknown'),
                'topic': record.get('topic', 'N/A'),
                'component': record.get('component', 'unknown'),
                'description': record.get('description', ''),
                'unit': record.get('unit', 'count'),
                'typical_alert': record.get('typical_alert', 'Monitor for anomalies'),
                'sample_value': float(record.get('sample_value', 0)),
                'timestamp': record.get('timestamp'),
                'original_metric': record.get('_original_metric', 'unknown'),
                'embedding': embedding
            }
            
            # Execute query
            result = self.neo4j.execute_query(Neo4jSchema.INSERT_METRIC, params)
            
            if result and len(result) > 0:
                metric_id = result[0].get('metric_id')
                logger.debug(f"✅ Inserted metric: {metric_id}")
                return metric_id
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to insert metric: {str(e)}")
            logger.error(f"Record: {record.get('description', 'unknown')}")
            raise
    
    def insert_batch(self, records: List[Dict], batch_size: int = 100):
        """Insert multiple metrics in batches"""
        total = len(records)
        successful = 0
        failed = 0
        
        logger.info(f"Starting batch insertion of {total} records...")
        
        for i in range(0, total, batch_size):
            batch = records[i:i+batch_size]
            
            # Prepare rich texts for batch embedding
            rich_texts = [self.embedder.embed_rich_description(r) for r in batch]
            embeddings = self.embedder.embed_batch(rich_texts)
            
            # Insert each record
            batch_success = 0
            for j, (record, embedding) in enumerate(zip(batch, embeddings)):
                try:
                    params = {
                        'broker_id': record.get('broker_id', 'unknown'),
                        'topic': record.get('topic', 'N/A'),
                        'component': record.get('component', 'unknown'),
                        'description': record.get('description', ''),
                        'unit': record.get('unit', 'count'),
                        'typical_alert': record.get('typical_alert', 'Monitor for anomalies'),
                        'sample_value': float(record.get('sample_value', 0)),
                        'timestamp': record.get('timestamp'),
                        'original_metric': record.get('_original_metric', 'unknown'),
                        'embedding': embedding
                    }
                    
                    self.neo4j.execute_query(Neo4jSchema.INSERT_METRIC, params)
                    batch_success += 1
                    successful += 1
                    
                except Exception as e:
                    failed += 1
                    logger.error(f"Failed to insert record {i+j}: {str(e)}")
            
            logger.info(f"✅ Batch {i//batch_size + 1}/{(total-1)//batch_size + 1}: "
                       f"{batch_success}/{len(batch)} successful")
        
        logger.info(f"📊 Insertion complete: {successful} successful, {failed} failed")
