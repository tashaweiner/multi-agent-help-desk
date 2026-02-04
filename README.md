# Multi-Agent Help Desk System

An AI-powered help desk system with specialized agents for billing, technical, and general customer support. Features **agent collaboration** through shared memory and **dynamic handoffs** between specialists. Built with LangChain, LangGraph, and AWS Bedrock.

## Architecture Overview

```mermaid
flowchart TB
    subgraph cli [CLI Interface]
        user[User Input]
        display[Response Display]
    end
    
    subgraph agents [Agent Layer]
        router[Agent Router]
        billing[Billing Agent]
        technical[Technical Agent]
        general[General Agent]
    end
    
    subgraph collaboration [Agent Collaboration]
        transfer[Transfer Tool]
        notes[Internal Notes]
        history[Ticket History]
    end
    
    subgraph storage [Shared Memory]
        postgres[(PostgreSQL)]
    end
    
    user --> router
    router --> billing
    router --> technical
    router --> general
    billing <--> transfer
    technical <--> transfer
    general <--> transfer
    transfer --> router
    billing --> postgres
    technical --> postgres
    general --> postgres
    postgres --> history
    postgres --> notes
    display --> user
```

## Key Features

- **Automatic Routing**: Tickets are auto-categorized based on message content
- **Agent Handoffs**: Agents can transfer tickets to specialists mid-conversation
- **Shared Memory**: All agents access the same PostgreSQL database for context
- **Internal Notes**: Agents can leave notes for other agents to see
- **Customer History**: Agents can view all past tickets for a customer

## Project Structure

```
help_desk_system/
├── main.py                 # CLI entry point (interactive chat)
├── requirements.txt        # Dependencies
├── .env.example           # Environment template
├── src/
│   ├── __init__.py
│   ├── config.py          # AWS Bedrock + DB config
│   ├── database.py        # PostgreSQL connection + models
│   ├── models.py          # Pydantic schemas
│   ├── prompts.py         # System prompts for each agent type
│   ├── tools.py           # LangChain tools (includes transfer_to_agent)
│   └── agents/
│       ├── __init__.py
│       ├── base.py        # Base agent factory
│       ├── router.py      # Routes requests to correct agent
│       ├── billing.py     # Billing-specific agent
│       ├── technical.py   # Technical support agent
│       └── general.py     # General customer service agent
```

## Database Schema

The system uses PostgreSQL with two tables for shared memory across agents.

### Entity Relationship Diagram

```mermaid
erDiagram
    tickets ||--o{ messages : contains
    
    tickets {
        int id PK
        string category
        string status
        string customer_name
        string subject
        timestamp created_at
        timestamp updated_at
    }
    
    messages {
        int id PK
        int ticket_id FK
        string role
        string agent_type
        text content
        timestamp created_at
    }
```

### tickets table

| Column        | Type               | Description                                 |
| ------------- | ------------------ | ------------------------------------------- |
| id            | SERIAL PRIMARY KEY | Unique ticket identifier                    |
| category      | VARCHAR(20)        | `billing`, `technical`, or `general`        |
| status        | VARCHAR(20)        | `open`, `in_progress`, `resolved`, `closed` |
| customer_name | VARCHAR(100)       | Customer's name                             |
| subject       | VARCHAR(255)       | Brief description of the issue              |
| created_at    | TIMESTAMP          | When ticket was created                     |
| updated_at    | TIMESTAMP          | Last update time                            |

### messages table

| Column     | Type               | Description                                       |
| ---------- | ------------------ | ------------------------------------------------- |
| id         | SERIAL PRIMARY KEY | Unique message identifier                         |
| ticket_id  | INTEGER FK         | References tickets.id                             |
| role       | VARCHAR(20)        | `user` or `assistant`                             |
| agent_type | VARCHAR(20)        | Which agent responded (billing/technical/general) |
| content    | TEXT               | The message content                               |
| created_at | TIMESTAMP          | When message was sent                             |

## Installation

### Prerequisites

- Python 3.10+
- PostgreSQL 13+
- AWS Account with Bedrock access

### 1. Clone the Repository

```bash
git clone <repository-url>
cd help_desk_system
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up PostgreSQL Database

Create a new database for the help desk system:

```sql
CREATE DATABASE help_desk;
```

### 5. Configure Environment Variables

Copy the example environment file and update with your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# AWS Bedrock Configuration
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_REGION=us-east-1

# Model Configuration
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0

# PostgreSQL Database Configuration
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=help_desk
DATABASE_USER=postgres
DATABASE_PASSWORD=your_password_here
```

### 6. Run the Application

```bash
python main.py
```

## Usage

The system provides an interactive CLI chat interface:

```
============================================================
       Multi-Agent Help Desk System
============================================================
Type 'quit' or 'exit' to end the conversation
Type 'new' to start a new ticket
Type 'history' to see conversation history
============================================================

--- Create New Ticket ---

Your name: John

How can we help you today?
> My credit card payment failed

[Routing to billing support...]
[Ticket #1 created]

Agent (billing): I can help you with that payment issue...

You: Actually, I think the website is broken - I get an error when clicking pay

[Thinking...]

[Transferring to technical support...]

Agent (technical): I understand you're seeing an error on the payment page. 
Let me help troubleshoot this...
```

### Commands

| Command | Description |
|---------|-------------|
| `quit` or `exit` | End the conversation |
| `new` | Start a new ticket |
| `history` | View conversation history |

## Agent Collaboration

Agents collaborate through:

1. **Dynamic Transfers**: When an agent recognizes an issue is outside their expertise, they use `transfer_to_agent` to hand off to a specialist
2. **Shared Memory**: All agents read/write to the same PostgreSQL database
3. **Internal Notes**: Agents can leave notes using `add_internal_note` for other agents to see
4. **Customer History**: Any agent can view all past tickets for a customer using `get_customer_tickets`

### Example Transfer Flow

```
User → "Payment failed" → Billing Agent
User → "Website shows error" → Billing Agent detects technical issue
Billing Agent → transfer_to_agent(ticket_id, "technical", "Website error on payment page")
System → Updates ticket category, notifies user
Technical Agent → Takes over conversation with full context
```

## pgAdmin 4 Connection

To connect with pgAdmin 4 for visual database management:

1. Open pgAdmin 4
2. Right-click on "Servers" → "Create" → "Server"
3. **General tab:**
   - Name: `Help Desk DB` (or any name you prefer)
4. **Connection tab:**
   - Host: `localhost` (or your database host)
   - Port: `5432`
   - Maintenance database: `help_desk`
   - Username: `postgres` (or your database user)
   - Password: Your database password
5. Click "Save"

You can now browse the `tickets` and `messages` tables under:
`Servers > Help Desk DB > Databases > help_desk > Schemas > public > Tables`

## Agent Types

### Billing Agent
Handles payment and subscription issues including:
- Payment inquiries
- Subscription management
- Refund requests
- Invoice discrepancies

### Technical Agent
Handles technical support including:
- Troubleshooting
- Software configuration
- System diagnostics
- Step-by-step solutions

### General Agent
Handles general customer service including:
- General inquiries
- Product information
- Account questions
- Feedback processing

## Available Agent Tools

| Tool | Description |
|------|-------------|
| `get_ticket_history(ticket_id)` | Retrieve full conversation history for context |
| `update_ticket_status(ticket_id, status)` | Update ticket status (open/in_progress/resolved/closed) |
| `get_customer_tickets(customer_name)` | View all tickets for a customer |
| `search_tickets(keyword, status, category)` | Search tickets with filters |
| `add_internal_note(ticket_id, note)` | Leave notes for other agents |
| `escalate_ticket(ticket_id, reason)` | Escalate to supervisor |
| `transfer_to_agent(ticket_id, target_agent, reason)` | Hand off to another specialist |

## License

This project is part of Qwasar SV curriculum.

---

<span><i>Made at <a href='https://qwasar.io'>Qwasar SV -- Software Engineering School</a></i></span>
<span><img alt='Qwasar SV -- Software Engineering School Logo' src='https://storage.googleapis.com/qwasar-public/qwasar-logo_50x50.png' width='20px' /></span>



