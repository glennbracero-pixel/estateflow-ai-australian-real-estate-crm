# EstateFlow AI — System Architecture

## Current Local Prototype

The following diagram shows the current architecture and planned integrations.

```mermaid
flowchart TD
    A["Real Estate Agent"] --> B["Streamlit Dashboard"]
    C["Buyer / Seller Enquiry"] --> D["FastAPI Backend"]
    B -. "API integration to verify" .-> D

    D --> E["Input Validation and Business Rules"]
    E --> F[("PostgreSQL Database")]

    D --> G["AI Requirement Extraction"]
    G --> H["Ollama — Qwen 3.5 4B"]
    H --> G
    G --> D

    D --> I["Lead Scoring and Property Matching"]
    I --> F

    J["n8n Workflow Automation"] -. "Planned integration" .-> D
    J -. "Planned follow-ups and reminders" .-> K["Agent Review"]
    K --> A
```

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend | Python and FastAPI | API and business rules |
| Validation | Pydantic | Input validation |
| Database | PostgreSQL | Store leads and properties |
| AI | Ollama and Qwen 3.5 4B | Extract buyer requirements |
| Dashboard | Streamlit | Agent interface |
| Automation | n8n | Planned workflow integration |
| Testing | pytest | Automated tests |
| Containers | Docker Compose | Local database environment |

## Prototype Limitations

- Runs locally; not deployed to production.
- n8n integration is planned, not completed.
- Dashboard-to-API integration needs verification.
- AI-generated requirements require agent review.
- No automatic customer emails are sent.
- Authentication and production security are not implemented.
- Demonstration property data does not represent live availability.
