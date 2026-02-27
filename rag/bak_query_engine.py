# rag/query_engine.py
from rag.retriever import GraphRetriever
from rag.prompt_templates import PromptTemplates
from groq import Groq
from config.settings import Config
import logging

logger = logging.getLogger(__name__)

class QueryEngine:
    def __init__(self, retriever: GraphRetriever):
        self.retriever = retriever
        self.groq_client = Groq(api_key=Config.GROQ_API_KEY)
        self.model = Config.GROQ_MODEL
    
    def process_query(self, user_query: str) -> dict:
        """Process user query and return response"""
        try:
            # Step 1: Retrieve relevant context
            logger.info(f"🔍 Processing query: {user_query}")
            context = self.retriever.hybrid_retrieve(user_query)
            
            # Step 2: Generate prompt
            prompt = PromptTemplates.create_query_prompt(user_query, context)
            
            # Step 3: Get LLM response from Groq
            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PromptTemplates.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2048
            )
            
            answer = response.choices[0].message.content
            
            # Step 4: Calculate confidence
            confidence = self._calculate_confidence(context)
            
            return {
                'query': user_query,
                'answer': answer,
                'confidence': confidence,
                'metrics_used': len(context.get('similar_metrics', [])),
                'anomalies_found': len(context.get('anomalies', [])),
                'context': {
                    'brokers': context.get('cluster_summary', {}).get('broker_count'),
                    'topics': context.get('cluster_summary', {}).get('topic_count'),
                    'active_controller': context.get('cluster_summary', {}).get('active_controller')
                }
            }
            
        except Exception as e:
            logger.error(f"❌ Error processing query: {str(e)}")
            return {
                'query': user_query,
                'answer': f"Error processing query: {str(e)}",
                'confidence': 'Low',
                'error': str(e)
            }
    
    def _calculate_confidence(self, context: dict) -> str:
        """Calculate confidence level based on available data"""
        similar_count = len(context.get('similar_metrics', []))
        has_summary = bool(context.get('cluster_summary'))
        
        if similar_count > 10 and has_summary:
            return 'High'
        elif similar_count > 5 and has_summary:
            return 'Medium'
        else:
            return 'Low'
