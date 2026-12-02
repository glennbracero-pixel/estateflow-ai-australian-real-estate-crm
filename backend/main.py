import psycopg
from uuid import UUID, uuid4
from backend.agents import (
    create_agent,
    update_lead_agent_assignment,
    get_agent_by_id,
    fetch_agents,
    fetch_leads_by_agent,
    get_agent_lead_statistics,
)
from fastapi import FastAPI, status, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError

from backend.viewing_activity_log import get_viewing_activities

from backend.viewings import (
    DuplicateViewingError,
    ViewingConflictError,
    InvalidViewingStatusTransitionError,
    create_viewings_table,
    create_viewing_request,
    get_viewing_requests,
    get_viewing_request_by_id,
    update_viewing_status_with_activity,
    get_agent_viewing_statistics,
)

from backend.schemas import (
    LeadCreate,
    LeadStatusUpdate,
    AgentCreate,
    LeadAgentAssignmentUpdate,
)

from backend.property_schemas import (
    PropertyCreate,
    PropertyStatusUpdate,
    PropertyMatchRequest,
    ConfirmedBuyerLeadMatchRequest,
    ViewingRequestCreate,
    ViewingStatusUpdate,
)

from backend.ai_api_schemas import (
    BuyerEnquiryRequest,
    BuyerLeadExtractionRequest,
    ConfirmedBuyerRequirements,
    ConfirmBuyerRequirementsRequest,
)

from backend.ai_schemas import BuyerRequirements
from backend.ai_extractor import extract_buyer_requirements

from backend.confirmed_requirements import (
    save_confirmed_buyer_requirements,
    get_confirmed_buyer_requirements,
)

from backend.properties import (
    insert_property,
    search_properties,
    get_property_by_id,
    update_property_status,
    find_matching_properties,
)

from backend.database import (
    get_connection,
    insert_lead,
    get_buyer_lead_by_id,
    get_lead_by_id,
)

from backend.lead_scoring import calculate_lead_score

from backend.activity_log import (
    get_lead_activities,
    log_activity,
)

from backend.follow_ups import (
    create_follow_up,
    fetch_follow_ups,
    get_follow_up_by_id,
    update_follow_up_status,
)

from backend.follow_up_schemas import (
    FollowUpCreate,
    FollowUpStatusUpdate,
)

from backend.property_activity_log import get_property_activities

app = FastAPI(
    title="EstateFlow AI",
    description="Australian real estate lead management and automation API",
    version="0.9.0",
)


@app.get("/")
def home():
    return {
        "message": "Welcome to EstateFlow AI",
        "market": "Australia",
        "currency": "AUD",
        "status": "running",
    }


@app.get("/health")
def health_check():
    try:
        connection = get_connection()
        connection.close()

        return {
            "status": "healthy",
            "application": "EstateFlow AI",
            "database": "connected",
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed.",
        )


@app.post("/leads", status_code=status.HTTP_201_CREATED)
def create_lead(lead: LeadCreate):

    # Validate the selected agent before saving the lead.
    if lead.assigned_agent_id is not None:
        agent = get_agent_by_id(lead.assigned_agent_id)

        if agent is None:
            raise HTTPException(
                status_code=404,
                detail="The selected agent does not exist.",
            )

        if not agent["is_active"]:
            raise HTTPException(
                status_code=409,
                detail="The selected agent is inactive.",
            )

    new_lead = {
        "lead_id": uuid4(),
        **lead.model_dump(),
        "customer_email": str(lead.customer_email),
    }

    try:
        saved_lead = insert_lead(new_lead)

        return {
            "message": "Lead created successfully",
            "lead": jsonable_encoder(saved_lead),
        }

    except Exception as error:
        error_message = str(error).lower()

        if "unique" in error_message or "duplicate" in error_message:
            raise HTTPException(
                status_code=409,
                detail="A lead with this email address or ID already exists.",
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to save the lead to the database.",
        )

@app.patch("/leads/{lead_id}/assignment")
def update_lead_assignment(
    lead_id: UUID,
    request: LeadAgentAssignmentUpdate,
):
    """Assign, reassign, or unassign an existing customer lead."""

    lead = get_lead_by_id(lead_id)

    if lead is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found.",
        )

    if request.assigned_agent_id is not None:
        agent = get_agent_by_id(request.assigned_agent_id)

        if agent is None:
            raise HTTPException(
                status_code=404,
                detail="Agent not found.",
            )

        if not agent["is_active"]:
            raise HTTPException(
                status_code=409,
                detail="Cannot assign a lead to an inactive agent.",
            )

    updated = update_lead_agent_assignment(
        lead_id,
        request.assigned_agent_id,
    )

    if updated is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found.",
        )

    return jsonable_encoder(get_lead_by_id(lead_id))
@app.get("/agents")
def list_agents():
    """Return all registered agents."""

    agents = fetch_agents()

    return {
        "total_agents": len(agents),
        "agents": jsonable_encoder(agents),
    }
@app.post("/agents", status_code=status.HTTP_201_CREATED)
def register_agent(request: AgentCreate):
    """Register a new real estate agent."""

    try:
        agent_id = create_agent(
            request.agent_name.strip(),
            str(request.agent_email).lower(),
        )

        agent = get_agent_by_id(agent_id)
        return jsonable_encoder(agent)

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="An agent with this email already exists.",
        )

@app.get("/agents/{agent_id}/statistics")
def get_agent_statistics(agent_id: UUID):
    """Return lead productivity statistics for one agent."""

    agent = get_agent_by_id(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found.",
        )

    statistics = get_agent_lead_statistics(agent_id)

    return {
        "agent": jsonable_encoder(agent),
        "statistics": jsonable_encoder(statistics),
    }

@app.get("/agents/{agent_id}/leads")
def get_agent_assigned_leads(agent_id: UUID):
    """Return all leads assigned to one agent."""

    agent = get_agent_by_id(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found.",
        )

    assigned_leads = fetch_leads_by_agent(agent_id)

    return {
        "agent": jsonable_encoder(agent),
        "total_leads": len(assigned_leads),
        "leads": jsonable_encoder(assigned_leads),
    }


@app.get("/agents/{agent_id}/viewing-statistics")
def get_agent_viewing_performance(agent_id: UUID):
    """Return viewing appointment statistics for one agent."""

    agent = get_agent_by_id(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found.",
        )

    statistics = get_agent_viewing_statistics(agent_id)

    return {
        "agent": jsonable_encoder(agent),
        "statistics": jsonable_encoder(statistics),
    }


@app.get("/agents/{agent_id}/productivity")
def get_agent_productivity_report(agent_id: UUID):
    """Return combined lead and viewing productivity for one agent."""

    agent = get_agent_by_id(agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found.",
        )

    lead_statistics = get_agent_lead_statistics(agent_id)
    viewing_statistics = get_agent_viewing_statistics(agent_id)

    return {
        "agent": jsonable_encoder(agent),
        "lead_statistics": jsonable_encoder(lead_statistics),
        "viewing_statistics": jsonable_encoder(viewing_statistics),
    }


@app.post("/leads/extract-requirements")
def extract_requirements(request: BuyerEnquiryRequest):
    try:
        extracted_data = extract_buyer_requirements(
            request.customer_message
        )

        validated_requirements = BuyerRequirements.model_validate(
            extracted_data["requirements"]
        )

        evidence = extracted_data["evidence"]

        return {
            "message": "Buyer requirements extracted successfully",
            "original_message": request.customer_message,
            "requirements": validated_requirements.model_dump(),
            "evidence": evidence,
            "review_required": True,
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )

    except (ValidationError, KeyError, TypeError):
        raise HTTPException(
            status_code=422,
            detail="AI extracted requirements or evidence that failed validation.",
        )


@app.post("/leads/extract-requirements-from-lead")
def extract_requirements_from_lead(
    request: BuyerLeadExtractionRequest,
):
    try:
        lead = get_buyer_lead_by_id(request.lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer lead not found.",
            )

        extracted_data = extract_buyer_requirements(
            lead["customer_message"]
        )

        validated_requirements = BuyerRequirements.model_validate(
            extracted_data["requirements"]
        )

        return {
            "message": "Buyer lead requirements extracted successfully",
            "lead_id": str(lead["lead_id"]),
            "lead_type": lead["lead_type"],
            "original_message": lead["customer_message"],
            "requirements": validated_requirements.model_dump(),
            "evidence": extracted_data["evidence"],
            "review_required": True,
            "agent_confirmation_required": True,
        }

    except HTTPException:
        raise

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )

    except (ValidationError, KeyError, TypeError):
        raise HTTPException(
            status_code=422,
            detail="AI extracted requirements or evidence that failed validation.",
        )


@app.post("/leads/confirm-requirements")
def confirm_buyer_requirements(
    request: ConfirmBuyerRequirementsRequest,
):
    try:
        lead = get_buyer_lead_by_id(request.lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer lead not found.",
            )

        saved_record = save_confirmed_buyer_requirements(
            request.lead_id,
            request.requirements.model_dump(),
        )

        return {
            "message": "Buyer requirements confirmed and saved successfully.",
            "lead_id": str(saved_record["lead_id"]),
            "agent_confirmed": saved_record["agent_confirmed"],
            "requirements": saved_record["requirements"],
            "confirmed_at": saved_record["confirmed_at"],
        }

    except HTTPException:
        raise

    except Exception as error:
        print("CONFIRM REQUIREMENTS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to save confirmed buyer requirements.",
        )


@app.get("/leads/{lead_id}/confirmed-requirements")
def get_buyer_confirmed_requirements(lead_id: UUID):
    try:
        lead = get_buyer_lead_by_id(lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer lead not found.",
            )

        record = get_confirmed_buyer_requirements(lead_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="No agent-confirmed requirements found for this lead.",
            )

        return {
            "message": "Confirmed buyer requirements retrieved successfully.",
            "lead_id": str(record["lead_id"]),
            "agent_confirmed": record["agent_confirmed"],
            "requirements": record["requirements"],
            "confirmed_at": record["confirmed_at"],
        }

    except HTTPException:
        raise

    except Exception as error:
        print("GET CONFIRMED REQUIREMENTS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve confirmed buyer requirements.",
        )


@app.get("/leads")
def get_leads(
    search: str | None = Query(default=None, min_length=1),
    lead_type: str | None = Query(
        default=None,
        pattern="^(buyer|seller)$",
    ),
    state: str | None = Query(
        default=None,
        pattern="^(NSW|VIC|QLD|WA|SA|TAS|ACT|NT)$",
    ),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(new|contacted|qualified|closed)$",
    ),
):
    connection = get_connection()

    try:
        query = """
            SELECT *
            FROM leads
            WHERE
                (%s::text IS NULL OR customer_name ILIKE %s
                    OR customer_email ILIKE %s)
                AND (%s::text IS NULL OR lead_type = %s)
                AND (%s::text IS NULL OR state = %s)
                AND (%s::text IS NULL OR status = %s)
            ORDER BY created_at DESC;
        """

        search_value = f"%{search}%" if search else None

        parameters = (
            search,
            search_value,
            search_value,
            lead_type,
            lead_type,
            state,
            state,
            status_filter,
            status_filter,
        )

        with connection.cursor() as cursor:
            cursor.execute(query, parameters)

            rows = cursor.fetchall()
            columns = [
                column.name
                for column in cursor.description
            ]

            saved_leads = [
                dict(zip(columns, row))
                for row in rows
            ]

        return jsonable_encoder({
            "total": len(saved_leads),
            "filters": {
                "search": search,
                "lead_type": lead_type,
                "state": state,
                "status": status_filter,
            },
            "leads": saved_leads,
        })

    finally:
        connection.close()


@app.get("/leads/{lead_id}")
def get_lead_details(lead_id: UUID):
    try:
        lead = get_lead_by_id(lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Lead not found.",
            )

        return jsonable_encoder({
            "message": "Lead details retrieved successfully.",
            "lead": lead,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET LEAD DETAILS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve lead details.",
        )


@app.get("/leads/stats")
def get_lead_stats():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_leads,
                    COUNT(*) FILTER (
                        WHERE lead_type = 'buyer'
                    ) AS buyer_leads,
                    COUNT(*) FILTER (
                        WHERE lead_type = 'seller'
                    ) AS seller_leads
                FROM leads;
            """)

            stats = cursor.fetchone()

        return {
            "total_leads": stats[0],
            "buyer_leads": stats[1],
            "seller_leads": stats[2],
        }

    finally:
        connection.close()


@app.get("/leads/{lead_id}/activities")
def get_lead_activity_history(lead_id: UUID):
    try:
        lead = get_lead_by_id(lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Lead not found.",
            )

        activities = get_lead_activities(lead_id)

        return jsonable_encoder({
            "message": "Lead activity history retrieved successfully.",
            "lead_id": str(lead_id),
            "total_activities": len(activities),
            "activities": activities,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET LEAD ACTIVITIES ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve lead activity history.",
        )


@app.post("/follow-ups", status_code=status.HTTP_201_CREATED)
def schedule_follow_up(follow_up: FollowUpCreate):
    try:
        lead = get_lead_by_id(follow_up.lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Lead not found.",
            )

        saved_follow_up = create_follow_up(
            lead_id=follow_up.lead_id,
            scheduled_for=follow_up.scheduled_for,
            notes=follow_up.notes,
        )

        log_activity(
            follow_up.lead_id,
            "follow_up_scheduled",
            (
                "Customer follow-up scheduled for "
                f"{follow_up.scheduled_for.isoformat()}."
            ),
        )

        return jsonable_encoder({
            "message": "Follow-up scheduled successfully.",
            "follow_up": saved_follow_up,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("CREATE FOLLOW-UP ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to schedule the follow-up.",
        )

@app.get("/follow-ups")
def list_follow_ups(
    follow_up_status: str | None = Query(default=None, alias="status"),
    lead_id: UUID | None = Query(default=None),
):
    try:
        allowed_statuses = {
            "pending",
            "completed",
            "cancelled",
        }

        if (
            follow_up_status is not None
            and follow_up_status not in allowed_statuses
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid follow-up status.",
            )

        follow_ups = fetch_follow_ups(
            status=follow_up_status,
            lead_id=lead_id,
        )

        return jsonable_encoder({
            "message": "Follow-ups retrieved successfully.",
            "total_follow_ups": len(follow_ups),
            "follow_ups": follow_ups,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET FOLLOW-UPS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve follow-ups.",
        )

@app.patch("/follow-ups/{follow_up_id}/status")
def change_follow_up_status(
    follow_up_id: UUID,
    status_update: FollowUpStatusUpdate,
):
    try:
        follow_up = get_follow_up_by_id(follow_up_id)

        if follow_up is None:
            raise HTTPException(
                status_code=404,
                detail="Follow-up not found.",
            )

        updated_follow_up = update_follow_up_status(
            follow_up_id,
            status_update.status,
        )

        if updated_follow_up["status"] != follow_up["status"]:
            log_activity(
                follow_up["lead_id"],
                "follow_up_status_updated",
                (
                    "Follow-up status changed from "
                    f"{follow_up['status']} to "
                    f"{updated_follow_up['status']}."
                ),
            )

        return jsonable_encoder({
            "message": "Follow-up status updated successfully.",
            "follow_up": updated_follow_up,
        })

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )

    except Exception as error:
        print("UPDATE FOLLOW-UP STATUS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to update follow-up status.",
        )


@app.get("/leads/{lead_id}/score")
def get_lead_priority_score(lead_id: UUID):
    try:
        lead = get_lead_by_id(lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Lead not found.",
            )

        scoring_result = calculate_lead_score(lead)

        return {
            "message": "Lead priority score calculated successfully.",
            "lead_id": str(lead["lead_id"]),
            "score": scoring_result["score"],
            "maximum_score": 90,
            "priority": scoring_result["priority"],
            "reasons": scoring_result["reasons"],
            "disclaimer": (
                "This score is a decision-support tool. "
                "An agent remains responsible for prioritisation."
            ),
        }

    except HTTPException:
        raise

    except Exception as error:
        print("LEAD SCORING ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to calculate lead priority score.",
        )


@app.patch("/leads/{lead_id}/status")
def update_lead_status(
    lead_id: str,
    update: LeadStatusUpdate,
):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT status
                FROM leads
                WHERE lead_id = %s
                FOR UPDATE;
                """,
                (lead_id,),
            )

            existing_lead = cursor.fetchone()

            if existing_lead is None:
                raise HTTPException(
                    status_code=404,
                    detail="Lead not found.",
                )

            previous_status = existing_lead[0]
            new_status = update.status

            cursor.execute(
                """
                UPDATE leads
                SET status = %s
                WHERE lead_id = %s
                RETURNING lead_id, status;
                """,
                (new_status, lead_id),
            )

            updated_lead = cursor.fetchone()

            activity_id = None

            if previous_status != new_status:
                activity_id = uuid4()

                cursor.execute(
                    """
                    INSERT INTO activity_logs (
                        activity_id,
                        lead_id,
                        activity_type,
                        description
                    )
                    VALUES (%s, %s, %s, %s);
                    """,
                    (
                        activity_id,
                        updated_lead[0],
                        "lead_status_changed",
                        (
                            f"Lead status changed from "
                            f"{previous_status} to {new_status}."
                        ),
                    ),
                )

        connection.commit()

        return {
            "message": "Lead status updated successfully",
            "lead_id": str(updated_lead[0]),
            "previous_status": previous_status,
            "status": updated_lead[1],
            "activity_recorded": activity_id is not None,
            "activity_id": (
                str(activity_id)
                if activity_id is not None
                else None
            ),
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception as error:
        connection.rollback()

        print("UPDATE LEAD STATUS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to update lead status and record its activity.",
        )

    finally:
        connection.close()


@app.post("/properties", status_code=status.HTTP_201_CREATED)
def create_property(property_data: PropertyCreate):
    new_property = property_data.model_dump()

    try:
        saved_property = insert_property(new_property)

        return {
            "message": "Property created successfully",
            "property": jsonable_encoder(saved_property),
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to save the property to the database.",
        )


@app.get("/properties")
def get_properties(
    suburb: str | None = Query(default=None, min_length=1),
    state: str | None = Query(
        default=None,
        pattern="^(NSW|VIC|QLD|WA|SA|TAS|ACT|NT)$",
    ),
    property_type: str | None = Query(
        default=None,
        pattern="^(house|townhouse|apartment|unit)$",
    ),
    listing_status: str | None = Query(
        default=None,
        pattern="^(available|under_offer|sold)$",
    ),
):
    try:
        properties = search_properties(
            suburb=suburb,
            state=state,
            property_type=property_type,
            listing_status=listing_status,
        )

        return jsonable_encoder({
            "total": len(properties),
            "filters": {
                "suburb": suburb,
                "state": state,
                "property_type": property_type,
                "listing_status": listing_status,
            },
            "properties": properties,
        })

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve properties.",
        )


@app.get("/properties/{property_id}")
def get_property(property_id: str):
    try:
        property_record = get_property_by_id(property_id)

        if property_record is None:
            raise HTTPException(
                status_code=404,
                detail="Property not found.",
            )

        return jsonable_encoder({
            "message": "Property retrieved successfully",
            "property": property_record,
        })

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve the property.",
        )


@app.patch("/properties/{property_id}/status")
def change_property_status(
    property_id: str,
    update: PropertyStatusUpdate,
):
    try:
        updated_property = update_property_status(
            property_id,
            update.listing_status,
        )

        if updated_property is None:
            raise HTTPException(
                status_code=404,
                detail="Property not found.",
            )

        property_data = {
            key: value
            for key, value in updated_property.items()
            if key not in {
                "previous_status",
                "activity_recorded",
                "activity_id",
            }
        }

        return jsonable_encoder({
            "message": "Property status updated successfully.",
            "property": property_data,
            "previous_status": updated_property["previous_status"],
            "listing_status": updated_property["listing_status"],
            "activity_recorded": updated_property["activity_recorded"],
            "activity_id": updated_property["activity_id"],
        })

    except HTTPException:
        raise

    except Exception as error:
        print("UPDATE PROPERTY STATUS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to update property status and record its activity.",
        )


@app.get("/properties/{property_id}/activities")
def get_property_activity_history(property_id: UUID):
    try:
        property_record = get_property_by_id(property_id)

        if property_record is None:
            raise HTTPException(
                status_code=404,
                detail="Property not found.",
            )

        activities = get_property_activities(property_id)

        return jsonable_encoder({
            "message": "Property activity history retrieved successfully.",
            "property_id": str(property_id),
            "total_activities": len(activities),
            "activities": activities,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET PROPERTY ACTIVITIES ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve property activity history.",
        )


@app.post("/properties/match")
def match_properties(request: PropertyMatchRequest):
    try:
        matching_properties = find_matching_properties(
            suburb=request.suburb,
            state=request.state,
            property_type=request.property_type,
            budget_min=request.budget_min,
            budget_max=request.budget_max,
            min_bedrooms=request.min_bedrooms,
            min_bathrooms=request.min_bathrooms,
            postcode=request.postcode,
        )

        return jsonable_encoder({
            "message": "Property matching completed successfully",
            "total_matches": len(matching_properties),
            "buyer_requirements": request.model_dump(),
            "matched_properties": matching_properties,
        })

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to match properties.",
        )


@app.post("/properties/match-confirmed")
def match_confirmed_properties(
    request: ConfirmedBuyerRequirements,
):
    requirements = request.requirements

    missing_fields = []

    if not requirements.suburb:
        missing_fields.append("suburb")

    if not requirements.state:
        missing_fields.append("state")

    if not requirements.property_type:
        missing_fields.append("property_type")

    if requirements.budget_min is None:
        missing_fields.append("budget_min")

    if requirements.budget_max is None:
        missing_fields.append("budget_max")

    if missing_fields:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Some required buyer details are missing.",
                "missing_fields": missing_fields,
            },
        )

    try:
        matching_properties = find_matching_properties(
            suburb=requirements.suburb,
            state=requirements.state,
            property_type=requirements.property_type,
            budget_min=requirements.budget_min,
            budget_max=requirements.budget_max,
            min_bedrooms=requirements.min_bedrooms,
            min_bathrooms=requirements.min_bathrooms,
            postcode=requirements.postcode,
        )

        return jsonable_encoder({
            "message": "Agent-confirmed property matching completed successfully",
            "agent_confirmed": True,
            "total_matches": len(matching_properties),
            "buyer_requirements": requirements.model_dump(),
            "matched_properties": matching_properties,
        })

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to match agent-confirmed buyer requirements.",
        )


@app.post("/properties/match-by-lead")
def match_properties_by_buyer_lead(
    request: ConfirmedBuyerLeadMatchRequest,
):
    try:
        lead = get_buyer_lead_by_id(request.lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer lead not found.",
            )

        record = get_confirmed_buyer_requirements(request.lead_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="No agent-confirmed requirements found for this buyer.",
            )

        requirements = record["requirements"]

        required_fields = [
            "suburb",
            "state",
            "property_type",
            "budget_min",
            "budget_max",
        ]

        missing_fields = [
            field
            for field in required_fields
            if requirements.get(field) is None
        ]

        if missing_fields:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Some essential buyer requirements are missing.",
                    "missing_fields": missing_fields,
                },
            )

        matches = find_matching_properties(
            suburb=requirements["suburb"],
            state=requirements["state"],
            property_type=requirements["property_type"],
            budget_min=requirements["budget_min"],
            budget_max=requirements["budget_max"],
            min_bedrooms=requirements.get("min_bedrooms", 0),
            min_bathrooms=requirements.get("min_bathrooms", 0),
            postcode=requirements.get("postcode"),
        )

        return jsonable_encoder({
            "message": "Property matching completed using agent-confirmed requirements.",
            "lead_id": str(request.lead_id),
            "agent_confirmed": record["agent_confirmed"],
            "matches_found": len(matches),
            "matches": matches,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("MATCH PROPERTIES BY LEAD ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to match properties for this buyer.",
        )


@app.post("/viewings", status_code=status.HTTP_201_CREATED)
def create_viewing(request: ViewingRequestCreate):
    """Create a viewing request for an existing buyer and property."""

    try:
        lead = get_lead_by_id(request.lead_id)

        if lead is None:
            raise HTTPException(
                status_code=404,
                detail="Customer lead not found.",
            )

        if lead["lead_type"] != "buyer":
            raise HTTPException(
                status_code=400,
                detail="Viewing requests can only be created for buyer leads.",
            )

        property_record = get_property_by_id(request.property_id)

        if property_record is None:
            raise HTTPException(
                status_code=404,
                detail="Property not found.",
            )

        if property_record["listing_status"] != "available":
            raise HTTPException(
                status_code=400,
                detail="This sample property is not currently available for viewing requests.",
            )

        viewing = create_viewing_request(
            lead_id=request.lead_id,
            property_id=request.property_id,
            requested_date=request.requested_date,
            customer_notes=request.customer_notes,
        )

        return jsonable_encoder({
            "message": "Viewing request created successfully.",
            "viewing": viewing,
        })

    except HTTPException:
        raise

    except DuplicateViewingError:
        raise HTTPException(
            status_code=409,
            detail="A viewing request already exists for this buyer, property, and appointment time.",
        )

    except ViewingConflictError:
        raise HTTPException(
            status_code=409,
            detail="This property already has a viewing scheduled within the 60-minute appointment window.",
        )

    except Exception as error:
        print("CREATE VIEWING ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to create viewing request.",
        )


@app.get("/viewings")
def list_viewings():
    """Retrieve all viewing requests."""

    try:
        viewings = get_viewing_requests()

        return jsonable_encoder({
            "total_viewings": len(viewings),
            "viewings": viewings,
        })

    except Exception as error:
        print("GET VIEWINGS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve viewing requests.",
        )


@app.get("/viewings/{viewing_id}")
def get_viewing_details(viewing_id: UUID):
    """Retrieve one viewing request."""

    try:
        viewing = get_viewing_request_by_id(viewing_id)

        if viewing is None:
            raise HTTPException(
                status_code=404,
                detail="Viewing request not found.",
            )

        return jsonable_encoder({
            "message": "Viewing request retrieved successfully.",
            "viewing": viewing,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET VIEWING DETAILS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve viewing request.",
        )


@app.get("/viewings/{viewing_id}/activities")
def get_viewing_activity_history(viewing_id: UUID):
    """Retrieve the activity history for one viewing request."""

    try:
        viewing = get_viewing_request_by_id(viewing_id)

        if viewing is None:
            raise HTTPException(
                status_code=404,
                detail="Viewing request not found.",
            )

        activities = get_viewing_activities(viewing_id)

        return jsonable_encoder({
            "message": "Viewing activity history retrieved successfully.",
            "viewing_id": str(viewing_id),
            "total_activities": len(activities),
            "activities": activities,
        })

    except HTTPException:
        raise

    except Exception as error:
        print("GET VIEWING ACTIVITIES ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve viewing activity history.",
        )


@app.patch("/viewings/{viewing_id}/status")
def change_viewing_status(
    viewing_id: UUID,
    update: ViewingStatusUpdate,
):
    """Update viewing status and record its activity atomically."""

    try:
        result = update_viewing_status_with_activity(
            viewing_id=viewing_id,
            new_status=update.status,
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Viewing request not found.",
            )

        return jsonable_encoder({
            "message": "Viewing request status updated successfully.",
            "viewing": result["viewing"],
            "previous_status": result["previous_status"],
            "activity_recorded": result["activity_recorded"],
            "activity": result["activity"],
        })

    except HTTPException:
        raise

    except InvalidViewingStatusTransitionError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )

    except Exception as error:
        print("UPDATE VIEWING STATUS ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Unable to update viewing request status and record its activity.",
        )
