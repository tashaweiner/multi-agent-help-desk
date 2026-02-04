"""
General customer service agent for handling general inquiries.

The GeneralAgent handles non-specialized inquiries including:
- Product information and feature questions
- Company policy inquiries
- Feedback and suggestions
- General account questions
- Misdirected tickets that need routing
"""

from typing import Optional, List, Dict, Any, Tuple
from src.agents.base import AgentFactory, get_agent_response


class GeneralAgent:
    """
    Specialized agent for general customer service.
    
    Handles general inquiries, product questions, feedback,
    and tickets that don't fit billing or technical categories.
    Also helps identify misdirected tickets.
    """
    
    AGENT_TYPE = "general"
    
    # Common inquiry types
    INQUIRY_TYPES = [
        "product_info",
        "feature_question",
        "policy_inquiry",
        "feedback",
        "feature_request",
        "partnership_inquiry",
        "account_profile",
        "misdirected",
        "other"
    ]
    
    # Keywords that suggest the ticket should be rerouted
    BILLING_REDIRECT_KEYWORDS = [
        "payment", "charge", "refund", "invoice", "subscription",
        "billing", "price", "credit card", "cancel subscription"
    ]
    
    TECHNICAL_REDIRECT_KEYWORDS = [
        "error", "bug", "not working", "crash", "install",
        "login problem", "password reset", "slow", "fix"
    ]
    
    @classmethod
    def get_response(
        cls,
        ticket_id: int,
        message: str,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """
        Get a response from the general support agent.
        
        Args:
            ticket_id: The ID of the ticket.
            message: The user's message.
            conversation_history: Optional previous conversation.
        
        Returns:
            The agent's response.
        """
        return get_agent_response(
            agent_type=cls.AGENT_TYPE,
            ticket_id=ticket_id,
            message=message,
            conversation_history=conversation_history
        )
    
    @classmethod
    def categorize_inquiry(cls, message: str) -> str:
        """
        Categorize the inquiry type based on message content.
        
        Args:
            message: The customer's message.
        
        Returns:
            The inquiry type category.
        """
        message_lower = message.lower()
        
        # Check for specific inquiry types
        if any(word in message_lower for word in ["what is", "tell me about", "information about"]):
            return "product_info"
        elif any(word in message_lower for word in ["how to", "can i", "is it possible", "feature"]):
            return "feature_question"
        elif any(word in message_lower for word in ["policy", "terms", "rules", "allowed"]):
            return "policy_inquiry"
        elif any(word in message_lower for word in ["feedback", "suggestion", "improve", "would be nice"]):
            return "feedback"
        elif any(word in message_lower for word in ["request", "add feature", "wish", "please add"]):
            return "feature_request"
        elif any(word in message_lower for word in ["partner", "business", "enterprise", "reseller"]):
            return "partnership_inquiry"
        elif any(word in message_lower for word in ["profile", "account info", "update my", "change my"]):
            return "account_profile"
        
        # Check for misdirected tickets
        if cls.should_redirect(message)[0]:
            return "misdirected"
        
        return "other"
    
    @classmethod
    def should_redirect(cls, message: str) -> Tuple[bool, Optional[str]]:
        """
        Check if the ticket should be redirected to another agent.
        
        Args:
            message: The customer's message.
        
        Returns:
            Tuple of (should_redirect, suggested_category or None).
        """
        message_lower = message.lower()
        
        # Count keyword matches
        billing_matches = sum(
            1 for keyword in cls.BILLING_REDIRECT_KEYWORDS
            if keyword in message_lower
        )
        
        technical_matches = sum(
            1 for keyword in cls.TECHNICAL_REDIRECT_KEYWORDS
            if keyword in message_lower
        )
        
        # Threshold for suggesting redirect (at least 2 keyword matches)
        threshold = 2
        
        if billing_matches >= threshold and billing_matches > technical_matches:
            return True, "billing"
        elif technical_matches >= threshold and technical_matches > billing_matches:
            return True, "technical"
        
        return False, None
    
    @classmethod
    def get_redirect_suggestion(cls, target_category: str) -> str:
        """
        Get a friendly message suggesting ticket redirect.
        
        Args:
            target_category: The category to redirect to.
        
        Returns:
            A suggestion message for the customer.
        """
        suggestions = {
            "billing": (
                "It looks like your inquiry is related to billing or payments. "
                "I'd recommend recategorizing this ticket to 'billing' so our "
                "billing specialists can assist you more effectively."
            ),
            "technical": (
                "It looks like you're experiencing a technical issue. "
                "I'd recommend recategorizing this ticket to 'technical' so our "
                "technical support team can help troubleshoot the problem."
            )
        }
        
        return suggestions.get(
            target_category,
            "This inquiry might be better handled by a specialized team."
        )
    
    @classmethod
    def get_common_responses(cls) -> Dict[str, str]:
        """
        Get common response templates for general inquiries.
        
        Returns:
            Dictionary of inquiry type to response template.
        """
        return {
            "product_info": (
                "Thank you for your interest! I'd be happy to provide "
                "information about our product and its features."
            ),
            "feature_question": (
                "Great question! Let me explain how that feature works."
            ),
            "policy_inquiry": (
                "I can help clarify our policies. Here's what you need to know."
            ),
            "feedback": (
                "Thank you so much for taking the time to share your feedback! "
                "We really value input from our customers."
            ),
            "feature_request": (
                "Thank you for the suggestion! I've noted your feature request. "
                "Our product team reviews all customer suggestions."
            ),
            "partnership_inquiry": (
                "Thank you for your interest in partnering with us! "
                "Let me connect you with the right team."
            )
        }
    
    @classmethod
    def get_agent_capabilities(cls) -> Dict[str, Any]:
        """
        Get information about what this agent can handle.
        
        Returns:
            Dictionary describing agent capabilities.
        """
        return {
            "agent_type": cls.AGENT_TYPE,
            "description": "General customer service agent for non-specialized inquiries",
            "handles": [
                "Product information requests",
                "Feature questions and guidance",
                "Policy and terms inquiries",
                "Customer feedback and suggestions",
                "Feature requests",
                "Partnership inquiries",
                "Account profile questions",
                "Routing misdirected tickets"
            ],
            "inquiry_types": cls.INQUIRY_TYPES
        }
