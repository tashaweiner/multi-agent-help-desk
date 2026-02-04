"""
Agent module for the Help Desk System.

Contains specialized agents for different support categories:
- Billing Agent: Handles payment and subscription issues
- Technical Agent: Handles technical support and troubleshooting
- General Agent: Handles general inquiries and customer service

The AgentRouter is the primary entry point for routing requests to the
appropriate specialized agent based on ticket category.
"""

from src.agents.router import AgentRouter
from src.agents.base import (
    create_llm,
    create_agent,
    get_agent_response,
    build_message_history,
    AgentFactory,
)
from src.agents.billing import BillingAgent
from src.agents.technical import TechnicalAgent
from src.agents.general import GeneralAgent

__all__ = [
    # Router
    "AgentRouter",
    # Factory and utilities
    "AgentFactory",
    "create_llm",
    "create_agent",
    "get_agent_response",
    "build_message_history",
    # Specialized agents
    "BillingAgent",
    "TechnicalAgent",
    "GeneralAgent",
]
