"""LangGraph state graph builder for ReAct reasoning loop."""
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from src.models.state_models import ReActState
from src.utils.logger import logger


def should_refine(state: ReActState) -> Literal["refine", "output"]:
    """Conditional edge: determine if refinement is needed.
    
    Args:
        state: Current ReAct state
        
    Returns:
        Next node: "refine" or "output"
    """
    # If iteration limit exceeded, go to output
    if state.iteration_count >= state.max_iterations:
        logger.warning(f"Max iterations ({state.max_iterations}) reached")
        return "output"
    
    # If confidence is low, go to refine
    if state.confidence < 0.6:
        logger.debug(f"Low confidence ({state.confidence}), going to refine")
        return "refine"
    
    # Otherwise, go directly to output
    logger.debug(f"Sufficient confidence ({state.confidence}), going to output")
    return "output"


def should_iterate(state: ReActState) -> Literal["think", "clarify"]:
    """Conditional edge: determine if another iteration is needed.
    
    Args:
        state: Current ReAct state
        
    Returns:
        Next node: "think" (iterate) or "clarify" (request clarification)
    """
    # If should_clarify flag is set, generate clarification
    if state.should_clarify:
        logger.debug("Clarification needed, going to output clarification")
        return "clarify"
    
    # If not complete and under iteration limit, iterate
    if not state.is_complete and state.iteration_count < state.max_iterations:
        logger.debug(f"Iterating (iteration {state.iteration_count + 1})")
        return "think"
    
    # Otherwise, go to clarification/output
    return "clarify"


def build_react_graph(think_node, act_node, observe_node, refine_node, output_node) -> StateGraph:
    """Build LangGraph state graph for ReAct reasoning.
    
    Args:
        think_node: Function for Think node
        act_node: Function for Act node
        observe_node: Function for Observe node
        refine_node: Function for Refine node
        output_node: Function for Output node
        
    Returns:
        Compiled StateGraph
    """
    logger.info("Building ReAct state graph")
    
    # Create state graph with ReActState
    graph = StateGraph(ReActState)
    
    # Add nodes
    graph.add_node("think", think_node)
    graph.add_node("act", act_node)
    graph.add_node("observe", observe_node)
    graph.add_node("refine", refine_node)
    graph.add_node("output", output_node)
    
    # Set entry point
    graph.set_entry_point("think")
    
    # Add sequential edges
    graph.add_edge("think", "act")
    graph.add_edge("act", "observe")
    
    # Add conditional edge from observe
    graph.add_conditional_edges(
        "observe",
        should_refine,
        {
            "refine": "refine",
            "output": "output"
        }
    )
    
    # Add conditional edge from refine
    graph.add_conditional_edges(
        "refine",
        should_iterate,
        {
            "think": "think",  # Loop back for another iteration
            "clarify": "output"  # Output clarification
        }
    )
    
    # Set finish point
    graph.add_edge("output", END)
    
    logger.info("ReAct state graph built successfully")
    
    # Compile and return
    return graph.compile()
