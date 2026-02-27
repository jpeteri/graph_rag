# rag/prompt_templates.py
import re

class PromptTemplates:
    """Dynamic prompt templates based on question type"""
    
    # System prompts for different response styles
    SYSTEM_PROMPTS = {
        "concise": """You are a Kafka Cluster Performance Expert. 
Provide ONLY a single-line answer. Be extremely concise and direct.
DO NOT add explanations, recommendations, or additional context.
Just answer the question in one line.""",
        
        "detailed": """You are a Kafka Cluster Performance Expert. 
Provide a comprehensive answer with:
1. Direct answer to the question
2. Supporting evidence from metrics
3. Risk assessment if applicable
4. Actionable recommendations
5. Confidence level

Be thorough but clear."""
    }
    
    @staticmethod
    def detect_question_type(question: str) -> str:
        """Detect if question needs concise or detailed answer"""
        
        question_lower = question.lower().strip()
        
        # Patterns for concise answers (what, where, which, who, when)
        concise_patterns = [
            r'^what\s+is\s+the\s+(current\s+)?(\w+)',
            r'^what\s+are\s+the\s+(\w+)',
            r'^where\s+is\s+',
            r'^where\s+are\s+',
            r'^which\s+(\w+)\s+is\s+',
            r'^which\s+(\w+)\s+are\s+',
            r'^who\s+is\s+',
            r'^when\s+(did|was|will)\s+',
            r'^how\s+many\s+',
            r'^how\s+much\s+',
            r'^is\s+there\s+',
            r'^are\s+there\s+',
            r'^does\s+',
            r'^do\s+',
            r'^can\s+',
            r'^has\s+',
            r'^have\s+'
        ]
        
        # Patterns for detailed answers (how, why, explain, describe)
        detailed_patterns = [
            r'^how\s+(do|does|can|to|could|would|should)',
            r'^why\s+(did|does|is|are|was|were)',
            r'^explain\s+',
            r'^describe\s+',
            r'^what\s+is\s+the\s+difference',
            r'^compare\s+',
            r'^analyze\s+',
            r'^tell\s+me\s+about\s+',
            r'^give\s+me\s+details?\s+',
            r'^elaborate\s+',
            r'^clarify\s+'
        ]
        
        # Check for concise patterns first
        for pattern in concise_patterns:
            if re.match(pattern, question_lower):
                return "concise"
        
        # Check for detailed patterns
        for pattern in detailed_patterns:
            if re.match(pattern, question_lower):
                return "detailed"
        
        # Default to concise for very short questions
        if len(question.split()) <= 5:
            return "concise"
        
        # Default to detailed for longer/complex questions
        return "detailed"
    
    @staticmethod
    def create_query_prompt(question: str, context: dict) -> tuple:
        """Create prompt based on question type"""
        
        # Detect question type
        question_type = PromptTemplates.detect_question_type(question)
        
        similar_metrics = context.get('similar_metrics', [])
        cluster_summary = context.get('cluster_summary', {})
        
        # Build context section (same for both types)
        context_text = f"""
Cluster Overview:
- Brokers: {cluster_summary.get('broker_count', 'N/A')}
- Topics: {cluster_summary.get('topic_count', 'N/A')}
- Active Controller: Broker {cluster_summary.get('active_controller', 'N/A')}
- Under-replicated Partitions: {cluster_summary.get('under_replicated_partitions', 0)}

Relevant Metrics:
"""
        
        for i, m in enumerate(similar_metrics[:5], 1):  # Limit to top 5 for concise
            context_text += f"\n{i}. {m['description']} = {m['value']} {m.get('unit', '')} (Broker: {m['broker']})"
        
        # Build question-specific prompt
        if question_type == "concise":
            prompt = f"""Question: {question}

Context:
{context_text}

Answer this question with ONE SENTENCE ONLY. Be direct and specific.
Do not add explanations, recommendations, or any additional text.

Answer:"""
        else:
            prompt = f"""Question: {question}

Context:
{context_text}

Please provide a comprehensive analysis including:
1. Direct answer to the question
2. Supporting evidence from the metrics
3. Any risks or issues identified
4. Actionable recommendations
5. Confidence level in the answer

Answer:"""
        
        return prompt, question_type
    
    @staticmethod
    def get_system_prompt(question_type: str) -> str:
        """Get system prompt based on question type"""
        return PromptTemplates.SYSTEM_PROMPTS.get(
            question_type, 
            PromptTemplates.SYSTEM_PROMPTS["detailed"]
        )
