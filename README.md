# EstateFlow AI — Australian Real Estate CRM & Workflow Automation

An AI-assisted customer relationship management (CRM) and workflow automation prototype designed for Australian real estate agencies.

EstateFlow AI helps real estate agents organise buyer and seller enquiries, extract property requirements from customer messages, prioritise leads, match buyers with sample property listings, manage viewing requests, and schedule customer follow-ups.

The project combines Python, FastAPI, PostgreSQL, local AI, n8n, and Streamlit to demonstrate how AI and workflow automation can support everyday real estate operations.

> **Project status:** Local development prototype. Uses synthetic demonstration data and is not yet production-ready.

---

## 1. Project Overview

Real estate agencies receive enquiries through multiple channels, including websites, email, phone calls, and social media.

Managing these enquiries manually can create operational challenges:

- Customer information can become scattered across different systems.
- Agents may struggle to prioritise incoming enquiries.
- Buyer property requirements can be difficult to organise.
- Following up with potential customers requires consistent administration.
- Viewing appointments need to be coordinated carefully.
- Managers need visibility into agent activity and business performance.

EstateFlow AI explores how a centralised CRM supported by AI and automation can help address these challenges.

### Main objectives

1. Centralise buyer and seller lead information.
2. Extract structured property requirements from customer messages using AI.
3. Help agents prioritise leads using explainable business rules.
4. Match buyer requirements against available sample properties.
5. Manage property viewing requests and appointment statuses.
6. Schedule and track customer follow-ups.
7. Monitor agent assignments and productivity.
8. Maintain activity records for important business operations.

---

## 2. Key Features

### Lead Management CRM

- Create and store buyer and seller enquiries.
- Record customer names and email addresses.
- Store Australian states, suburbs, and postcodes.
- Record property preferences and budget information.
- Track lead statuses.
- Assign leads to agents.
- Reassign or unassign existing leads.
- View leads assigned to individual agents.

### AI Buyer Requirement Extraction

- Process customer enquiry messages using a locally hosted AI model.
- Extract structured buyer requirements.
- Identify information explicitly stated by customers.
- Distinguish explicit information from inferred information.
- Identify missing or uncertain details.
- Return structured JSON for review.

The AI extraction feature uses Ollama with the Qwen 3.5 4B model.

AI-generated requirements are not automatically treated as verified customer information.

### Agent-Confirmed Buyer Requirements

- Allow extracted buyer requirements to be reviewed.
- Store confirmed requirements separately from the original AI extraction.
- Require an agent confirmation flag before using confirmed requirements for matching.

The current confirmation mechanism is a local prototype and does not provide authenticated agent identity or secure role-based authorisation.

### Lead Priority Scoring

- Apply deterministic business rules to calculate lead priority.
- Help agents identify enquiries requiring attention.
- Keep scoring logic explainable rather than relying on an unexplained AI-generated ranking.

### Property Inventory Management

- Store sample residential property listings.
- Support Australian property terminology.
- Include suburbs, states, postcodes, property types, prices, and property details.
- Track property listing statuses.
- Record property status changes.

### Property Matching Engine

- Match confirmed buyer requirements against sample property listings.
- Consider suburb and state.
- Consider property type.
- Consider minimum and maximum budget.
- Consider bedroom and bathroom requirements.
- Consider postcode when supplied.
- Exclude properties that are not marked as available.

Matching uses defined business rules rather than allowing the AI model to invent property recommendations.

### Viewing Appointment Management

- Create viewing requests linked to leads and properties.
- Store requested appointment dates and times.
- Use timezone-aware appointment timestamps.
- Prevent duplicate viewing requests.
- Detect overlapping appointments for the same property.
- Track viewing statuses:
  - Requested
  - Confirmed
  - Completed
  - Cancelled
- Enforce valid status transitions.
- Record viewing-related activity.
- Calculate agent viewing statistics.

The prototype uses a fixed 60-minute viewing duration.

### Follow-Up Management

- Schedule customer follow-ups.
- Associate follow-ups with existing leads.
- Record follow-up notes.
- Display follow-up schedules in Melbourne local time.
- Filter follow-ups by status.
- Track pending, completed, and cancelled follow-ups.
- Prevent completed follow-ups from being reopened.
- Prevent cancelled follow-ups from being changed.
- Record follow-up activities in the lead activity history.

The current implementation tracks follow-up tasks. It does not automatically send customer emails or guarantee background reminders.

### Agent Management

- Create and manage real estate agent records.
- Store agent names and email addresses.
- Assign leads to agents.
- View agent-specific lead lists.
- Calculate agent lead statistics.
- Track viewing statistics.
- Review agent productivity.

### Business Reporting Dashboard

The Streamlit dashboard provides a central interface for reviewing:

- Lead management.
- Property inventory.
- Viewing appointments.
- Business reports.
- Agent productivity.
- Follow-up management.

### Activity Logging

Important operations are recorded to support operational visibility, including relevant:

- Lead changes.
- Property status changes.
- Viewing appointment changes.
- Follow-up scheduling and status changes.

### Automated Testing

The project uses pytest to test important business logic.

Current automated test coverage includes:

- Activity logging.
- Lead priority scoring.
- Viewing status transitions.
- Viewing status service behaviour.
- Follow-up status transitions.

Latest recorded test result: **28 tests passed**.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Main application programming language |
| FastAPI | Backend API development |
| Pydantic | Data validation and request schemas |
| PostgreSQL 16 | Relational database |
| Psycopg 3 | PostgreSQL database connectivity |
| Ollama | Local AI model runtime |
| Qwen 3.5 4B | Local AI requirement extraction |
| Streamlit | Agent dashboard |
| n8n | Workflow automation orchestration |
| Docker Compose | Local PostgreSQL deployment |
| pytest | Automated testing |
| Git and GitHub | Version control and project documentation |

---

## 4. System Architecture

EstateFlow AI uses a modular architecture.

### Application flow

1. A customer enquiry enters the system.
2. FastAPI validates the incoming information.
3. Customer information is stored in PostgreSQL.
4. The local AI model can extract structured buyer requirements from enquiry messages.
5. An agent reviews and confirms the extracted requirements.
6. Python business rules calculate lead priority and match confirmed requirements against sample properties.
7. Agents manage viewing requests and customer follow-ups through the dashboard.
8. Activity records and reporting information support operational monitoring.

### Architecture diagram

```mermaid
flowchart TD
    A[Customer Enquiry] --> B[FastAPI Backend]
    B --> C[Input Validation]
    C --> D[PostgreSQL Database]
    C --> E[Ollama - Qwen 3.5 4B]
    E --> F[Structured Buyer Requirements]
    F --> G[Agent Review and Confirmation]
    G --> H[Python Business Rules]
    H --> I[Property Matching]
    H --> J[Lead Priority Scoring]
    D --> K[Streamlit Agent Dashboard]
    I --> K
    J --> K
    K --> L[Viewing Management]
    K --> M[Follow-Up Management]
    K --> N[Agent Productivity and Reports]
    O[n8n Workflow Automation] --> B
```

**Note:** The diagram represents the intended system architecture. Not every integration or automation shown is fully implemented or connected in the current prototype.

---

## 5. Project Structure

```text
EstateFlow-AI/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── schemas.py
│   ├── ai_schemas.py
│   ├── ai_api_schemas.py
│   ├── ai_extractor.py
│   ├── confirmed_requirements.py
│   ├── properties.py
│   ├── property_schemas.py
│   ├── agents.py
│   ├── viewings.py
│   ├── follow_ups.py
│   ├── follow_up_schemas.py
│   ├── activity_log.py
│   └── init_db.py
│
├── frontend/
│   └── dashboard.py
│
├── database/
│
├── n8n/
│
├── documentation/
│
├── tests/
│   ├── test_activity_log.py
│   ├── test_follow_ups.py
│   ├── test_lead_scoring.py
│   ├── test_viewing_status.py
│   └── test_viewing_status_service.py
│
├── data/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

Some folders are reserved for future development and may not yet contain implemented components.

---

## 6. Local Installation and Setup

### Prerequisites

Install the following software:

- Windows 11 or another supported operating system.
- Python 3.13.
- Docker Desktop.
- Git.
- Ollama, when using local AI extraction.
- Qwen 3.5 4B model through Ollama.

### Step 1 — Clone the repository

```powershell
git clone https://github.com/glennbracero-pixel/estateflow-ai-australian-real-estate-crm.git
```

Navigate into the project:

```powershell
cd estateflow-ai-australian-real-estate-crm
```

### Step 2 — Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3 — Install dependencies

```powershell
python -m pip install fastapi "uvicorn[standard]" pydantic email-validator "psycopg[binary]" python-dotenv pytest pytest-mock streamlit
```

### Step 4 — Configure environment variables

Create a local `.env` file in the project root.

Example:

```text
DATABASE_URL=postgresql://estateflow_user:YOUR_LOCAL_PASSWORD@localhost:5432/estateflow
POSTGRES_PASSWORD=YOUR_LOCAL_PASSWORD
```

Replace the example password with your own local development password.

Never commit `.env` or publish passwords, API keys, tokens, or other credentials.

### Step 5 — Start PostgreSQL

Make sure Docker Desktop is running.

Start the database:

```powershell
docker compose up -d
```

### Step 6 — Initialise the database

Use the project's database initialisation script:

```powershell
python -m backend.init_db
```

### Step 7 — Start the backend

```powershell
uvicorn backend.main:app --reload
```

Backend address:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### Step 8 — Start the dashboard

Open another PowerShell window.

Navigate to the project directory and activate the virtual environment:

```powershell
cd "$env:USERPROFILE\Desktop\EstateFlow-AI"
.\.venv\Scripts\Activate.ps1
```

Run:

```powershell
python -m streamlit run frontend/dashboard.py
```

Dashboard address:

http://localhost:8501

Keep the backend and dashboard running while using the local application.

### Step 9 — Set up local AI

Install Ollama and download the Qwen model:

```powershell
ollama pull qwen3.5:4b
```

Ensure Ollama is running before testing AI extraction.

The AI extraction service uses the local Ollama API.

---

## 7. Running Automated Tests

Activate the project's virtual environment.

Run the complete test suite:

```powershell
python -m pytest
```

Run follow-up tests only:

```powershell
python -m pytest tests/test_follow_ups.py -v
```

The latest recorded complete test result is:

```text
28 passed
```

Test results may change as the project develops.

---

## 8. API Overview

The FastAPI backend provides endpoints for managing application data.

The available API groups include:

| Area | Example endpoints |
|---|---|
| Leads | `GET /leads`, `POST /leads` |
| Agents | `GET /agents`, `POST /agents` |
| Agent statistics | `GET /agents/{agent_id}/statistics` |
| Agent leads | `GET /agents/{agent_id}/leads` |
| Agent productivity | `GET /agents/{agent_id}/productivity` |
| Follow-ups | `GET /follow-ups`, `POST /follow-ups` |
| Follow-up status | `PATCH /follow-ups/{follow_up_id}/status` |
| Viewing requests | `GET /viewings`, `POST /viewings` |
| Lead activities | `GET /leads/{lead_id}/activities` |

For the full endpoint list and request schemas, start the backend and visit:

http://127.0.0.1:8000/docs

---

## 9. Australian Real Estate Context

EstateFlow AI is designed around Australian residential real estate terminology.

The prototype supports concepts such as:

- Australian states and territories.
- Suburbs and postcodes.
- Houses.
- Townhouses.
- Apartments and units.
- Buyer and seller enquiries.
- Australian dollar (AUD) budgets.
- Melbourne local time for dashboard follow-up scheduling.

The current project focuses on buyer and seller enquiries. Rental enquiry workflows are reserved for future development.

---

## 10. Privacy, Safety and Current Limitations

EstateFlow AI is a learning and demonstration project.

The current implementation has important limitations:

- Uses synthetic demonstration data.
- Does not connect to live property listing databases.
- Does not guarantee that sample property listings reflect real-world availability.
- Does not provide authenticated agent accounts or complete role-based access controls.
- Does not implement production-grade authorisation.
- Does not provide secure public deployment.
- Does not automatically send customer emails.
- Does not guarantee background follow-up reminders.
- Some database activity logging operations are not yet atomic with their associated business operations.
- Australian daylight-saving edge cases require further validation.
- AI-generated requirements may contain errors and require human review.

The project does not use protected personal characteristics to rank or filter customers.

Before real agency use, additional work would be required for authentication, authorisation, security, privacy compliance, backups, monitoring, deployment, and operational reliability.

---

## 11. Future Development Roadmap

Potential future improvements include:

- [ ] Connect n8n to the complete lead and follow-up workflow.
- [ ] Implement automated follow-up reminders.
- [ ] Add secure agent authentication and role-based permissions.
- [ ] Improve database transaction consistency.
- [ ] Add more comprehensive automated tests.
- [ ] Improve Australian timezone and daylight-saving validation.
- [ ] Add rental enquiry management.
- [ ] Add secure document and attachment management.
- [ ] Improve dashboard analytics and reporting.
- [ ] Add controlled email integration with human approval.
- [ ] Prepare for secure cloud deployment.
- [ ] Add integration tests and deployment documentation.

---

## 12. Portfolio Purpose

This project demonstrates practical learning and development in:

- AI-assisted business process automation.
- Python backend development.
- REST API design.
- Relational database integration.
- Structured AI extraction.
- Business-rule implementation.
- CRM workflow design.
- Appointment and follow-up management.
- Dashboard development.
- Automated software testing.
- Git and GitHub version control.

The goal is to explore how AI and automation can help Australian real estate agencies improve enquiry management and administrative workflows.

---

## 13. Author and Repository

**GitHub:** [glennbracero-pixel](https://github.com/glennbracero-pixel)

**Project repository:** [EstateFlow AI — Australian Real Estate CRM](https://github.com/glennbracero-pixel/estateflow-ai-australian-real-estate-crm)

---

## Disclaimer

EstateFlow AI is an independent educational and portfolio project. It is not affiliated with any Australian real estate agency or property listing platform.

All demonstration records should be synthetic. The application is not intended to provide legal, financial, property valuation, or professional real estate advice.

**Current development status: Local prototype — not production-ready.**