# api/models.py
from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime

class QueryRequest(BaseModel):
    question: str
    limit: Optional[int] = 10

class QueryResponse(BaseModel):
    query: str
    answer: str
    confidence: str
    metrics_used: int
    anomalies_found: int
    context: dict
    processing_time: Optional[float] = None

class HealthResponse(BaseModel):
    status: str
    neo4j: str
    groq: str
    embedding_model: str
    timestamp: datetime

class MetricResponse(BaseModel):
    broker_id: str
    topic: str
    component: str
    description: str
    value: float
    unit: str
    timestamp: str
