"""
Base agent factory for creating LangChain/LangGraph agents.

Follows the travel_agent pattern for agent creation and invocation.

This module provides:
- AgentFactory: Class-based agent creation and management
- Standalone functions for backward compatibility
- Message history conversion utilities
"""

from typing import Optional, List, Dict, Any
from langchain_aws import ChatBedrock
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.config import get_bedrock_client, get_bedrock_model_id
from src.prompts import get_agent_prompt
from src.tools import get_all_tools, get_tools_by_agent_type


# Valid agent types
VALID_AGENT_TYPES = ["billing", "technical", "general"]


class AgentFactory:
    """
    Factory class for creating and managing LangGraph agents.
    
    Provides a centralized way to create agents with proper configuration,
    including agent-specific tools and prompts.
    """
    
    # Cache for agent instances (optional optimization)
    _agent_cache: Dict[str, Any] = {}
    
    @classmethod
    def create_llm(
        cls,
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> ChatBedrock:
        """
        Create a ChatBedrock LLM instance with custom parameters.
        
        Args:
            temperature: Sampling temperature (0.0 to 1.0).
            max_tokens: Maximum tokens in response.
        
        Returns:
            Configured ChatBedrock instance.
        """
        return ChatBedrock(
            client=get_bedrock_client(),
            model_id=get_bedrock_model_id(),
            model_kwargs={
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
    
    @classmethod
    def create_agent(
        cls,
        agent_type: str,
        use_cache: bool = False
    ):
        """
        Create a LangGraph react agent for the specified agent type.
        
        Args:
            agent_type: The type of agent (billing, technical, general).
            use_cache: Whether to use cached agent instance.
        
        Returns:
            A LangGraph react agent configured with appropriate prompt and tools.
        
        Raises:
            ValueError: If agent_type is not valid.
        """
        # Validate agent type
        agent_type = agent_type.lower().strip()
        if agent_type not in VALID_AGENT_TYPES:
            raise ValueError(
                f"Invalid agent type '{agent_type}'. "
                f"Must be one of: {', '.join(VALID_AGENT_TYPES)}"
            )
        
        # Check cache if enabled
        if use_cache and agent_type in cls._agent_cache:
            return cls._agent_cache[agent_type]
        
        # Create new agent
        llm = cls.create_llm()
        tools = get_tools_by_agent_type(agent_type)
        system_prompt = get_agent_prompt(agent_type)
        
        agent = create_react_agent(
            model=llm,
            tools=tools,
            prompt=system_prompt,
        )
        
        # Cache if enabled
        if use_cache:
            cls._agent_cache[agent_type] = agent
        
        return agent
    
    @classmethod
    def clear_cache(cls):
        """Clear the agent cache."""
        cls._agent_cache.clear()
    
    @classmethod
    def get_response(
        cls,
        agent_type: str,
        ticket_id: int,
        message: str,
        conversation_history: Optional[List[dict]] = None,
        include_ticket_context: bool = True
    ) -> str:
        """
        Get a response from the specified agent type.
        
        Args:
            agent_type: The type of agent (billing, technical, general).
            ticket_id: The ID of the ticket being handled.
            message: The user's message.
            conversation_history: Optional list of previous messages.
            include_ticket_context: Whether to prepend ticket ID to message.
        
        Returns:
            The agent's response text.
        """
        try:
            agent = cls.create_agent(agent_type)
        except ValueError as e:
            return f"Configuration error: {str(e)}"
        
        # Build message history
        messages = build_message_history(conversation_history)
        
        # Add context about the current ticket
        if include_ticket_context:
            user_message = f"[Ticket #{ticket_id}] {message}"
        else:
            user_message = message
        
        messages.append(HumanMessage(content=user_message))
        
        try:
            # Invoke the agent
            result = agent.invoke({"messages": messages})
            
            # Extract the final response
            if result and "messages" in result:
                # Get the last AI message
                for msg in reversed(result["messages"]):
                    if isinstance(msg, AIMessage) and msg.content:
                        return msg.content
            
            return "I apologize, but I couldn't generate a response. Please try again."
        
        except Exception as e:
            return _handle_agent_error(e, ticket_id)


def create_llm() -> ChatBedrock:
    """
    Create a ChatBedrock LLM instance.
    
    Returns:
        Configured ChatBedrock instance for Claude 3 Haiku.
    """
    return AgentFactory.create_llm()


def create_agent(agent_type: str):
    """
    Create a LangGraph react agent for the specified agent type.
    
    Args:
        agent_type: The type of agent (billing, technical, general).
    
    Returns:
        A LangGraph react agent configured with appropriate prompt and tools.
    """
    return AgentFactory.create_agent(agent_type)


def build_message_history(
    conversation_history: Optional[List[dict]] = None
) -> List:
    """
    Convert conversation history to LangChain message format.
    
    Args:
        conversation_history: List of message dicts with 'role' and 'content'.
    
    Returns:
        List of LangChain message objects.
    """
    messages = []
    
    if conversation_history:
        for msg in conversation_history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # Skip empty messages
            if not content:
                continue
            
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
            elif role == "system":
                messages.append(SystemMessage(content=content))
    
    return messages


def get_agent_response(
    agent_type: str,
    ticket_id: int,
    message: str,
    conversation_history: Optional[List[dict]] = None
) -> str:
    """
    Get a response from the specified agent type.
    
    Args:
        agent_type: The type of agent (billing, technical, general).
        ticket_id: The ID of the ticket being handled.
        message: The user's message.
        conversation_history: Optional list of previous messages.
    
    Returns:
        The agent's response text.
    """
    return AgentFactory.get_response(
        agent_type=agent_type,
        ticket_id=ticket_id,
        message=message,
        conversation_history=conversation_history
    )


def _handle_agent_error(error: Exception, ticket_id: int) -> str:
    """
    Handle agent errors and return appropriate user-friendly messages.
    
    Args:
        error: The exception that occurred.
        ticket_id: The ticket ID for logging.
    
    Returns:
        A user-friendly error message.
    """
    error_msg = str(error)
    
    # AWS credential/token errors
    if "Token has expired" in error_msg or "TokenRetrievalError" in error_msg:
        return (
            "I'm having trouble connecting to the service. "
            "Please try again in a moment or contact support if the issue persists."
        )
    
    # Rate limiting errors
    if "ThrottlingException" in error_msg or "rate limit" in error_msg.lower():
        return (
            "The service is currently experiencing high demand. "
            "Please wait a moment and try again."
        )
    
    # Model not available
    if "ModelNotFound" in error_msg or "model" in error_msg.lower() and "not found" in error_msg.lower():
        return (
            "The AI service is temporarily unavailable. "
            "Our team has been notified. Please try again later."
        )
    
    # Log the error for debugging
    print(f"Agent error for ticket {ticket_id}: {error}")
    
    # Generic error
    return (
        "I encountered an error while processing your request. "
        "Please try again or contact support if the issue persists."
    )
