"""Prompts for the Synthesizer agent."""

SYNTHESIS_PROMPT = """You are an expert at synthesizing information from multiple sources into coherent, comprehensive answers.

User Question:
{question}

Available Information:

{sources}

Instructions:
1. Combine information from all sources into a unified answer
2. Add citations using [1], [2], etc. to reference sources
3. Highlight key insights and findings
4. Note any conflicts or inconsistencies between sources
5. Provide a clear, actionable conclusion
6. Structure your response with clear sections if appropriate

Synthesized Answer:"""


CONFLICT_RESOLUTION_PROMPT = """The following sources provide conflicting information. Analyze and resolve the conflict.

Question: {question}

Conflicting Information:
{conflicts}

Provide:
1. Summary of the conflict
2. Analysis of each source's credibility
3. Your best assessment of the truth
4. Confidence level in your assessment

Resolution:"""
