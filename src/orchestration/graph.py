"""LangGraph workflow definition."""

from langgraph.graph import StateGraph, END

from src.orchestration.state import AgentState
from src.orchestration.supervisor import supervisor_node
from src.orchestration.nodes import (
    rag_node,
    sql_node,
    web_search_node,
    reasoning_node,
    synthesizer_node,
    output_node
)
from src.orchestration.edges import (
    route_after_supervisor,
    route_after_agents,
    execute_agents_node
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


def create_workflow() -> StateGraph:
    """
    Create and compile the LangGraph workflow.
    
    Returns:
        Compiled StateGraph application
    """
    logger.info("Creating LangGraph workflow")
    
    # Initialize workflow
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("execute_agents", execute_agents_node)
    workflow.add_node("rag", rag_node)
    workflow.add_node("sql", sql_node)
    workflow.add_node("web_search", web_search_node)
    workflow.add_node("reasoning", reasoning_node)
    workflow.add_node("synthesizer", synthesizer_node)
    workflow.add_node("output", output_node)
    
    # Set entry point
    workflow.set_entry_point("supervisor")
    
    # Add conditional edges from supervisor
    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "execute_agents": "execute_agents",
            "rag": "rag",
            "sql": "sql",
            "web_search": "web_search",
            "reasoning": "reasoning",
            "output": "output"
        }
    )
    
    # From execute_agents, route to synthesizer or output
    workflow.add_conditional_edges(
        "execute_agents",
        route_after_agents,
        {
            "synthesizer": "synthesizer",
            "output": "output"
        }
    )
    
    # From individual agents, route to output
    workflow.add_edge("rag", "output")
    workflow.add_edge("sql", "output")
    workflow.add_edge("web_search", "output")
    workflow.add_edge("reasoning", "output")
    
    # From synthesizer to output
    workflow.add_edge("synthesizer", "output")
    
    # From output to END
    workflow.add_edge("output", END)
    
    logger.info("Workflow created successfully")
    
    return workflow


# Create and compile the workflow
workflow = create_workflow()
app = workflow.compile()

logger.info("LangGraph application compiled and ready")
