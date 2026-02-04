"""
LangChain tools for ticket operations.

These tools provide agents with the ability to:
- Retrieve ticket history and context
- Update ticket status
- Search customer tickets
- Escalate tickets when needed
- Add internal notes

All tools handle database operations with proper error handling
and return formatted strings suitable for LLM consumption.
"""

from typing import List, Optional
from datetime import datetime
from langchain_core.tools import tool
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from src.database import get_db, Ticket, Message
from src.models import TicketStatus


def _get_db_session() -> Session:
    """
    Get a database session safely.
    
    Returns:
        A SQLAlchemy Session instance.
    """
    return next(get_db())


@tool
def get_ticket_history(ticket_id: int) -> str:
    """
    Fetch the complete conversation history for a specific ticket.
    Use this tool to understand the context of a customer's issue,
    review previous interactions, and see what has already been discussed.
    
    Args:
        ticket_id: The unique ID of the ticket to retrieve history for.
    
    Returns:
        A formatted string containing:
        - Ticket details (subject, customer, category, status)
        - Complete chronological message history
        - Timestamps for all interactions
    """
    db = _get_db_session()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return f"Error: Ticket #{ticket_id} not found in the system."
        
        messages = db.query(Message).filter(
            Message.ticket_id == ticket_id
        ).order_by(Message.created_at).all()
        
        # Build comprehensive ticket summary
        history = "=" * 50 + "\n"
        history += f"TICKET #{ticket.id}: {ticket.subject}\n"
        history += "=" * 50 + "\n"
        history += f"Customer: {ticket.customer_name}\n"
        history += f"Category: {ticket.category.upper()}\n"
        history += f"Status: {ticket.status}\n"
        history += f"Created: {ticket.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
        history += f"Last Updated: {ticket.updated_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
        history += "\n" + "-" * 50 + "\n"
        history += "MESSAGE HISTORY\n"
        history += "-" * 50 + "\n"
        
        if not messages:
            history += "\nNo messages in this ticket yet.\n"
        else:
            for i, msg in enumerate(messages, 1):
                role = "CUSTOMER" if msg.role == "user" else f"AGENT ({msg.agent_type or 'unknown'})"
                timestamp = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
                history += f"\n[{i}] {timestamp} - {role}:\n"
                history += f"{msg.content}\n"
        
        history += "\n" + "=" * 50
        return history
    
    except SQLAlchemyError as e:
        return f"Database error while retrieving ticket history: {str(e)}"
    except Exception as e:
        return f"Unexpected error retrieving ticket history: {str(e)}"
    finally:
        db.close()


@tool
def update_ticket_status(ticket_id: int, status: str) -> str:
    """
    Update the status of a support ticket.
    Use this tool when:
    - Starting work on a ticket (set to 'in_progress')
    - Resolving a customer issue (set to 'resolved')
    - Closing a completed ticket (set to 'closed')
    - Reopening a ticket (set to 'open')
    
    Args:
        ticket_id: The unique ID of the ticket to update.
        status: The new status. Must be one of:
            - 'open': Ticket is waiting for attention
            - 'in_progress': Actively being worked on
            - 'resolved': Issue has been addressed
            - 'closed': Ticket is complete and closed
    
    Returns:
        A confirmation message with the old and new status, or an error message.
    """
    valid_statuses = ["open", "in_progress", "resolved", "closed"]
    status_lower = status.lower().strip()
    
    if status_lower not in valid_statuses:
        return (
            f"Invalid status '{status}'. "
            f"Valid options are: {', '.join(valid_statuses)}"
        )
    
    db = _get_db_session()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return f"Error: Ticket #{ticket_id} not found in the system."
        
        old_status = ticket.status
        
        # Check if status is actually changing
        if old_status == status_lower:
            return f"Ticket #{ticket_id} is already set to '{status_lower}'. No change needed."
        
        ticket.status = status_lower
        ticket.updated_at = datetime.utcnow()
        db.commit()
        
        return (
            f"Successfully updated Ticket #{ticket_id} status: "
            f"'{old_status}' → '{status_lower}'"
        )
    
    except SQLAlchemyError as e:
        db.rollback()
        return f"Database error while updating ticket status: {str(e)}"
    except Exception as e:
        db.rollback()
        return f"Unexpected error updating ticket status: {str(e)}"
    finally:
        db.close()


@tool
def get_customer_tickets(customer_name: str) -> str:
    """
    Retrieve all support tickets associated with a specific customer.
    Use this tool to:
    - View a customer's ticket history
    - Identify patterns in customer issues
    - Reference related tickets for context
    
    The search is case-insensitive and matches partial names.
    
    Args:
        customer_name: The name of the customer to search for.
            Partial matches are supported (e.g., "John" matches "John Smith").
    
    Returns:
        A formatted list of all tickets for the customer, including:
        - Ticket ID, subject, category, and status
        - Creation date for each ticket
        - Total count of tickets found
    """
    if not customer_name or not customer_name.strip():
        return "Error: Please provide a customer name to search for."
    
    db = _get_db_session()
    try:
        tickets = db.query(Ticket).filter(
            Ticket.customer_name.ilike(f"%{customer_name.strip()}%")
        ).order_by(Ticket.created_at.desc()).all()
        
        if not tickets:
            return f"No tickets found for customer matching '{customer_name}'."
        
        result = "=" * 50 + "\n"
        result += f"TICKETS FOR CUSTOMER: '{customer_name}'\n"
        result += f"Total Found: {len(tickets)}\n"
        result += "=" * 50 + "\n\n"
        
        for ticket in tickets:
            status_emoji = {
                "open": "[OPEN]",
                "in_progress": "[IN PROGRESS]",
                "resolved": "[RESOLVED]",
                "closed": "[CLOSED]"
            }.get(ticket.status, f"[{ticket.status.upper()}]")
            
            result += f"Ticket #{ticket.id} {status_emoji}\n"
            result += f"  Subject: {ticket.subject}\n"
            result += f"  Category: {ticket.category}\n"
            result += f"  Customer: {ticket.customer_name}\n"
            result += f"  Created: {ticket.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
            result += f"  Updated: {ticket.updated_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
            result += "\n"
        
        return result
    
    except SQLAlchemyError as e:
        return f"Database error while searching for customer tickets: {str(e)}"
    except Exception as e:
        return f"Unexpected error searching for customer tickets: {str(e)}"
    finally:
        db.close()


@tool
def search_tickets(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 10
) -> str:
    """
    Search for tickets using various filters.
    Use this tool to find tickets based on keywords, status, or category.
    
    Args:
        keyword: Optional search term to match in ticket subject.
        status: Optional status filter (open, in_progress, resolved, closed).
        category: Optional category filter (billing, technical, general).
        limit: Maximum number of tickets to return (default: 10, max: 50).
    
    Returns:
        A formatted list of matching tickets with their details.
    """
    db = _get_db_session()
    try:
        query = db.query(Ticket)
        filters_applied = []
        
        # Apply keyword filter
        if keyword and keyword.strip():
            query = query.filter(Ticket.subject.ilike(f"%{keyword.strip()}%"))
            filters_applied.append(f"keyword='{keyword}'")
        
        # Apply status filter
        if status:
            valid_statuses = ["open", "in_progress", "resolved", "closed"]
            status_lower = status.lower().strip()
            if status_lower in valid_statuses:
                query = query.filter(Ticket.status == status_lower)
                filters_applied.append(f"status='{status_lower}'")
            else:
                return f"Invalid status filter. Must be one of: {', '.join(valid_statuses)}"
        
        # Apply category filter
        if category:
            valid_categories = ["billing", "technical", "general"]
            category_lower = category.lower().strip()
            if category_lower in valid_categories:
                query = query.filter(Ticket.category == category_lower)
                filters_applied.append(f"category='{category_lower}'")
            else:
                return f"Invalid category filter. Must be one of: {', '.join(valid_categories)}"
        
        # Apply limit (max 50)
        actual_limit = min(max(1, limit), 50)
        
        tickets = query.order_by(Ticket.updated_at.desc()).limit(actual_limit).all()
        
        if not tickets:
            filter_desc = ", ".join(filters_applied) if filters_applied else "no filters"
            return f"No tickets found matching criteria: {filter_desc}"
        
        result = "=" * 50 + "\n"
        result += "TICKET SEARCH RESULTS\n"
        if filters_applied:
            result += f"Filters: {', '.join(filters_applied)}\n"
        result += f"Showing: {len(tickets)} ticket(s)\n"
        result += "=" * 50 + "\n\n"
        
        for ticket in tickets:
            status_indicator = f"[{ticket.status.upper()}]"
            result += f"#{ticket.id} {status_indicator} - {ticket.subject}\n"
            result += f"  Customer: {ticket.customer_name}\n"
            result += f"  Category: {ticket.category} | Updated: {ticket.updated_at.strftime('%Y-%m-%d %H:%M')}\n\n"
        
        return result
    
    except SQLAlchemyError as e:
        return f"Database error during ticket search: {str(e)}"
    except Exception as e:
        return f"Unexpected error during ticket search: {str(e)}"
    finally:
        db.close()


@tool
def escalate_ticket(ticket_id: int, reason: str) -> str:
    """
    Escalate a ticket by updating its status and adding an escalation note.
    Use this tool when a ticket requires attention from a higher-tier agent
    or human supervisor due to complexity, customer request, or policy.
    
    Args:
        ticket_id: The unique ID of the ticket to escalate.
        reason: The reason for escalation (will be recorded in the ticket).
    
    Returns:
        Confirmation of the escalation with the recorded reason.
    """
    if not reason or not reason.strip():
        return "Error: An escalation reason is required."
    
    db = _get_db_session()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return f"Error: Ticket #{ticket_id} not found in the system."
        
        # Update ticket status to in_progress (indicating escalation)
        old_status = ticket.status
        ticket.status = "in_progress"
        ticket.updated_at = datetime.utcnow()
        
        # Add escalation message to the ticket
        escalation_message = Message(
            ticket_id=ticket_id,
            role="assistant",
            agent_type="system",
            content=f"[ESCALATION] This ticket has been escalated.\nReason: {reason.strip()}\nPrevious status: {old_status}",
            created_at=datetime.utcnow()
        )
        db.add(escalation_message)
        db.commit()
        
        return (
            f"Ticket #{ticket_id} has been escalated successfully.\n"
            f"Reason recorded: {reason.strip()}\n"
            f"Status updated: '{old_status}' → 'in_progress'\n"
            f"A supervisor will review this ticket."
        )
    
    except SQLAlchemyError as e:
        db.rollback()
        return f"Database error during escalation: {str(e)}"
    except Exception as e:
        db.rollback()
        return f"Unexpected error during escalation: {str(e)}"
    finally:
        db.close()


@tool
def transfer_to_agent(ticket_id: int, target_agent: str, reason: str) -> str:
    """
    Transfer this ticket to a different specialized agent.
    Use this tool when you realize the customer's issue falls outside your expertise
    and would be better handled by another agent type.
    
    For example:
    - Billing agent should transfer technical issues to the technical agent
    - Technical agent should transfer payment issues to the billing agent
    - Any agent can transfer general inquiries to the general agent
    
    Args:
        ticket_id: The unique ID of the ticket to transfer.
        target_agent: The agent type to transfer to. Must be one of:
            - 'billing': For payment, subscription, and invoice issues
            - 'technical': For bugs, errors, and technical problems
            - 'general': For general inquiries and other questions
        reason: A brief explanation of why you're transferring this ticket.
    
    Returns:
        A confirmation message indicating the transfer was successful.
        The system will automatically switch to the new agent.
    """
    valid_agents = ["billing", "technical", "general"]
    target_lower = target_agent.lower().strip()
    
    if target_lower not in valid_agents:
        return (
            f"Invalid target agent '{target_agent}'. "
            f"Valid options are: {', '.join(valid_agents)}"
        )
    
    if not reason or not reason.strip():
        return "Error: A transfer reason is required to help the receiving agent."
    
    db = _get_db_session()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return f"Error: Ticket #{ticket_id} not found in the system."
        
        old_category = ticket.category
        
        # Don't transfer to the same agent type
        if old_category == target_lower:
            return f"Ticket #{ticket_id} is already assigned to {target_lower} support. No transfer needed."
        
        # Update the ticket category
        ticket.category = target_lower
        ticket.updated_at = datetime.utcnow()
        
        # Add a transfer message to the conversation
        transfer_message = Message(
            ticket_id=ticket_id,
            role="assistant",
            agent_type="system",
            content=f"[TRANSFER] Ticket transferred from {old_category} to {target_lower} support.\nReason: {reason.strip()}",
            created_at=datetime.utcnow()
        )
        db.add(transfer_message)
        db.commit()
        
        return (
            f"TRANSFER_SUCCESS|{target_lower}|"
            f"Ticket #{ticket_id} has been transferred from {old_category} to {target_lower} support. "
            f"Reason: {reason.strip()}"
        )
    
    except SQLAlchemyError as e:
        db.rollback()
        return f"Database error during transfer: {str(e)}"
    except Exception as e:
        db.rollback()
        return f"Unexpected error during transfer: {str(e)}"
    finally:
        db.close()


@tool
def add_internal_note(ticket_id: int, note: str) -> str:
    """
    Add an internal note to a ticket for agent reference.
    Internal notes are visible to agents but marked separately from
    customer-facing messages. Use this to document:
    - Troubleshooting steps taken
    - Important observations
    - Context for other agents
    
    Args:
        ticket_id: The unique ID of the ticket to add a note to.
        note: The internal note content.
    
    Returns:
        Confirmation that the note was added successfully.
    """
    if not note or not note.strip():
        return "Error: Note content cannot be empty."
    
    db = _get_db_session()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return f"Error: Ticket #{ticket_id} not found in the system."
        
        # Add internal note as a message with special formatting
        internal_note = Message(
            ticket_id=ticket_id,
            role="assistant",
            agent_type="internal",
            content=f"[INTERNAL NOTE] {note.strip()}",
            created_at=datetime.utcnow()
        )
        db.add(internal_note)
        
        # Update ticket timestamp
        ticket.updated_at = datetime.utcnow()
        db.commit()
        
        return f"Internal note added to Ticket #{ticket_id} successfully."
    
    except SQLAlchemyError as e:
        db.rollback()
        return f"Database error while adding internal note: {str(e)}"
    except Exception as e:
        db.rollback()
        return f"Unexpected error adding internal note: {str(e)}"
    finally:
        db.close()


def get_all_tools() -> List:
    """
    Return all available tools for agents.
    
    Returns:
        A list of all LangChain tool functions that can be used by agents
        for ticket operations and customer support tasks.
    """
    return [
        get_ticket_history,
        update_ticket_status,
        get_customer_tickets,
        search_tickets,
        escalate_ticket,
        add_internal_note,
        transfer_to_agent,
    ]


def get_readonly_tools() -> List:
    """
    Return only read-only tools (no modifications to data).
    
    Useful for scenarios where agents should only have read access.
    
    Returns:
        A list of LangChain tools that only read data.
    """
    return [
        get_ticket_history,
        get_customer_tickets,
        search_tickets,
    ]


def get_tools_by_agent_type(agent_type: str) -> List:
    """
    Return tools appropriate for a specific agent type.
    
    Different agent types may have different tool requirements.
    
    Args:
        agent_type: The type of agent (billing, technical, general).
    
    Returns:
        A list of LangChain tools appropriate for the agent type.
    """
    # All agents get the core tools
    core_tools = [
        get_ticket_history,
        update_ticket_status,
        get_customer_tickets,
        search_tickets,
        add_internal_note,
    ]
    
    # All agents can escalate and transfer
    core_tools.append(escalate_ticket)
    core_tools.append(transfer_to_agent)
    
    return core_tools
