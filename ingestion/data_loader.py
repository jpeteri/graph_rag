# ingestion/data_loader.py
import json
from typing import List, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DataLoader:
    @staticmethod
    def load_json(file_path: str) -> List[Dict]:
        """Load JSON data from file"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            logger.info(f"✅ Loaded {len(data)} records from {file_path}")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON format: {str(e)}")
            raise
        except FileNotFoundError:
            logger.error(f"❌ File not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to load JSON: {str(e)}")
            raise
    
    @staticmethod
    def validate_record(record: Dict) -> bool:
        """Validate record has required fields"""
        required_fields = [
            'broker_id', 'topic', 'component', 'description',
            'unit', 'typical_alert', 'sample_value', 'timestamp'
        ]
        
        missing_fields = [field for field in required_fields if field not in record]
        
        if missing_fields:
            logger.warning(f"Record missing fields: {missing_fields}")
            return False
        
        # Validate data types
        try:
            float(record.get('sample_value', 0))
            return True
        except (TypeError, ValueError):
            logger.warning(f"Invalid sample_value: {record.get('sample_value')}")
            return False
    
    @staticmethod
    def prepare_record(record: Dict) -> Dict:
        """Prepare record by ensuring all fields exist"""
        prepared = {
            'broker_id': record.get('broker_id', 'unknown'),
            'topic': record.get('topic', 'N/A'),
            'partition': record.get('partition', '0'),
            'component': record.get('component', 'unknown'),
            'description': record.get('description', ''),
            'unit': record.get('unit', 'count'),
            'typical_alert': record.get('typical_alert', 'Monitor for anomalies'),
            'sample_value': float(record.get('sample_value', 0)),
            'timestamp': record.get('timestamp', datetime.utcnow().isoformat()),
            '_original_metric': record.get('_original_metric', 'unknown'),
            '_original_labels': record.get('_original_labels', {})
        }
        return prepared
