"""
Billing-specific agent for handling payment and subscription issues.

The BillingAgent handles all billing-related inquiries including:
- Payment issues (failed payments, refunds, charges)
- Subscription management (upgrades, downgrades, cancellations)
- Invoice questions and discrepancies
- Pricing inquiries
"""

from typing import Optional, List, Dict, Any
from src.agents.base import AgentFactory, get_agent_response


class BillingAgent:
    """
    Specialized agent for billing support.
    
    Handles payment inquiries, subscription management, refund requests,
    pricing questions, and invoice-related issues.
    """
    
    AGENT_TYPE = "billing"
    
    # Common billing issue types for categorization
    ISSUE_TYPES = [
        "payment_failed",
        "refund_request",
        "subscription_change",
        "invoice_inquiry",
        "pricing_question",
        "charge_dispute",
        "account_balance",
        "payment_method",
        "promo_code",
        "other"
    ]
    
    @classmethod
    def get_response(
        cls,
        ticket_id: int,
        message: str,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """
        Get a response from the billing agent.
        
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
    def categorize_issue(cls, message: str) -> str:
        """
        Categorize the billing issue type based on message content.
        
        Args:
            message: The customer's message.
        
        Returns:
            The issue type category.
        """
        message_lower = message.lower()
        
        # Check for specific issue types
        if any(word in message_lower for word in ["refund", "money back", "return"]):
            return "refund_request"
        elif any(word in message_lower for word in ["failed", "declined", "rejected", "not go through"]):
            return "payment_failed"
        elif any(word in message_lower for word in ["upgrade", "downgrade", "cancel", "change plan"]):
            return "subscription_change"
        elif any(word in message_lower for word in ["invoice", "receipt", "statement"]):
            return "invoice_inquiry"
        elif any(word in message_lower for word in ["price", "cost", "how much"]):
            return "pricing_question"
        elif any(word in message_lower for word in ["wrong charge", "dispute", "unauthorized"]):
            return "charge_dispute"
        elif any(word in message_lower for word in ["balance", "owe", "credit"]):
            return "account_balance"
        elif any(word in message_lower for word in ["card", "payment method", "update payment"]):
            return "payment_method"
        elif any(word in message_lower for word in ["promo", "coupon", "discount"]):
            return "promo_code"
        
        return "other"
    
    @classmethod
    def get_issue_guidance(cls, issue_type: str) -> str:
        """
        Get guidance for handling a specific billing issue type.
        
        Args:
            issue_type: The type of billing issue.
        
        Returns:
            Guidance text for the agent.
        """
        guidance = {
            "payment_failed": (
                "Verify the payment method on file, check for common issues "
                "(expired card, insufficient funds, wrong billing address), "
                "and offer to help retry the payment."
            ),
            "refund_request": (
                "Review the refund policy, verify eligibility, and process "
                "the refund if applicable. Set expectations for processing time."
            ),
            "subscription_change": (
                "Explain the available plans and any proration that applies. "
                "Confirm the customer understands the billing impact."
            ),
            "invoice_inquiry": (
                "Locate the specific invoice and provide a detailed breakdown "
                "of charges. Offer to send a copy if needed."
            ),
            "pricing_question": (
                "Clearly explain current pricing tiers, what's included in each, "
                "and any current promotions available."
            ),
            "charge_dispute": (
                "Take the customer's concern seriously, investigate the charge, "
                "and escalate to fraud prevention if necessary."
            ),
            "account_balance": (
                "Provide a clear summary of the current balance, any pending "
                "charges, and payment due dates."
            ),
            "payment_method": (
                "Guide the customer through updating their payment method "
                "securely. Never request full card numbers."
            ),
            "promo_code": (
                "Verify promo code validity and eligibility. Apply if valid "
                "or explain why it cannot be applied."
            ),
        }
        
        return guidance.get(issue_type, "Listen carefully and address the customer's specific concern.")
    
    @classmethod
    def get_agent_capabilities(cls) -> Dict[str, Any]:
        """
        Get information about what this agent can handle.
        
        Returns:
            Dictionary describing agent capabilities.
        """
        return {
            "agent_type": cls.AGENT_TYPE,
            "description": "Specialized agent for billing and payment support",
            "handles": [
                "Payment processing issues",
                "Subscription management",
                "Refund requests",
                "Invoice questions",
                "Pricing inquiries",
                "Account balance questions"
            ],
            "issue_types": cls.ISSUE_TYPES
        }
