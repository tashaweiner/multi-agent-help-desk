"""
Pydantic models for request/response schemas.
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field


class TicketCategory(str, Enum):
    """Ticket category types."""
    BILLING = "billing"
    TECHNICAL = "technical"
    GENERAL = "general"


class TicketStatus(str, Enum):
    """Ticket status types."""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class MessageRole(str, Enum):
    """Message role types."""
    USER = "user"
    ASSISTANT = "assistant"


# Request Models
class TicketCreate(BaseModel):
    """Request model for creating a new ticket."""
    customer_name: str = Field(..., min_length=1, max_length=100)
    subject: str = Field(..., min_length=1, max_length=255)
    category: TicketCategory
    initial_message: str = Field(..., min_length=1)


class MessageCreate(BaseModel):
    """Request model for sending a message."""
    content: str = Field(..., min_length=1)


class TicketUpdate(BaseModel):
    """Request model for updating a ticket."""
    status: Optional[TicketStatus] = None
    category: Optional[TicketCategory] = None


# Response Models
class MessageResponse(BaseModel):
    """Response model for a message."""
    id: int
    ticket_id: int
    role: MessageRole
    agent_type: Optional[str] = None
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class TicketResponse(BaseModel):
    """Response model for a ticket."""
    id: int
    category: TicketCategory
    status: TicketStatus
    customer_name: str
    subject: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TicketDetailResponse(TicketResponse):
    """Response model for a ticket with message history."""
    messages: List[MessageResponse] = []


class AgentResponse(BaseModel):
    """Response model for agent reply."""
    message: MessageResponse
    agent_type: str
