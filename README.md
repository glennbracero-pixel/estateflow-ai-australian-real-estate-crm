# EstateFlow AI - Australian Real Estate CRM

An AI-assisted real estate CRM and workflow automation prototype designed for Australian real estate agencies.

EstateFlow AI helps agents organise buyer and seller enquiries, extract property requirements, assess lead priorities, match buyers with sample properties, and manage viewing requests.

**Project status:** Working local prototype under active development.

## Project Overview

Australian real estate agencies handle enquiries from buyers and sellers across multiple suburbs, property types, and price ranges.

EstateFlow AI demonstrates how Python, artificial intelligence, database technology, and workflow automation can help organise these activities.

The project uses Australian terminology, state abbreviations, four-digit postcodes, and AUD currency conventions.

The initial version uses synthetic demonstration data rather than real customer information.

## Key Features

### 1. Lead Management

- Create and manage buyer and seller enquiries.
- Validate customer information.
- Support Australian states and territories.
- Validate four-digit postcodes against approximate state ranges.
- Track lead statuses: new, contacted, qualified, and closed.

### 2. AI Buyer Requirement Extraction

- Analyse buyer enquiry messages using a locally running AI model.
- Extract property requirements from natural-language messages.
- Identify explicit, inferred, and missing information.
- Validate extracted requirements using Pydantic schemas.
- Allow requirements to be reviewed before saving them as agent-confirmed.

AI-generated information may be incorrect and requires human review.

### 3. Lead Scoring

- Apply explainable, rule-based lead scoring.
- Assess lead information using deterministic Python business rules.
- Record relevant lead activity.

The scoring system is designed to support agent decisions, not replace professional judgement.

### 4. Property Management and Matching

- Maintain a sample property inventory.
- Search properties by suburb, state, property type, and listing status.
- Match buyer requirements against available demonstration properties.
- Consider budget, bedrooms, bathrooms, and postcode where provided.
- Exclude properties that are not marked as available.

Property information is demonstration data and does not represent live market availability.

### 5. Viewing Appointment Management

- Create viewing requests.
- Prevent duplicate viewing requests.
- Detect overlapping appointments for the same property when requests are created.
- Track viewing statuses.
- Record viewing activity.
- Validate allowed status transitions.

Supported status transitions:

| Current status | Allowed next status |
|---|---|
| requested | confirmed, cancelled |
| confirmed | completed, cancelled |
| completed | None |
| cancelled | None |

Repeating the current status is treated as an idempotent no-op.

Invalid status transitions return HTTP 409 Conflict.

### 6. Database and Activity Logging

- Store lead and property information in PostgreSQL.
- Store agent-confirmed buyer requirements.
- Record property status changes.
- Record viewing appointment activity.
- Use database transactions for important multi-step updates.

Activity records are not yet linked to authenticated agent identities.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Main application language |
| FastAPI | Backend API |
| Pydantic | Data validation |
| PostgreSQL | Relational database |
| Psycopg | PostgreSQL connectivity |
| Ollama | Local AI runtime |
| Qwen 3.5 4B | Buyer requirement extraction |
| Streamlit | Agent dashboard interface |
| n8n | Planned workflow automation integration |
| Docker Compose | Local database environment |
| pytest | Automated testing |
| Git and GitHub | Version control and project documentation |

## System Architecture

The project uses a modular architecture consisting of a Python backend, PostgreSQL database, local AI model, and Streamlit interface.

See the [System Architecture Documentation](documentation/architecture.md) for the architecture diagram, technology details, and implementation limitations.

## Local Setup

### Requirements

- Windows, macOS, or Linux
- Python 3.13 recommended
- Docker Desktop with Docker Compose
- Ollama
- PostgreSQL through the included Docker Compose configuration

### 1. Clone the repository

```bash
git clone https://github.com/glennbracero-pixel/estateflow-ai-australian-real-estate-crm.git
cd estateflow-ai-australian-real-estate-crm
```

### 2. Create a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install fastapi "uvicorn[standard]" pydantic email-validator "psycopg[binary]" python-dotenv pytest streamlit pytest-mock
```

### 4. Configure environment variables

Create your local environment file from the example:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder database password with a private local development password.

Use the same password in `DATABASE_URL` and `POSTGRES_PASSWORD`.

Never commit `.env` to GitHub.

### 5. Start PostgreSQL

```powershell
docker compose up -d
```

### 6. Start the backend

With the virtual environment activated:

```powershell
uvicorn backend.main:app --reload
```

Backend address:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### 7. Start the dashboard

Open another PowerShell window, navigate to the project folder, activate the virtual environment, and run:

```powershell
python -m streamlit run frontend/dashboard.py
```

Dashboard address:

http://localhost:8501

### 8. Local AI configuration

Install Ollama and obtain the Qwen model used by the project:

```powershell
ollama pull qwen3.5:4b
```

The AI extraction component communicates with the local Ollama service.


## Automated Testing

The project uses pytest for automated testing.

Run the test suite:

```powershell
python -m pytest -v
```

The current automated test suite contains **22 passing tests** covering:

- Activity logging
- Lead scoring
- Viewing status transition rules
- Viewing status service behaviour
- Valid and invalid status changes
- Repeated status updates
- Missing viewing records

### Manual API Verification

The following agent productivity endpoints have also been manually verified using FastAPI Swagger documentation:

- `GET /agents`
- `GET /agents/{agent_id}/statistics`
- `GET /agents/{agent_id}/viewing-statistics`
- `GET /agents/{agent_id}/productivity`

These endpoints return agent information, lead pipeline statistics, viewing appointment statistics, and viewing confirmation rates.

Some service tests use simulated database connections. These tests do not replace full integration testing against a dedicated PostgreSQL test database.

The agent productivity endpoints have not yet been added to the automated pytest suite.


## Safety and Human Oversight

EstateFlow AI is an assistance tool, not an autonomous real estate decision-maker.

Important safeguards include:

- AI-extracted requirements require human review.
- Property matching uses stored demonstration information.
- No live property availability is claimed.
- No automatic customer emails are sent.
- Agent confirmation flags are not a substitute for secure authentication.
- Sensitive customer information should not be used in public demonstrations.
- Lead scoring should use explainable business criteria, not protected personal characteristics.

## Current Limitations

This is a local development prototype, not a production-ready client system.

Current limitations include:

- No production deployment or 24/7 availability.
- Authentication and role-based access control are not implemented.
- Agent confirmation is not secured through authenticated identity.
- n8n integration is planned but not completed for this project.
- Dashboard-to-backend integration requires further verification.
- No live property listing integration.
- No calendar integration or external appointment notifications.
- Viewing appointments use a fixed 60-minute duration.
- Appointment overlap checks occur when requests are created.
- Postcode validation uses approximate ranges rather than an authoritative postcode database.
- Full PostgreSQL integration testing remains to be completed.

## Planned Improvements

- Complete dashboard and backend integration.
- Integrate n8n for follow-ups and reminders.
- Add secure agent authentication and permissions.
- Add comprehensive PostgreSQL integration tests.
- Improve Australian postcode and timezone validation.
- Introduce secure deployment configuration.
- Add reporting and dashboard analytics.
- Explore calendar integration.
- Add rental enquiry management.

## Project Goals

This project demonstrates practical experience with:

- AI integration using local language models.
- Python backend development.
- REST API design.
- Relational database management.
- Business workflow automation.
- Explainable lead scoring.
- Property matching logic.
- Appointment conflict prevention.
- Automated software testing.
- Git and GitHub project management.

## Security Notice

Never commit database passwords, API keys, access tokens, OAuth credentials, private environment files, or real customer information to a public repository.

Use synthetic data for public demonstrations.

---

**Project:** EstateFlow AI - Australian Edition  
**Developer:** Glenn Bracero  
**Repository:** [GitHub - EstateFlow AI](https://github.com/glennbracero-pixel/estateflow-ai-australian-real-estate-crm)  
**Status:** Local development prototype


