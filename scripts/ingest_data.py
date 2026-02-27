# scripts/ingest_data.py
#!/usr/bin/env python3
"""
Data ingestion script for Kafka JMX metrics
"""
import sys
import os
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ingestion.data_loader import DataLoader
from ingestion.graph_builder import GraphBuilder
from database.neo4j_connection import Neo4jConnection
from embedding.service import EmbeddingService
from utils.logger import logger
import argparse

def main():
    parser = argparse.ArgumentParser(description='Ingest Kafka JMX metrics into Neo4j')
    parser.add_argument('--file', '-f', required=True, help='Path to JSON metrics file')
    parser.add_argument('--batch-size', '-b', type=int, default=50, help='Batch size for ingestion')
    parser.add_argument('--max-records', '-m', type=int, default=None, help='Maximum records to ingest')
    args = parser.parse_args()
    
    start_time = time.time()
    
    try:
        # Initialize components
        logger.info("🚀 Starting data ingestion...")
        
        neo4j = Neo4jConnection()
        embedder = EmbeddingService()
        builder = GraphBuilder(neo4j, embedder)
        
        # Load data
        loader = DataLoader()
        data = loader.load_json(args.file)
        
        # Limit records if specified
        if args.max_records:
            data = data[:args.max_records]
            logger.info(f"Limited to {args.max_records} records")
        
        # Validate and prepare data
        logger.info("Validating records...")
        valid_data = []
        for record in data:
            if loader.validate_record(record):
                prepared = loader.prepare_record(record)
                valid_data.append(prepared)
        
        logger.info(f"✅ Valid records: {len(valid_data)}/{len(data)}")
        
        if not valid_data:
            logger.error("No valid records to ingest")
            return
        
        # Insert data
        builder.insert_batch(valid_data, args.batch_size)
        
        # Summary
        elapsed_time = time.time() - start_time
        logger.info("="*50)
        logger.info("📊 INGESTION SUMMARY")
        logger.info("="*50)
        logger.info(f"Total records processed: {len(valid_data)}")
        logger.info(f"Batch size: {args.batch_size}")
        logger.info(f"Embedding model: {embedder.model_name}")
        logger.info(f"Time taken: {elapsed_time:.2f} seconds")
        logger.info(f"Records/second: {len(valid_data)/elapsed_time:.2f}")
        logger.info("✅ Ingestion completed successfully!")
        
        neo4j.close()
        
    except KeyboardInterrupt:
        logger.info("⚠️ Ingestion interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Ingestion failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
