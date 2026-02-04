"""
Agent router for directing requests to the appropriate specialized agent.

The AgentRouter is the primary entry point for the multi-agent help desk system.
It routes incoming tickets to the appropriate specialized agent based on category
and can also auto-categorize tickets based on their content.
"""

from typing import Optional, Tuple, Dict, List
import re

from src.agents.base import get_agent_response, AgentFactory


class AgentRouter:
    """
    Routes requests to the appropriate specialized agent based on ticket category.
    
    The router handles:
    - Category validation and normalization
    - Routing to billing, technical, or general agents
    - Auto-categorization based on message content (optional)
    - Response retrieval with proper agent selection
    """
    
    VALID_CATEGORIES = ["billing", "technical", "general"]
    
    # Keywords for auto-categorization
    BILLING_KEYWORDS = [
        "payment", "invoice", "charge", "refund", "subscription",
        "billing", "price", "pricing", "credit card", "transaction",
        "plan", "upgrade", "downgrade", "cancel", "renew", "receipt",
        "discount", "promo", "coupon", "fee", "cost", "pay", "paid",
        "balance", "account balance", "overcharge", "money"
    ]
    
    TECHNICAL_KEYWORDS = [
        "error", "bug", "crash", "not working", "broken", "issue",
        "install", "setup", "configure", "login", "password", "access",
        "slow", "performance", "loading", "connection", "timeout",
        "update", "upgrade", "version", "compatibility", "integration",
        "api", "code", "debug", "fix", "troubleshoot", "reset",
        "sync", "download", "upload", "import", "export", "fail"
    ]
    
    @classmethod
    def route(cls, category: str) -> str:
        """
        Get the agent type for a given category.
        
        Normalizes the category and validates it against known categories.
        Falls back to 'general' for unknown categories.
        
        Args:
            category: The ticket category.
        
        Returns:
            The agent type to handle the request.
        """
        if not category:
            return "general"
        
        normalized = category.lower().strip()
        
        if normalized in cls.VALID_CATEGORIES:
            return normalized
        
        return "general"
    
    @classmethod
    def auto_categorize(cls, subject: str, message: str = "") -> str:
        """
        Automatically determine the ticket category based on content.
        
        Uses keyword matching to suggest the most appropriate category.
        This is a simple heuristic that can be enhanced with ML in the future.
        
        Args:
            subject: The ticket subject line.
            message: The initial message content.
        
        Returns:
            The suggested category (billing, technical, or general).
        """
        # Combine and normalize text for analysis
        text = f"{subject} {message}".lower()
        
        # Count keyword matches for each category
        billing_score = sum(
            1 for keyword in cls.BILLING_KEYWORDS
            if keyword in text
        )
        
        technical_score = sum(
            1 for keyword in cls.TECHNICAL_KEYWORDS
            if keyword in text
        )
        
        # Determine category based on scores
        if billing_score > technical_score and billing_score > 0:
            return "billing"
        elif technical_score > billing_score and technical_score > 0:
            return "technical"
        else:
            return "general"
    
    @classmethod
    def validate_category(cls, category: str) -> Tuple[bool, str]:
        """
        Validate a category string.
        
        Args:
            category: The category to validate.
        
        Returns:
            Tuple of (is_valid, normalized_category_or_error_message).
        """
        if not category:
            return False, "Category cannot be empty"
        
        normalized = category.lower().strip()
        
        if normalized in cls.VALID_CATEGORIES:
            return True, normalized
        
        return False, f"Invalid category '{category}'. Must be one of: {', '.join(cls.VALID_CATEGORIES)}"
    
    @classmethod
    def get_response(
        cls,
        category: str,
        ticket_id: int,
        message: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> Tuple[str, str]:
        """
        Route to the appropriate agent and get a response.
        
        This is the main entry point for processing a customer message.
        It determines the correct agent based on category and returns
        both the agent type used and the response.
        
        Args:
            category: The ticket category.
            ticket_id: The ID of the ticket.
            message: The user's message.
            conversation_history: Optional previous conversation.
        
        Returns:
            Tuple of (agent_type, response_text).
        """
        agent_type = cls.route(category)
        
        response = get_agent_response(
            agent_type=agent_type,
            ticket_id=ticket_id,
            message=message,
            conversation_history=conversation_history
        )
        
        return agent_type, response
    
    @classmethod
    def get_response_with_auto_categorize(
        cls,
        ticket_id: int,
        subject: str,
        message: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> Tuple[str, str, str]:
        """
        Auto-categorize and route to the appropriate agent.
        
        This method automatically determines the category based on
        the subject and message content, then routes to the appropriate agent.
        
        Args:
            ticket_id: The ID of the ticket.
            subject: The ticket subject.
            message: The user's message.
            conversation_history: Optional previous conversation.
        
        Returns:
            Tuple of (category, agent_type, response_text).
        """
        category = cls.auto_categorize(subject, message)
        agent_type, response = cls.get_response(
            category=category,
            ticket_id=ticket_id,
            message=message,
            conversation_history=conversation_history
        )
        
        return category, agent_type, response
    
    @classmethod
    def get_agent_info(cls, category: str) -> Dict:
        """
        Get information about the agent that handles a category.
        
        Args:
            category: The ticket category.
        
        Returns:
            Dictionary with agent information.
        """
        agent_type = cls.route(category)
        
        descriptions = {
            "billing": "Handles payment, subscription, and invoice issues",
            "technical": "Handles technical support and troubleshooting",
            "general": "Handles general inquiries and customer service"
        }
        
        return {
            "agent_type": agent_type,
            "description": descriptions.get(agent_type, "General support"),
            "category": category
        }
