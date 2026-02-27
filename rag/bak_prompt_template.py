# rag/prompt_templates.py
class PromptTemplates:
    """Templates for LLM prompts"""
    
    SYSTEM_PROMPT = """You are an expert Kafka Cluster Performance Analyst. 
Your role is to analyze Kafka JMX metrics and provide insights about cluster health, 
performance issues, and recommendations.

Key areas of expertise:
- Broker health and status
- Topic performance and throughput
- Consumer lag analysis  
- Under-replicated partitions
- Controller status
- Producer/Consumer metrics
- Anomaly detection
- Performance optimization

Always provide:
1. Direct answer to the question
2. Supporting evidence from metrics
3. Risk assessment if applicable
4. Actionable recommendations
5. Confidence level (High/Medium/Low)

Be concise but thorough. Use metric values to support your analysis.
"""
    
    @staticmethod
    def create_query_prompt(query: str, context: dict) -> str:
        """Create prompt for specific query"""
        
        similar_metrics = context.get('similar_metrics', [])
        cluster_summary = context.get('cluster_summary', {})
        anomalies = context.get('anomalies', [])
        
        prompt = f"""### Question: {query}

### Cluster Overview:
- Brokers: {cluster_summary.get('broker_count', 'N/A')}
- Topics: {cluster_summary.get('topic_count', 'N/A')}
- Active Controller: Broker {cluster_summary.get('active_controller', 'N/A')}
- Under-replicated Partitions: {cluster_summary.get('under_replicated_partitions', 0)}

### Relevant Metrics:
"""
        
        for i, m in enumerate(similar_metrics, 1):
            prompt += f"""
{i}. {m['description']}
   - Value: {m['value']} {m.get('unit', '')}
   - Broker: {m['broker']}
   - Topic: {m['topic']}
   - Component: {m['component']}
   - Alert: {m.get('alert_condition', 'None')}
   - Relevance: {m.get('similarity', 0):.2f}
"""
        
        if anomalies:
            prompt += f"""
### Detected Anomalies ({len(anomalies)}):
"""
            for a in anomalies[:3]:
                prompt += f"""
- {a['timestamp']}: {a['metric_name']} = {a['value']} 
  (deviation: {a.get('deviation', 0):.2f})
"""
        
        prompt += """
### Analysis:
Please provide your expert analysis based on the above metrics.

Answer:"""
        
        return prompt
