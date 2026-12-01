
def calculate_lead_score(lead):
    """
    Calculate a transparent priority score for a real estate lead.

    Maximum possible score: 90 points.
    This score supports agent decisions; it does not
    automatically determine whether a customer is suitable.
    """

    score = 0
    reasons = []

    # 1. Customer timeframe
    timeframe = (
        lead.get("buying_or_selling_timeframe") or ""
    ).lower()

    if any(word in timeframe for word in ["immediately", "urgent", "asap"]):
        score += 30
        reasons.append("Customer has an urgent timeframe.")

    elif any(word in timeframe for word in ["1 month", "30 days"]):
        score += 25
        reasons.append("Customer plans to act within one month.")

    elif any(word in timeframe for word in ["3 months", "90 days"]):
        score += 20
        reasons.append("Customer plans to act within three months.")

    elif timeframe:
        score += 10
        reasons.append("Customer has provided a timeframe.")

    # 2. Property requirements
    if lead.get("property_type"):
        score += 15
        reasons.append("Property type has been provided.")

    # 3. Budget information
    if (
        lead.get("budget_min") is not None
        or lead.get("budget_max") is not None
    ):
        score += 15
        reasons.append("Customer has provided budget information.")

    # 4. Location information
    if lead.get("suburb") and lead.get("state"):
        score += 15
        reasons.append("Customer has provided location information.")

    # 5. Customer message quality
    message = lead.get("customer_message") or ""

    if len(message.strip()) >= 50:
        score += 15
        reasons.append("Customer provided a detailed enquiry.")

    # Keep the score within the defined maximum.
    score = min(score, 90)

    # Assign a priority label.
    if score >= 70:
        priority = "high"

    elif score >= 40:
        priority = "medium"

    else:
        priority = "low"

    return {
        "score": score,
        "priority": priority,
        "reasons": reasons,
    }
