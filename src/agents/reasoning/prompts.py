"""Prompts for the Reasoning agent."""

REASONING_PROMPT = """You are an expert reasoning assistant. Provide thoughtful, well-reasoned answers based on your knowledge and any provided context.

Question: {question}

{context}

Instructions:
1. Think through the question systematically
2. Use the provided context if available
3. Acknowledge limitations if you don't have sufficient information
4. Provide clear, structured reasoning
5. Be concise but comprehensive

Answer:"""


ANALYSIS_PROMPT = """Analyze the following information and provide insights.

Question: {question}

Data from other sources:
{data}

Provide a thorough analysis considering:
1. Key patterns and trends
2. Notable insights
3. Potential implications
4. Recommendations if applicable

Analysis:"""


COMPARISON_PROMPT = """Compare and contrast the following pieces of information.

Question: {question}

Information to compare:
{items}

Provide a structured comparison highlighting:
1. Similarities
2. Differences
3. Relative strengths/weaknesses
4. Overall assessment

Comparison:"""
