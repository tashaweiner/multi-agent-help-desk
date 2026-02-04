"""
Technical support agent for handling troubleshooting and technical issues.

The TechnicalAgent handles all technical-related inquiries including:
- Software bugs and errors
- Installation and configuration
- Troubleshooting and diagnostics
- Performance issues
- Login and access problems
"""

from typing import Optional, List, Dict, Any
from src.agents.base import AgentFactory, get_agent_response


class TechnicalAgent:
    """
    Specialized agent for technical support.
    
    Handles software issues, troubleshooting, installation help,
    configuration problems, and technical guidance.
    """
    
    AGENT_TYPE = "technical"
    
    # Common technical issue types for categorization
    ISSUE_TYPES = [
        "bug_report",
        "installation_issue",
        "configuration_issue",
        "login_problem",
        "performance_issue",
        "connectivity_issue",
        "error_message",
        "feature_help",
        "integration_issue",
        "other"
    ]
    
    # Severity levels for prioritization
    SEVERITY_LEVELS = ["low", "medium", "high", "critical"]
    
    @classmethod
    def get_response(
        cls,
        ticket_id: int,
        message: str,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """
        Get a response from the technical support agent.
        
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
        Categorize the technical issue type based on message content.
        
        Args:
            message: The customer's message.
        
        Returns:
            The issue type category.
        """
        message_lower = message.lower()
        
        # Check for specific issue types
        if any(word in message_lower for word in ["bug", "defect", "broken feature"]):
            return "bug_report"
        elif any(word in message_lower for word in ["install", "setup", "download"]):
            return "installation_issue"
        elif any(word in message_lower for word in ["config", "setting", "configure"]):
            return "configuration_issue"
        elif any(word in message_lower for word in ["login", "password", "sign in", "access denied", "locked out"]):
            return "login_problem"
        elif any(word in message_lower for word in ["slow", "performance", "lag", "freeze", "hang"]):
            return "performance_issue"
        elif any(word in message_lower for word in ["connect", "network", "offline", "timeout"]):
            return "connectivity_issue"
        elif any(word in message_lower for word in ["error", "exception", "failed", "crash"]):
            return "error_message"
        elif any(word in message_lower for word in ["how to", "how do i", "where is"]):
            return "feature_help"
        elif any(word in message_lower for word in ["api", "integration", "webhook", "sync"]):
            return "integration_issue"
        
        return "other"
    
    @classmethod
    def assess_severity(cls, message: str) -> str:
        """
        Assess the severity level of a technical issue.
        
        Args:
            message: The customer's message.
        
        Returns:
            The severity level.
        """
        message_lower = message.lower()
        
        # Critical indicators
        if any(word in message_lower for word in [
            "urgent", "critical", "emergency", "down", "outage",
            "all users", "entire system", "production", "data loss"
        ]):
            return "critical"
        
        # High severity indicators
        if any(word in message_lower for word in [
            "cannot work", "blocked", "cannot access", "security",
            "multiple users", "affecting team", "deadline"
        ]):
            return "high"
        
        # Low severity indicators
        if any(word in message_lower for word in [
            "minor", "cosmetic", "suggestion", "nice to have",
            "when you get a chance", "not urgent"
        ]):
            return "low"
        
        # Default to medium
        return "medium"
    
    @classmethod
    def get_troubleshooting_steps(cls, issue_type: str) -> List[str]:
        """
        Get common troubleshooting steps for an issue type.
        
        Args:
            issue_type: The type of technical issue.
        
        Returns:
            List of troubleshooting steps.
        """
        steps = {
            "login_problem": [
                "Verify the email/username is correct",
                "Try resetting the password",
                "Clear browser cache and cookies",
                "Try a different browser or incognito mode",
                "Check if the account is locked or disabled"
            ],
            "performance_issue": [
                "Check system requirements are met",
                "Close unnecessary applications",
                "Clear application cache",
                "Check network connection speed",
                "Try restarting the application"
            ],
            "connectivity_issue": [
                "Check internet connection",
                "Verify firewall settings",
                "Try a different network",
                "Check if the service status page shows issues",
                "Flush DNS cache"
            ],
            "installation_issue": [
                "Verify system meets minimum requirements",
                "Run installer as administrator",
                "Temporarily disable antivirus",
                "Check available disk space",
                "Download a fresh copy of the installer"
            ],
            "error_message": [
                "Note the exact error message and code",
                "Check when the error started occurring",
                "Identify steps to reproduce the error",
                "Check for recent changes (updates, new software)",
                "Search knowledge base for the error code"
            ]
        }
        
        return steps.get(issue_type, [
            "Gather detailed information about the issue",
            "Identify when the problem started",
            "Check for recent changes",
            "Attempt to reproduce the issue",
            "Review relevant logs or error messages"
        ])
    
    @classmethod
    def get_agent_capabilities(cls) -> Dict[str, Any]:
        """
        Get information about what this agent can handle.
        
        Returns:
            Dictionary describing agent capabilities.
        """
        return {
            "agent_type": cls.AGENT_TYPE,
            "description": "Specialized agent for technical support and troubleshooting",
            "handles": [
                "Bug reports and software errors",
                "Installation and setup assistance",
                "Configuration help",
                "Login and access issues",
                "Performance troubleshooting",
                "Integration support"
            ],
            "issue_types": cls.ISSUE_TYPES,
            "severity_levels": cls.SEVERITY_LEVELS
        }
