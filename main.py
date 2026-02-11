"""
Multi-Agent Help Desk System - Interactive CLI

Command-line interface for interacting with the help desk agents.
"""

import sys
from datetime import datetime
from sqlalchemy.orm import Session

from src.database import init_db, get_db, Ticket, Message
from src.agents.router import AgentRouter


def print_header():
    """Print the welcome header."""
    print("\n" + "=" * 60)
    print("       Multi-Agent Help Desk System")
    print("=" * 60)
    print("Type 'quit' or 'exit' to end the conversation")
    print("Type 'new' to start a new ticket")
    print("Type 'history' to see conversation history")
    print("=" * 60 + "\n")


def create_ticket(db: Session) -> Ticket:
    """Create a new support ticket through CLI prompts."""
    print("\n--- Create New Ticket ---\n")
    
    # Get customer name
    while True:
        customer_name = input("Your name: ").strip()
        if customer_name:
            break
        print("Name cannot be empty.")
    
    # Get the issue description
    print("\nHow can we help you today?")
    while True:
        initial_message = input("> ").strip()
        if initial_message:
            break
        print("Please describe your issue.")
    
    # Use first line or truncated message as subject
    subject = initial_message[:100] if len(initial_message) <= 100 else initial_message[:97] + "..."
    
    # Auto-detect category based on message content
    category = AgentRouter.auto_categorize(subject, initial_message)
    print(f"\n[Routing to {category} support...]")
    
    # Create ticket in database
    ticket = Ticket(
        category=category,
        status="open",
        customer_name=customer_name,
        subject=subject,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    
    # Save initial message
    message = Message(
        ticket_id=ticket.id,
        role="user",
        agent_type=None,
        content=initial_message,
    )
    db.add(message)
    db.commit()
    
    print(f"[Ticket #{ticket.id} created]\n")
    
    return ticket, initial_message


def show_history(db: Session, ticket_id: int):
    """Display conversation history for a ticket."""
    messages = db.query(Message).filter(
        Message.ticket_id == ticket_id
    ).order_by(Message.created_at).all()
    
    print("\n--- Conversation History ---\n")
    for msg in messages:
        role_label = "You" if msg.role == "user" else f"Agent ({msg.agent_type})"
        print(f"{role_label}: {msg.content}\n")
    print("--- End of History ---\n")


def get_customer_context(db: Session, customer_name: str, current_ticket_id: int) -> str:
    """
    Fetch past tickets and notes for a customer to provide context to the agent.
    
    Returns a formatted string with customer history, or empty string if no history.
    """
    # Find all tickets for this customer (excluding current ticket)
    past_tickets = db.query(Ticket).filter(
        Ticket.customer_name.ilike(f"%{customer_name}%"),
        Ticket.id != current_ticket_id
    ).order_by(Ticket.created_at.desc()).limit(5).all()
    
    if not past_tickets:
        return ""
    
    context = "\n[CUSTOMER HISTORY - This customer has contacted us before]\n"
    context += "=" * 50 + "\n"
    
    for ticket in past_tickets:
        context += f"\nTicket #{ticket.id} ({ticket.category}) - {ticket.status.upper()}\n"
        context += f"Subject: {ticket.subject}\n"
        context += f"Date: {ticket.created_at.strftime('%Y-%m-%d')}\n"
        
        # Get messages for this ticket, especially internal notes
        messages = db.query(Message).filter(
            Message.ticket_id == ticket.id
        ).order_by(Message.created_at).all()
        
        # Show internal notes and a summary
        notes = [m for m in messages if m.agent_type == "internal" or "[INTERNAL NOTE]" in m.content]
        if notes:
            context += "Internal Notes:\n"
            for note in notes:
                context += f"  - {note.content}\n"
        
        # Show which agents handled it
        agent_types = set(m.agent_type for m in messages if m.agent_type and m.agent_type not in ["internal", "system"])
        if agent_types:
            context += f"Handled by: {', '.join(agent_types)}\n"
    
    context += "=" * 50 + "\n"
    context += "Use this context to provide personalized, informed support.\n\n"
    
    return context


def check_for_transfer(response_text: str) -> tuple:
    """
    Check if the agent response contains a transfer signal.
    
    Returns:
        Tuple of (was_transferred, new_agent_type, clean_response)
    """
    if response_text.startswith("TRANSFER_SUCCESS|"):
        parts = response_text.split("|", 2)
        if len(parts) >= 3:
            new_agent = parts[1]
            clean_response = parts[2]
            return True, new_agent, clean_response
    return False, None, response_text


def get_agent_response_and_save(
    db: Session,
    ticket: Ticket,
    user_message: str,
    conversation_history: list,
    include_customer_context: bool = True
) -> tuple:
    """Get response from agent and save to database."""
    # Build message with customer context if this is the first message
    message_with_context = user_message
    
    if include_customer_context and len(conversation_history) == 0:
        # First message - inject customer history
        customer_context = get_customer_context(db, ticket.customer_name, ticket.id)
        if customer_context:
            message_with_context = customer_context + user_message
    
    # Get agent response
    agent_type, response_text = AgentRouter.get_response(
        category=ticket.category,
        ticket_id=ticket.id,
        message=message_with_context,
        conversation_history=conversation_history
    )
    
    # Check if a transfer occurred
    was_transferred, new_agent, clean_response = check_for_transfer(response_text)
    
    if was_transferred:
        # Refresh ticket from database to get updated category
        db.refresh(ticket)
        agent_type = new_agent
        response_text = clean_response
    
    # Save agent response to database
    agent_message = Message(
        ticket_id=ticket.id,
        role="assistant",
        agent_type=agent_type,
        content=response_text,
    )
    db.add(agent_message)
    
    # Update ticket status
    if ticket.status == "open":
        ticket.status = "in_progress"
    
    db.commit()
    
    return agent_type, response_text, was_transferred


def chat_loop(db: Session, ticket: Ticket, initial_message: str):
    """Main chat loop for a ticket."""
    conversation_history = []
    current_agent = ticket.category
    
    # Get initial response
    agent_type, response, was_transferred = get_agent_response_and_save(
        db, ticket, initial_message, conversation_history
    )
    
    if was_transferred:
        print(f"\n[Transferring to {agent_type} support...]\n")
        current_agent = agent_type
    
    print(f"Agent ({current_agent}): {response}\n")
    
    # Add to history
    conversation_history.append({"role": "user", "content": initial_message})
    conversation_history.append({"role": "assistant", "content": response})
    
    # Continue conversation
    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye!")
            sys.exit(0)
        
        if not user_input:
            continue
        
        # Check for commands
        if user_input.lower() in ["quit", "exit"]:
            print("\nThank you for contacting support. Goodbye!")
            sys.exit(0)
        
        if user_input.lower() == "new":
            return "new"
        
        if user_input.lower() == "history":
            show_history(db, ticket.id)
            continue
        
        # Save user message
        user_msg = Message(
            ticket_id=ticket.id,
            role="user",
            agent_type=None,
            content=user_input,
        )
        db.add(user_msg)
        db.commit()
        
        # Get agent response
        print("\n[Thinking...]\n")
        agent_type, response, was_transferred = get_agent_response_and_save(
            db, ticket, user_input, conversation_history
        )
        
        if was_transferred:
            print(f"[Transferring to {agent_type} support...]\n")
            current_agent = agent_type
            
            # Get a follow-up response from the new agent with customer context
            customer_context = get_customer_context(db, ticket.customer_name, ticket.id)
            if customer_context:
                # New agent gets context + summary of current issue
                transfer_context = customer_context + f"[TRANSFER NOTE] Customer was just transferred from another agent. Their current issue: {user_input}"
                _, followup_response = AgentRouter.get_response(
                    category=ticket.category,
                    ticket_id=ticket.id,
                    message=transfer_context,
                    conversation_history=conversation_history
                )
                # Check if followup also triggered transfer (avoid loops)
                _, _, followup_text = check_for_transfer(followup_response)
                response = followup_text
                
                # Save the new agent's response
                followup_msg = Message(
                    ticket_id=ticket.id,
                    role="assistant",
                    agent_type=agent_type,
                    content=response,
                )
                db.add(followup_msg)
                db.commit()
        
        print(f"Agent ({current_agent}): {response}\n")
        
        # Update history
        conversation_history.append({"role": "user", "content": user_input})
        conversation_history.append({"role": "assistant", "content": response})


def main():
    """Main entry point for the CLI."""
    # Initialize database
    print("Initializing database...")
    init_db()
    
    # Get database session
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        print_header()
        
        while True:
            # Create a new ticket
            ticket, initial_message = create_ticket(db)
            
            # Start chat loop
            result = chat_loop(db, ticket, initial_message)
            
            if result == "new":
                print("\n" + "-" * 40)
                continue
            else:
                break
    
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
