
from backend.lead_scoring import calculate_lead_score


def test_high_priority_lead():
    lead = {
        "buying_or_selling_timeframe": "Within 1 month",
        "property_type": "house",
        "budget_min": 700000,
        "budget_max": 800000,
        "suburb": "Richmond",
        "state": "VIC",
        "customer_message": "I am looking for a family home in Richmond with three bedrooms and two bathrooms.",
    }

    result = calculate_lead_score(lead)

    assert result["score"] == 85
    assert result["priority"] == "high"


def test_medium_priority_lead():
    lead = {
        "buying_or_selling_timeframe": "Within 3 months",
        "property_type": "house",
        "budget_min": 700000,
        "budget_max": None,
        "suburb": None,
        "state": None,
        "customer_message": "Looking for a house.",
    }

    result = calculate_lead_score(lead)

    assert result["score"] == 50
    assert result["priority"] == "medium"


def test_low_priority_lead():
    lead = {
        "buying_or_selling_timeframe": None,
        "property_type": None,
        "budget_min": None,
        "budget_max": None,
        "suburb": None,
        "state": None,
        "customer_message": "Hello.",
    }

    result = calculate_lead_score(lead)

    assert result["score"] == 0
    assert result["priority"] == "low"


def test_score_never_exceeds_maximum():
    lead = {
        "buying_or_selling_timeframe": "Urgent",
        "property_type": "house",
        "budget_min": 700000,
        "budget_max": 800000,
        "suburb": "Richmond",
        "state": "VIC",
        "customer_message": "I am looking for a family home in Richmond with three bedrooms and two bathrooms.",
    }

    result = calculate_lead_score(lead)

    assert result["score"] <= 90
