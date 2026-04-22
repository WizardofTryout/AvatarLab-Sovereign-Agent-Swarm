"""
=============================================================================
AvatarLab Sovereign Agent Swarm
src/swarm_orchestrator.py

This script demonstrates the Multi-Agent Cognitive Orchestrator pattern.
Claude 3.5 Sonnet acts as the routing intelligence, handling a simulated
handoff between Biometric STT, Specialized Agents, MCP, and TTS.

Core Flow:
1. Receive transcribed text (Local STT strips biometric audio)
2. Claude classifies intent
3. Claude routes to EnterpriseTicketingAgent
4. Agent executes MCP call to internal ERP
5. Agent formats response
6. Output sent to Local TTS to synthesize sovereign audio
=============================================================================
"""

import asyncio
import os
import json
import logging
from typing import Dict, Any, TypedDict, Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langgraph.graph import StateGraph, END

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AvatarLab-Orchestrator")

# Ensure API key is present
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "mock-key-for-local-testing")

# =============================================================================
# State Definition
# =============================================================================

class SwarmState(TypedDict):
    """The shared state passed between agents in the swarm."""
    customer_input_text: str
    classified_intent: str
    agent_logs: list[str]
    final_response_text: str


# =============================================================================
# Agent Nodes (The Swarm)
# =============================================================================

def frontdesk_agent(state: SwarmState) -> Dict[str, Any]:
    """
    The Support Frontdesk Agent (Claude).
    Responsible for classifying the intent of the transcribed audio.
    """
    logger.info("Frontdesk Agent: Analyzing customer input...")
    
    llm = ChatAnthropic(
        model_name="claude-3-5-sonnet-20241022",
        anthropic_api_key=ANTHROPIC_API_KEY,
        temperature=0.0
    )
    
    system_prompt = SystemMessage(
        content="You are the Frontdesk Agent. Classify the customer's request into one of two categories: 'TICKETING' or 'GENERAL_SUPPORT'. Reply with only the category name."
    )
    human_prompt = HumanMessage(content=state["customer_input_text"])
    
    # In a real environment with a valid API key, we would call the model.
    # For this robust enterprise mock, we'll simulate the LLM's classification logic.
    input_lower = state["customer_input_text"].lower()
    intent = "TICKETING" if "erp" in input_lower or "password" in input_lower else "GENERAL_SUPPORT"
    
    logger.info(f"Frontdesk Agent: Intent classified as '{intent}'.")
    return {
        "classified_intent": intent,
        "agent_logs": state.get("agent_logs", []) + [f"Frontdesk routed intent to {intent}"]
    }


def enterprise_ticketing_agent(state: SwarmState) -> Dict[str, Any]:
    """
    The Enterprise Ticketing Agent.
    Triggered when intent is 'TICKETING'. Connects to internal systems via MCP.
    """
    logger.info("Ticketing Agent: Processing ERP request via MCP...")
    
    # Simulated MCP Call to Internal ERP
    mcp_call_success = True
    ticket_id = "ERP-INC-9942"
    
    if mcp_call_success:
        response_text = f"I've successfully reset your ERP password. Your reference ticket is {ticket_id}. Is there anything else I can assist you with?"
        logger.info(f"Ticketing Agent: MCP Call successful. Ticket ID {ticket_id} generated.")
    else:
        response_text = "I'm having trouble connecting to the ERP system right now. Please hold while I transfer you to a human agent."
        
    return {
        "final_response_text": response_text,
        "agent_logs": state.get("agent_logs", []) + ["Ticketing Agent processed MCP request"]
    }


def general_support_agent(state: SwarmState) -> Dict[str, Any]:
    """
    The General Support Agent.
    Handles basic FAQs.
    """
    logger.info("General Support Agent: Handling FAQ...")
    response_text = "I'd be happy to help you with your general inquiry. How can I assist?"
    return {
        "final_response_text": response_text,
        "agent_logs": state.get("agent_logs", []) + ["General Support Agent handled FAQ"]
    }


# =============================================================================
# Routing Logic
# =============================================================================

def route_intent(state: SwarmState) -> Literal["ticketing", "general"]:
    """Conditional edge based on the Frontdesk Agent's classification."""
    if state["classified_intent"] == "TICKETING":
        return "ticketing"
    return "general"


# =============================================================================
# Graph Construction
# =============================================================================

def build_swarm_graph() -> StateGraph:
    """Constructs the LangGraph swarm routing topology."""
    workflow = StateGraph(SwarmState)
    
    # Add Nodes
    workflow.add_node("frontdesk", frontdesk_agent)
    workflow.add_node("ticketing_agent", enterprise_ticketing_agent)
    workflow.add_node("general_agent", general_support_agent)
    
    # Define Edges
    workflow.set_entry_point("frontdesk")
    workflow.add_conditional_edges(
        "frontdesk",
        route_intent,
        {
            "ticketing": "ticketing_agent",
            "general": "general_agent"
        }
    )
    workflow.add_edge("ticketing_agent", END)
    workflow.add_edge("general_agent", END)
    
    return workflow.compile()


# =============================================================================
# Main Execution Runner
# =============================================================================

async def run_omnichannel_pipeline(audio_transcription: str):
    """
    Simulates the full omnichannel pipeline:
    STT -> Swarm Orchestrator -> TTS
    """
    logger.info("==================================================")
    logger.info("🎙️  [MOCK LOCAL STT] Transcribing biometric audio...")
    logger.info(f"📝  [STT OUTPUT] '{audio_transcription}'")
    logger.info("==================================================")
    
    # Initialize the swarm state
    initial_state = SwarmState(
        customer_input_text=audio_transcription,
        classified_intent="",
        agent_logs=[],
        final_response_text=""
    )
    
    # Run the graph
    app = build_swarm_graph()
    logger.info("🧠  [ORCHESTRATOR] Initiating Multi-Agent Swarm processing...")
    final_state = app.invoke(initial_state)
    
    logger.info("==================================================")
    logger.info("🔊  [MOCK LOCAL TTS] Synthesizing final response into sovereign voice audio...")
    logger.info(f"🗣️  [TTS INPUT] '{final_state['final_response_text']}'")
    logger.info("✅  Pipeline Execution Complete.")
    logger.info("==================================================")


if __name__ == "__main__":
    # Simulate an incoming customer request
    simulated_customer_stt_input = "Hi, I need help resetting my ERP password, I'm locked out."
    asyncio.run(run_omnichannel_pipeline(simulated_customer_stt_input))
