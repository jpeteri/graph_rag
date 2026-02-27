# rag/query_engine.py
from rag.retriever import GraphRetriever
from rag.prompt_templates import PromptTemplates
from groq import Groq
from config.settings import Config
import logging
import time

logger = logging.getLogger(__name__)

class QueryEngine:
    def __init__(self, retriever: GraphRetriever):
        self.retriever = retriever
        self.groq_client = Groq(api_key=Config.GROQ_API_KEY)
        self.model = Config.GROQ_MODEL
    
    def process_query(self, user_query: str) -> dict:
        """Process user query and return appropriate response"""
        start_time = time.time()
        
        try:
            # Step 1: Detect question type
            question_type = PromptTemplates.detect_question_type(user_query)
            logger.info(f"🔍 Detected question type: {question_type}")
            
            # Step 2: Retrieve relevant context
            logger.info(f"📊 Retrieving context for: {user_query}")
            context = self.retriever.hybrid_retrieve(
                user_query, 
                limit=10 if question_type == "detailed" else 5  # Fewer metrics for concise
            )
            
            # Step 3: Generate dynamic prompt
            prompt, detected_type = PromptTemplates.create_query_prompt(user_query, context)
            
            # Step 4: Get system prompt based on question type
            system_prompt = PromptTemplates.get_system_prompt(question_type)
            
            # Step 5: Get LLM response from Groq
            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 if question_type == "concise" else 0.3,
                max_tokens=100 if question_type == "concise" else 1024  # Shorter for concise
            )
            
            answer = response.choices[0].message.content.strip()
            
            # Post-process concise answers to ensure they're one line
            if question_type == "concise":
                # Remove any newlines
                answer = ' '.join(answer.split('\n'))
                # Truncate if too long
                if len(answer) > 200:
                    answer = answer[:197] + "..."
            
            # Step 6: Calculate confidence
            confidence = self._calculate_confidence(context, question_type)
            
            processing_time = round(time.time() - start_time, 2)
            logger.info(f"✅ Query processed in {processing_time}s")
            
            return {
                'query': user_query,
                'answer': answer,
                'question_type': question_type,
                'confidence': confidence,
                'metrics_used': len(context.get('similar_metrics', [])),
                'anomalies_found': len(context.get('anomalies', [])),
                'processing_time': processing_time,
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
                'question_type': 'error',
                'confidence': 'Low',
                'error': str(e),
                'processing_time': round(time.time() - start_time, 2)
            }
    
    def _calculate_confidence(self, context: dict, question_type: str) -> str:
        """Calculate confidence level based on available data"""
        similar_count = len(context.get('similar_metrics', []))
        has_summary = bool(context.get('cluster_summary'))
        
        if question_type == "concise":
            # For concise answers, we need less data
            if similar_count > 3 and has_summary:
                return 'High'
            elif similar_count > 1 and has_summary:
                return 'Medium'
            else:
                return 'Low'
        else:
            # For detailed answers, we need more data
            if similar_count > 8 and has_summary:
                return 'High'
            elif similar_count > 4 and has_summary:
                return 'Medium'
            else:
                return 'Low'
