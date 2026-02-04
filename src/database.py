"""
PostgreSQL database connection and SQLAlchemy models.
"""

from datetime import datetime
from typing import Generator
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship

from src.config import settings

# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


class Ticket(Base):
    """
    Ticket model representing a support ticket.
    
    Attributes:
        id: Unique ticket identifier
        category: Type of ticket (billing, technical, general)
        status: Current status (open, in_progress, resolved, closed)
        customer_name: Name of the customer
        subject: Brief description of the issue
        created_at: When the ticket was created
        updated_at: Last update timestamp
    """
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(20), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="open", index=True)
    customer_name = Column(String(100), nullable=False)
    subject = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationship to messages
    messages = relationship("Message", back_populates="ticket", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Ticket(id={self.id}, subject='{self.subject}', status='{self.status}')>"


class Message(Base):
    """
    Message model representing a message in a ticket conversation.
    
    Attributes:
        id: Unique message identifier
        ticket_id: Foreign key to the parent ticket
        role: Who sent the message (user or assistant)
        agent_type: Which agent responded (billing, technical, general)
        content: The message content
        created_at: When the message was sent
    """
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    agent_type = Column(String(20), nullable=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationship to ticket
    ticket = relationship("Ticket", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, ticket_id={self.ticket_id}, role='{self.role}')>"


def init_db() -> None:
    """
    Initialize the database by creating all tables.
    
    This should be called on application startup.
    """
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency that provides a database session.
    
    Yields:
        SQLAlchemy Session instance
        
    Usage:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def drop_db() -> None:
    """
    Drop all database tables.
    
    WARNING: This will delete all data. Use only for testing/development.
    """
    Base.metadata.drop_all(bind=engine)
