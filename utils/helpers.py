# utils/helpers.py
import json
from typing import Any, Dict
from datetime import datetime

class JSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for datetime objects"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def format_metric_value(value: float, unit: str) -> str:
    """Format metric value with appropriate unit"""
    if unit == 'bytes':
        for unit in ['B', 'KB', 'MB', 'GB']:
            if value < 1024.0:
                return f"{value:.2f} {unit}"
            value /= 1024.0
        return f"{value:.2f} TB"
    elif unit == 'per_second':
        return f"{value:.2f}/s"
    elif unit == 'milliseconds':
        return f"{value:.2f} ms"
    else:
        return f"{value:.2f}"

def parse_timestamp(ts_str: str) -> datetime:
    """Parse timestamp string to datetime"""
    try:
        return datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
    except:
        return datetime.utcnow()
