
import json
import urllib.error
import urllib.request


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3.5:4b"

REQUIRED_FIELDS = {
    "suburb",
    "state",
    "postcode",
    "property_type",
    "budget_min",
    "budget_max",
    "min_bedrooms",
    "min_bathrooms",
}

ALLOWED_EVIDENCE = {
    "explicit",
    "inferred",
    "missing",
}

ALLOWED_STATES = {
    "NSW", "VIC", "QLD", "WA",
    "SA", "TAS", "ACT", "NT",
}

ALLOWED_PROPERTY_TYPES = {
    "house",
    "townhouse",
    "apartment",
    "unit",
}


def extract_buyer_requirements(customer_message):
    """
    Extract buyer requirements and record supporting evidence.

    Invalid or unsupported AI output is treated conservatively.
    Inferred information must never become confirmed information.
    """

    prompt = f"""
Extract property requirements from this Australian
real estate buyer message.

Return one JSON object with exactly two top-level keys:
"requirements" and "evidence".

The requirements object must contain:
{{
  "suburb": null,
  "state": null,
  "postcode": null,
  "property_type": null,
  "budget_min": null,
  "budget_max": null,
  "min_bedrooms": 0,
  "min_bathrooms": 0
}}

The evidence object must contain the same eight fields.
For each field, return exactly one:
"explicit", "inferred", or "missing".

Rules:
- Never invent information.
- Never mark inferred information as explicit.
- State must only be explicit if named by the buyer.
- Do not infer VIC just because Melbourne is mentioned.
- Do not infer a suburb from a city name.
- State: NSW, VIC, QLD, WA, SA, TAS, ACT, NT.
- Property type must be exactly one of:
  house, townhouse, apartment, unit.
- Do not use descriptions such as "family home"
  as a property type.
- If property type is unclear, use null and "missing".
- Postcode must be a four-digit string.
- Budgets must be numbers in AUD.
- Unknown text or numeric requirements: null or 0.
- Unknown bedrooms or bathrooms: 0.
- If one budget limit is given, use the appropriate
  minimum or maximum field and leave the other null.
- An inferred value must never be treated as confirmed.

Buyer message:
{customer_message}
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 700,
        },
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=300,
        ) as response:
            response_data = json.loads(
                response.read().decode("utf-8")
            )

        extracted_text = response_data.get("response", "")

        if not extracted_text.strip():
            raise ValueError("AI returned an empty response.")

        extracted_data = json.loads(extracted_text)

        if not isinstance(extracted_data, dict):
            raise ValueError("Response must be a JSON object.")

        if set(extracted_data.keys()) != {
            "requirements",
            "evidence",
        }:
            raise ValueError("Unexpected response structure.")

        requirements = extracted_data["requirements"]
        evidence = extracted_data["evidence"]

        if not isinstance(requirements, dict):
            raise ValueError("Requirements must be an object.")

        if not isinstance(evidence, dict):
            raise ValueError("Evidence must be an object.")

        if set(requirements.keys()) != REQUIRED_FIELDS:
            raise ValueError("Requirement fields are incomplete.")

        if set(evidence.keys()) != REQUIRED_FIELDS:
            raise ValueError("Evidence fields are incomplete.")

        # Normalise evidence labels conservatively.
        for field in REQUIRED_FIELDS:
            label = evidence[field]

            if label not in ALLOWED_EVIDENCE:
                evidence[field] = "missing"

                if field in {"min_bedrooms", "min_bathrooms"}:
                    requirements[field] = 0
                else:
                    requirements[field] = None

            # Never use an inferred value as a confirmed requirement.
            elif label == "inferred":
                if field in {"min_bedrooms", "min_bathrooms"}:
                    requirements[field] = 0
                else:
                    requirements[field] = None

            # Missing fields must contain no value.
            elif label == "missing":
                if field in {"min_bedrooms", "min_bathrooms"}:
                    requirements[field] = 0
                else:
                    requirements[field] = None

        # Validate allowed Australian states.
        state = requirements["state"]

        if state is not None and state not in ALLOWED_STATES:
            requirements["state"] = None
            evidence["state"] = "missing"

        # Validate supported property types.
        property_type = requirements["property_type"]

        if (
            property_type is not None
            and property_type not in ALLOWED_PROPERTY_TYPES
        ):
            requirements["property_type"] = None
            evidence["property_type"] = "missing"

        return extracted_data

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to Ollama. Check that it is running."
        ) from error

    except (
        json.JSONDecodeError,
        ValueError,
        TypeError,
        KeyError,
    ) as error:
        raise RuntimeError(
            "The AI returned an invalid extraction result."
        ) from error
