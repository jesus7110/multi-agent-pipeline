"""Conditional edge logic for routing in the LangGraph workflow."""

from typing import Literal

from src.orchestration.state import AgentState
from src.utils.logging import get_logger

logger = get_logger(__name__)


def route_after_supervisor(state: AgentState) -> str:
    """
    Route to appropriate node(s) based on supervisor decision.
    
    Args:
        state: Current state
    
    Returns:
        Next node name
    """
    agents_needed = state.get('agents_needed', [])
    execution_strategy = state.get('execution_strategy', 'single')
    
    logger.info(f"Routing: agents_needed={agents_needed}, strategy={execution_strategy}")
    
    if not agents_needed:
        # No agents needed, go straight to output
        return "output"
    
    if len(agents_needed) == 1:
        # Single agent - route directly
        agent_name = agents_needed[0]
        node_map = {
            'retrieval': 'rag',
            'sql': 'sql',
            'web_search': 'web_search',
            'reasoning': 'reasoning'
        }
        return node_map.get(agent_name, 'reasoning')
    
    else:
        # Multiple agents - need to execute them
        # For simplicity in demo, we'll execute them sequentially
        # In production, could use parallel execution
        return "execute_agents"


def route_after_agents(state: AgentState) -> str:
    """
    Route after agent execution - determine if synthesis is needed.
    
    Args:
        state: Current state
    
    Returns:
        Next node name
    """
    agents_used = state.get('agents_used', [])
    
    # Remove 'synthesizer' from count if present
    agent_count = len([a for a in agents_used if a != 'synthesizer'])
    
    logger.info(f"Agents used: {agents_used}, count: {agent_count}")
    
    if agent_count > 1:
        # Multiple agents were used - need synthesis
        return "synthesizer"
    else:
        # Single agent - go to output
        return "output"


def execute_agents_node(state: AgentState) -> dict:
    """
    Execute multiple agents based on supervisor decision.
    
    Args:
        state: Current state
    
    Returns:
        State updates
    """
    from src.orchestration.nodes import (
        rag_node, sql_node, web_search_node, reasoning_node
    )
    
    agents_needed = state.get('agents_needed', [])
    execution_strategy = state.get('execution_strategy', 'sequential')
    
    logger.info(f"Executing {len(agents_needed)} agents: {agents_needed}")
    
    # Map agent names to node functions
    agent_map = {
        'retrieval': rag_node,
        'sql': sql_node,
        'web_search': web_search_node,
        'reasoning': reasoning_node
    }
    
    # Execute agents
    # For demo, we execute sequentially even if strategy is parallel
    # In production, could use asyncio or threading for parallel execution
    
    updates = {}
    
    for agent_name in agents_needed:
        if agent_name in agent_map:
            logger.info(f"Executing agent: {agent_name}")
            try:
                result = agent_map[agent_name](state)
                # Merge results into updates
                updates.update(result)
                # Update state for next agent
                state.update(result)
            except Exception as e:
                logger.error(f"Agent {agent_name} failed: {e}")
                # Continue with other agents
    
    return updates


def should_continue(state: AgentState) -> Literal["continue", "end"]:
    """
    Determine if workflow should continue or end.
    
    Args:
        state: Current state
    
    Returns:
        "continue" or "end"
    """
    # Check if we have a final answer
    if state.get('final_answer'):
        return "end"
    
    # Check if there was an error
    if state.get('error'):
        return "end"
    
    return "continue"
