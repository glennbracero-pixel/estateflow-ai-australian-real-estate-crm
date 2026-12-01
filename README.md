\# EstateFlow AI — Australian Edition



An AI-powered real estate lead management and workflow automation platform designed for Australian real estate agencies.



\## Project Overview



EstateFlow AI aims to help real estate agents manage buyer and seller enquiries, understand customer requirements, identify suitable property matches, and organise follow-ups.



The system combines AI-assisted information extraction with transparent business rules and automated workflows.



\## Planned Features



\- Buyer and seller lead management

\- AI-assisted enquiry analysis

\- Transparent lead priority scoring

\- Australian property matching

\- Property enquiry tracking

\- Follow-up email drafts requiring human approval

\- Agent dashboard and reporting

\- Workflow automation and error logging



\## Technology Stack



\- Python 3.13

\- FastAPI

\- PostgreSQL

\- Ollama and Qwen 3.5

\- n8n

\- Streamlit

\- Docker

\- pytest



\## Target Market



Australian real estate agencies.



The project will use Australian states, suburbs, postcodes, property types, and AUD currency conventions.



\## Development Status



Currently under development.



This is a local prototype using synthetic demonstration data. It is not yet a production-ready real estate platform.



\## Project Goals



Build a practical, maintainable AI automation system that demonstrates real-world business workflow automation skills and can eventually be adapted for real estate agency clients.



\## Viewing Appointment Conflict Protection



EstateFlow AI includes a 60-minute appointment conflict protection

system for property viewings.



Features:

\- Prevents overlapping viewing appointments for the same property.

\- Allows adjacent appointments without unnecessary time gaps.

\- Ignores cancelled appointments when checking conflicts.

\- Uses database row locking to protect against simultaneous booking requests.

\- Returns HTTP 409 Conflict when an appointment overlaps.



Test results:

\- Overlapping appointment: HTTP 409 (passed).

\- Adjacent appointment: HTTP 201 (passed).



Additional cancellation tests:

\- Viewing cancellation: Successfully changed status to cancelled.

\- Activity history: Cancellation recorded with previous and new status.

\- Rebooking after cancellation: HTTP 201 (passed).



Result: Cancelled appointments no longer block future bookings

for the same property and time slot.



Current limitation:

\- Viewing duration is fixed at 60 minutes.

\- Agent calendar integration and authenticated agent approval

&#x20; are not yet implemented.



Status: Tested local prototype.



\## Viewing Appointment Management



EstateFlow AI includes a viewing appointment management system designed for Australian real estate workflows.



\### Features



\- Create and track property viewing requests.

\- Prevent duplicate viewing requests.

\- Detect overlapping appointments for the same property.

\- Support appointment status updates.

\- Record status changes in an activity history.

\- Protect appointment records with validated status transitions.

\- Use database transactions to update appointment status and activity history together.



\### Appointment Status Workflow



The system enforces the following transitions:



| Current Status | Allowed Next Status |

|---|---|

| Requested | Confirmed, Cancelled |

| Confirmed | Completed, Cancelled |

| Completed | No further transitions |

| Cancelled | No further transitions |



Repeating the current status is treated as a no-op and does not create a duplicate activity record.



Invalid status transitions return HTTP 409 Conflict.



\### Testing



\### Automated Testing



EstateFlow AI uses pytest for automated testing.



Current test coverage includes:



\- Activity logging and chronological activity history.

\- Lead priority scoring across high, medium, and low categories.

\- Valid and invalid viewing appointment status transitions.

\- Viewing service behavior using simulated database connections.

\- Prevention of duplicate activity records when the same status is submitted.

\- Handling of missing viewing records.



\*\*Latest test result:\*\* 22 tests passed.



Run the complete test suite locally:



```powershell

python -m pytest -v

```



\*\*Current limitation:\*\* Service tests use simulated database connections. They do not replace full integration testing against a dedicated test database.

