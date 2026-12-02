
import json
import csv
import io
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import urllib.error
import urllib.request

import streamlit as st


API_BASE_URL = "http://127.0.0.1:8000"

def format_melbourne_datetime(value):
    """Convert a stored UTC timestamp into Melbourne local time."""

    if not value:
        return "Date unavailable"

    try:
        parsed_datetime = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        # Database timestamps are stored as UTC without timezone labels.
        if parsed_datetime.tzinfo is None:
            parsed_datetime = parsed_datetime.replace(
                tzinfo=ZoneInfo("UTC")
            )

        melbourne_datetime = parsed_datetime.astimezone(
            ZoneInfo("Australia/Melbourne")
        )

        return melbourne_datetime.strftime(
            "%d %b %Y, %I:%M %p %Z"
        )

    except (ValueError, AttributeError):
        return "Invalid date"


def get_api_data(endpoint):
    """Retrieve information from the EstateFlow API."""

    request = urllib.request.Request(
        f"{API_BASE_URL}{endpoint}",
        headers={"Accept": "application/json"},
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        try:
            details = error.read().decode("utf-8")
        except Exception:
            details = str(error)

        st.error(f"API request failed: HTTP {error.code}: {details}")
        return None

    except (urllib.error.URLError, TimeoutError):
        st.error("Unable to connect to the EstateFlow API.")
        return None

    except json.JSONDecodeError:
        st.error("The API returned an invalid response.")
        return None


def send_api_request(endpoint, method, payload):
    """Send an update or matching request to the API."""

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        f"{API_BASE_URL}{endpoint}",
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        try:
            details = json.loads(error.read().decode("utf-8"))
            detail_message = details.get(
                "detail",
                "An unexpected error occurred.",
            )
        except Exception:
            detail_message = "An unexpected error occurred."

        if error.code == 409:
            st.warning("This agent email is already registered.")

        elif error.code == 404:
            st.error("The requested record could not be found.")

        elif error.code == 422:
            st.error(
                f"Please check your submitted information: {detail_message}"
            )

        else:
            st.error(
                f"API request failed (HTTP {error.code}): {detail_message}"
            )

        return None

    except (urllib.error.URLError, TimeoutError):
        st.error("Unable to connect to the EstateFlow API.")
        return None

    except json.JSONDecodeError:
        st.error("The API returned an invalid response.")
        return None


st.set_page_config(
    page_title="EstateFlow AI",
    page_icon="🏡",
    layout="wide",
)


st.markdown(
    """
    <div style="
        background: linear-gradient(120deg, #17365D, #2874A6);
        padding: 28px 32px;
        border-radius: 12px;
        margin-bottom: 20px;
    ">
        <h1 style="color: white; margin: 0;">
            🏡 EstateFlow AI
        </h1>
        <p style="
            color: #E8F1FA;
            font-size: 17px;
            margin: 8px 0 0 0;
        ">
            Australian Real Estate Management Platform
        </p>
        <p style="
            color: #D1E3F3;
            font-size: 13px;
            margin: 5px 0 0 0;
        ">
            Lead Management · Property Inventory · Viewing Appointments
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.divider()


st.markdown(
    """
    Welcome to EstateFlow AI.

    Manage buyer and seller enquiries, review lead priorities,
    monitor property listings, and manage property viewing requests.
    """
)

st.divider()


# Retrieve information from the API.
leads_response = get_api_data("/leads")
properties_response = get_api_data("/properties")
viewings_response = get_api_data("/viewings")
agents_response = get_api_data("/agents")
follow_ups_response = get_api_data("/follow-ups")


# Sidebar
with st.sidebar:
    st.markdown("## 🏡 EstateFlow AI")
    st.caption("Australian Edition")

    st.divider()

    st.markdown("### System Information")
    st.write("**Backend API**")
    st.caption(API_BASE_URL)

    st.write("**Database**")
    st.caption("PostgreSQL")

    st.write("**AI Engine**")
    st.caption("Ollama · Qwen 3.5")

    st.divider()

    st.caption("Local Development Prototype")
    st.caption("Australian Real Estate CRM")

leads = leads_response.get("leads", []) if leads_response else []

agents = agents_response.get("agents", []) if agents_response else []

properties = (
    properties_response.get("properties", [])
    if properties_response
    else []
)

viewings = (
    viewings_response.get("viewings", [])
    if viewings_response
    else []
)

follow_ups = (
    follow_ups_response.get("follow_ups", [])
    if follow_ups_response
    else []
)

buyer_leads = [
    lead for lead in leads
    if lead.get("lead_type") == "buyer"
]

seller_leads = [
    lead for lead in leads
    if lead.get("lead_type") == "seller"
]

new_leads_count = sum(
    1 for lead in leads
    if lead.get("status") == "new"
)

contacted_leads_count = sum(
    1 for lead in leads
    if lead.get("status") == "contacted"
)

qualified_leads_count = sum(
    1 for lead in leads
    if lead.get("status") == "qualified"
)

closed_leads_count = sum(
    1 for lead in leads
    if lead.get("status") == "closed"
)

qualified_or_closed_leads = (
    qualified_leads_count + closed_leads_count
)

st.markdown("#### Lead pipeline performance")

pipeline_col1, pipeline_col2, pipeline_col3, pipeline_col4 = st.columns(4)

pipeline_col1.metric(
    "Awaiting contact",
    new_leads_count
)

pipeline_col2.metric(
    "Contacted",
    contacted_leads_count
)

pipeline_col3.metric(
    "Qualified",
    qualified_leads_count
)

pipeline_col4.metric(
    "Closed",
    closed_leads_count
)
lead_conversion_rate = (
    qualified_or_closed_leads / len(leads) * 100
    if leads else 0
)

available_properties = [
    prop for prop in properties
    if prop.get("listing_status") == "available"
]

confirmed_viewings = [
    viewing for viewing in viewings
    if viewing.get("status") == "confirmed"
]

requested_viewings = [
    viewing for viewing in viewings
    if viewing.get("status") == "requested"
]


# Dashboard summary.
st.markdown("### Business at a glance")
st.caption(
    "A quick overview of leads, property availability, "
    "and viewing activity."
)
col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Leads", len(leads))
col2.metric("Buyer Leads", len(buyer_leads))
col3.metric("Seller Leads", len(seller_leads))
col4.metric("Available Properties", len(available_properties))
col5.metric("Viewing Requests", len(viewings))


st.divider()


tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "Lead Management",
        "Property Inventory",
        "Viewing Appointments",
        "Business Reports",
        "Agent Productivity",
        "Follow-Up Management",
    ]
)



# ============================================================
# LEADS TAB
# ============================================================

with tab1:
    st.subheader("Customer Leads")

    with st.expander("Assign or reassign a customer lead"):
        active_agents = [
            agent for agent in agents
            if agent.get("is_active", True)
        ]

        if not leads:
            st.info("There are no customer leads to assign.")

        elif not active_agents:
            st.info("Register an active agent before assigning leads.")

        else:
            lead_options = {}

            for lead in leads:
                lead_id = lead.get("lead_id")
                label = (
                    f"{lead.get('customer_name')} — "
                    f"{lead.get('suburb')} "
                    f"({str(lead_id)[-8:]})"
                )
                lead_options[label] = lead

            agent_options = {"Unassigned": None}

            for agent in active_agents:
                label = (
                    f"{agent.get('agent_name')} — "
                    f"{agent.get('agent_email')}"
                )
                agent_options[label] = str(agent.get("agent_id"))

            with st.form("lead_assignment_form"):
                selected_lead_label = st.selectbox(
                    "Select customer",
                    list(lead_options.keys()),
                )

                selected_lead = lead_options[selected_lead_label]
                current_agent_id = selected_lead.get(
                    "assigned_agent_id"
                )

                agent_labels = list(agent_options.keys())

                current_agent_label = next(
                    (
                        label for label, agent_id in agent_options.items()
                        if agent_id is not None
                        and str(agent_id) == str(current_agent_id)
                    ),
                    "Unassigned",
                )

                selected_agent_label = st.selectbox(
                    "Assign to agent",
                    agent_labels,
                    index=agent_labels.index(current_agent_label),
                )

                save_assignment = st.form_submit_button(
                    "Save Agent Assignment",
                    use_container_width=True,
                )

            if save_assignment:
                assignment_response = send_api_request(
                    f"/leads/{selected_lead['lead_id']}/assignment",
                    "PATCH",
                    {
                        "assigned_agent_id": agent_options[
                            selected_agent_label
                        ]
                    },
                )

                if assignment_response is not None:
                    st.session_state["assignment_success_message"] = (
                        "Customer lead assignment updated successfully!"
                    )
                    st.rerun()

    assignment_message = st.session_state.pop(
        "assignment_success_message",
        None,
    )

    if assignment_message:
        st.success(assignment_message)

    if leads:

        st.markdown("#### Find a customer")

        search_text = st.text_input(
            "Search by customer name, email, suburb or postcode",
            placeholder="Example: Alex, Richmond or 3121",
        )

        filter_col1, filter_col2, filter_col3 = st.columns(3)

        with filter_col1:
            lead_type_filter = st.selectbox(
                "Lead type",
                ["All", "Buyer", "Seller"],
            )

        with filter_col2:
            status_filter = st.selectbox(
                "Lead status",
                ["All", "New", "Contacted", "Qualified", "Closed"],
            )

        with filter_col3:
            state_filter = st.selectbox(
                "Australian state",
                ["All", "NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT"],
            )

        filtered_leads = []

        for lead in leads:
            searchable_text = " ".join([
                str(lead.get("customer_name") or ""),
                str(lead.get("customer_email") or ""),
                str(lead.get("suburb") or ""),
                str(lead.get("postcode") or ""),
            ]).lower()

            if search_text.strip().lower() not in searchable_text:
                continue

            if (
                lead_type_filter != "All"
                and lead.get("lead_type") != lead_type_filter.lower()
            ):
                continue

            if (
                status_filter != "All"
                and lead.get("status") != status_filter.lower()
            ):
                continue

            if (
                state_filter != "All"
                and lead.get("state") != state_filter
            ):
                continue

            filtered_leads.append(lead)

        st.caption(
            f"Showing {len(filtered_leads)} of {len(leads)} customer leads."
        )

        if filtered_leads:
            lead_rows = []

            for lead in filtered_leads:
                lead_rows.append({
                    "Customer": lead.get("customer_name"),
                    "Email": lead.get("customer_email"),
                    "Lead Type": lead.get("lead_type"),
                    "Suburb": lead.get("suburb"),
                    "State": lead.get("state"),
                    "Postcode": lead.get("postcode"),
                    "Property Type": lead.get("property_type"),
                    "Status": lead.get("status"),
                })

            st.dataframe(
                lead_rows,
                use_container_width=True,
                hide_index=True,
            )

            # Export filtered leads to CSV
            csv_buffer = io.StringIO()

            csv_writer = csv.DictWriter(
                csv_buffer,
                fieldnames=lead_rows[0].keys()
            )

            csv_writer.writeheader()
            csv_writer.writerows(lead_rows)

            st.download_button(
                label="Download Lead Report (CSV)",
                data=csv_buffer.getvalue().encode("utf-8-sig"),
                file_name="estateflow_lead_report.csv",
                mime="text/csv",
            )

            st.divider()
            st.subheader("Customer Details")

            lead_options = {
                f"{lead.get('customer_name')} — "
                f"{lead.get('suburb')} "
                f"({lead.get('status')})": lead.get("lead_id")
                for lead in filtered_leads
            }

            selected_label = st.selectbox(
                "Select a customer",
                list(lead_options.keys()),
            )

            selected_lead_id = lead_options[selected_label]

            if selected_lead_id:
                lead_detail_response = get_api_data(
                    f"/leads/{selected_lead_id}"
                )

                if lead_detail_response:
                    lead_detail = lead_detail_response.get("lead", {})

                    detail_col1, detail_col2 = st.columns(2)

                    with detail_col1:
                        st.markdown("#### Customer information")

                        st.write(
                            f"**Name:** {lead_detail.get('customer_name')}"
                        )
                        st.write(
                            f"**Email:** {lead_detail.get('customer_email')}"
                        )
                        st.write(
                            f"**Lead type:** {lead_detail.get('lead_type')}"
                        )
                        st.write(
                            f"**Location:** "
                            f"{lead_detail.get('suburb')}, "
                            f"{lead_detail.get('state')} "
                            f"{lead_detail.get('postcode')}"
                        )

                    with detail_col2:
                        st.markdown("#### Property requirements")

                        st.write(
                            f"**Property type:** "
                            f"{lead_detail.get('property_type') or 'Not specified'}"
                        )
                        st.write(
                            f"**Minimum budget:** "
                            f"AUD {lead_detail.get('budget_min') or 'Not specified'}"
                        )
                        st.write(
                            f"**Maximum budget:** "
                            f"AUD {lead_detail.get('budget_max') or 'Not specified'}"
                        )
                        st.write(
                            f"**Timeframe:** "
                            f"{lead_detail.get('buying_or_selling_timeframe') or 'Not specified'}"
                        )

                    st.markdown("#### Original customer enquiry")

                    st.info(
                        lead_detail.get(
                            "customer_message",
                            "No enquiry message available.",
                        )
                    )

                    st.divider()

                    st.markdown("#### Lead priority")

                    if st.button(
                        "Calculate priority score",
                        key=f"score_{selected_lead_id}",
                    ):
                        score_response = get_api_data(
                            f"/leads/{selected_lead_id}/score"
                        )

                        if score_response:
                            st.session_state[
                                f"score_result_{selected_lead_id}"
                            ] = score_response

                    score_result = st.session_state.get(
                        f"score_result_{selected_lead_id}"
                    )

                    if score_result:
                        score_col1, score_col2 = st.columns(2)

                        score_col1.metric(
                            "Priority score",
                            f"{score_result.get('score')}/"
                            f"{score_result.get('maximum_score')}",
                        )

                        score_col2.metric(
                            "Priority",
                            score_result.get("priority", "").upper(),
                        )

                        st.write("Reasons:")

                        for reason in score_result.get("reasons", []):
                            st.write(f"- {reason}")

                        st.caption(score_result.get("disclaimer", ""))

                    st.divider()

                    st.markdown("#### Update lead status")

                    current_status = lead_detail.get("status", "new")

                    status_options = [
                        "new",
                        "contacted",
                        "qualified",
                        "closed",
                    ]

                    selected_status = st.selectbox(
                        "New status",
                        status_options,
                        index=status_options.index(current_status),
                        key=f"status_{selected_lead_id}",
                    )

                    if st.button(
                        "Save status update",
                        key=f"save_status_{selected_lead_id}",
                        disabled=selected_status == current_status,
                    ):
                        update_response = send_api_request(
                            f"/leads/{selected_lead_id}/status",
                            "PATCH",
                            {"status": selected_status},
                        )

                        if update_response:
                            st.success(
                                "Lead status updated and activity recorded."
                            )
                            st.rerun()

                    st.divider()

                    st.markdown("#### Property matching")

                    st.write(
                        "Find available properties using buyer requirements "
                        "that have been saved after agent confirmation."
                    )

                    if lead_detail.get("lead_type") == "buyer":
                        if st.button(
                            "Find Matching Properties",
                            key=f"match_{selected_lead_id}",
                        ):
                            match_response = send_api_request(
                                "/properties/match-by-lead",
                                "POST",
                                {"lead_id": selected_lead_id},
                            )

                            if match_response:
                                st.session_state[
                                    f"match_result_{selected_lead_id}"
                                ] = match_response

                        match_result = st.session_state.get(
                            f"match_result_{selected_lead_id}"
                        )

                        if match_result:
                            matches = match_result.get("matches", [])

                            st.write(
                                f"**Matching properties found:** "
                                f"{match_result.get('matches_found', 0)}"
                            )

                            if matches:
                                for index, prop in enumerate(matches, start=1):
                                    with st.container(border=True):
                                        st.markdown(
                                            f"**Match {index}: "
                                            f"{prop.get('address')}**"
                                        )

                                        price = prop.get("price_aud")

                                        if price is not None:
                                            st.markdown(
                                                f"**AUD ${price:,.0f}**"
                                            )

                                        st.write(
                                            f"{prop.get('suburb')}, "
                                            f"{prop.get('state')} "
                                            f"{prop.get('postcode')}"
                                        )

                                        st.write(
                                            f"{prop.get('bedrooms')} bedrooms | "
                                            f"{prop.get('bathrooms')} bathrooms | "
                                            f"{prop.get('property_type')}"
                                        )

                                        st.caption(
                                            f"Inventory status: "
                                            f"{prop.get('listing_status')}"
                                        )

                                st.caption(
                                    "Matches are based on saved, "
                                    "agent-confirmed requirements and the "
                                    "local sample property inventory. "
                                    "Verify current availability before "
                                    "making representations to customers."
                                )

                            else:
                                st.info(
                                    "No properties currently match the "
                                    "confirmed buyer requirements."
                                )

                    else:
                        st.info(
                            "Property matching is currently available "
                            "for buyer leads only."
                        )

                    st.divider()

                    st.markdown("#### Customer activity history")

                    activity_response = get_api_data(
                        f"/leads/{selected_lead_id}/activities"
                    )

                    if activity_response:
                        activities = activity_response.get("activities", [])

                        st.caption(
                            f"{len(activities)} recorded activities"
                        )

                        if activities:
                            for activity in activities:
                                with st.container(border=True):
                                    st.write(
                                        f"**{activity.get('activity_type')}**"
                                    )
                                    st.write(activity.get("description"))
                                    st.caption(
                                        activity.get("created_at", "")
                                    )
                        else:
                            st.info("No activity history is available yet.")

        else:
            st.info("No leads match your search or selected filters.")

    else:
        st.info("No lead records were returned by the API.")


# ============================================================
# PROPERTIES TAB
# ============================================================

with tab2:
    st.subheader("Property Inventory")

    if properties:
        property_rows = []

        for prop in properties:
            property_rows.append({
                "Address": prop.get("address"),
                "Suburb": prop.get("suburb"),
                "State": prop.get("state"),
                "Type": prop.get("property_type"),
                "Bedrooms": prop.get("bedrooms"),
                "Bathrooms": prop.get("bathrooms"),
                "Price (AUD)": prop.get("price_aud"),
                "Status": prop.get("listing_status"),
            })

        st.dataframe(
            property_rows,
            use_container_width=True,
            hide_index=True,
        )

        # Export property inventory to CSV
        property_csv_buffer = io.StringIO()

        property_csv_writer = csv.DictWriter(
            property_csv_buffer,
            fieldnames=property_rows[0].keys()
        )

        property_csv_writer.writeheader()
        property_csv_writer.writerows(property_rows)

        st.download_button(
            label="Download Property Inventory (CSV)",
            data=property_csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="estateflow_property_inventory.csv",
            mime="text/csv",
        )

    else:
        st.info("No property records were returned by the API.")


# ============================================================
# VIEWINGS TAB
# ============================================================

with tab3:
    st.subheader("Property Viewing Management")

    viewing_col1, viewing_col2, viewing_col3 = st.columns(3)

    viewing_col1.metric("Total Requests", len(viewings))
    viewing_col2.metric("Awaiting Review", len(requested_viewings))
    viewing_col3.metric("Confirmed", len(confirmed_viewings))

    st.divider()

    st.markdown("#### Viewing Requests")

    if viewings:
        viewing_rows = []

        for viewing in viewings:
            viewing_rows.append({
                "Customer": viewing.get("customer_name"),
                "Email": viewing.get("customer_email"),
                "Property": viewing.get("address"),
                "Suburb": viewing.get("suburb"),
                "Requested Date": format_melbourne_datetime(
    viewing.get("requested_date")
),
                "Status": viewing.get("status"),
            })

        st.dataframe(
            viewing_rows,
            use_container_width=True,
            hide_index=True,
        )

        # Export viewing appointments to CSV
        viewing_csv_buffer = io.StringIO()

        viewing_csv_writer = csv.DictWriter(
            viewing_csv_buffer,
            fieldnames=viewing_rows[0].keys()
        )

        viewing_csv_writer.writeheader()
        viewing_csv_writer.writerows(viewing_rows)

        st.download_button(
            label="Download Viewing Report (CSV)",
            data=viewing_csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="estateflow_viewing_report.csv",
            mime="text/csv",
        )

        st.divider()

        st.markdown("#### Manage a viewing request")

        viewing_options = {
            (
                f"{viewing.get('customer_name')} — "
                f"{viewing.get('address')} — "
                f"{format_melbourne_datetime(viewing.get('requested_date'))} "
                f"({viewing.get('status')})"
            ): viewing.get("viewing_id")
            for viewing in viewings
        }

        selected_viewing_label = st.selectbox(
            "Select a viewing request",
            list(viewing_options.keys()),
        )

        selected_viewing_id = viewing_options[selected_viewing_label]

        selected_viewing = next(
            (
                viewing for viewing in viewings
                if viewing.get("viewing_id") == selected_viewing_id
            ),
            None,
        )

        if selected_viewing:
            with st.container(border=True):
                st.markdown("#### Viewing details")

                st.write(
                    f"**Customer:** "
                    f"{selected_viewing.get('customer_name')}"
                )
                st.write(
                    f"**Email:** "
                    f"{selected_viewing.get('customer_email')}"
                )
                st.write(
                    f"**Property:** "
                    f"{selected_viewing.get('address')}"
                )
                st.write(
                    f"**Location:** "
                    f"{selected_viewing.get('suburb')}, "
                    f"{selected_viewing.get('state')} "
                    f"{selected_viewing.get('postcode')}"
                )

                price = selected_viewing.get("price_aud")

                if price is not None:
                    st.write(f"**Property price:** AUD ${price:,.0f}")

                st.write(
                    f"**Requested date and time:** "
                    f"{format_melbourne_datetime(selected_viewing.get('requested_date'))}"
                )
                st.write(
                    f"**Customer notes:** "
                    f"{selected_viewing.get('customer_notes') or 'No notes provided.'}"
                )
                st.write(
                    f"**Current status:** "
                    f"{selected_viewing.get('status')}"
                )

            st.markdown("#### Update viewing status")

            viewing_status_options = [
                "requested",
                "confirmed",
                "completed",
                "cancelled",
            ]

            current_viewing_status = selected_viewing.get(
                "status",
                "requested",
            )

            selected_viewing_status = st.selectbox(
                "New viewing status",
                viewing_status_options,
                index=viewing_status_options.index(
                    current_viewing_status
                ),
                key=f"viewing_status_{selected_viewing_id}",
            )

            if st.button(
                "Save Viewing Status",
                key=f"save_viewing_{selected_viewing_id}",
                disabled=(
                    selected_viewing_status == current_viewing_status
                ),
            ):
                viewing_update_response = send_api_request(
                    f"/viewings/{selected_viewing_id}/status",
                    "PATCH",
                    {"status": selected_viewing_status},
                )

                if viewing_update_response:
                    st.success(
                        "Viewing request status updated and history recorded."
                    )
                    st.rerun()

            st.divider()

            # Viewing activity history.
            st.markdown("#### Viewing Activity History")

            if st.button(
                "Refresh Viewing History",
                key=f"refresh_viewing_history_{selected_viewing_id}",
            ):
                st.session_state[
                    f"refresh_history_{selected_viewing_id}"
                ] = True

            history_response = get_api_data(
                f"/viewings/{selected_viewing_id}/activities"
            )

            if history_response:
                activities = history_response.get("activities", [])

                st.caption(
                    f"{history_response.get('total_activities', 0)} "
                    "recorded status changes"
                )

                if activities:
                    history_rows = []

                    for activity in activities:
                        history_rows.append({
                            "Previous Status": activity.get("old_status"),
                            "New Status": activity.get("new_status"),
                            "Changed At": activity.get("changed_at"),
                            "Activity ID": activity.get("activity_id"),
                        })

                    st.dataframe(
                        history_rows,
                        use_container_width=True,
                        hide_index=True,
                    )

                    for activity in activities:
                        with st.container(border=True):
                            st.write(
                                f"**{activity.get('old_status')} "
                                f"→ {activity.get('new_status')}**"
                            )
                            st.caption(
                                f"Changed at: {activity.get('changed_at')}"
                            )
                else:
                    st.info(
                        "No status changes have been recorded "
                        "for this viewing request yet."
                    )

    else:
        st.info(
            "There are currently no viewing requests. "
            "Create one through the API to see it here."
        )

    st.caption(
        "Viewing statuses are managed manually by the agent. "
        "Changing a status does not send customer notifications "
        "or guarantee an appointment. Activity history records "
        "status changes but does not identify an authenticated agent."
    )


# ============================================================
# REPORTS TAB
# ============================================================

with tab4:
    st.subheader("Business Overview")

    st.markdown("#### Reporting period")

    reporting_period = st.selectbox(
        "Select viewing date range",
        [
            "All dates",
            "Last 30 days",
            "Custom date range",
        ],
        key="reporting_period",
    )

    today = datetime.now(ZoneInfo("Australia/Melbourne")).date()

    if reporting_period == "Last 30 days":
        report_start_date = today - timedelta(days=29)
        report_end_date = today

    elif reporting_period == "Custom date range":
        date_col1, date_col2 = st.columns(2)

        report_start_date = date_col1.date_input(
            "Start date",
            value=today - timedelta(days=29),
            key="report_start_date",
        )

        report_end_date = date_col2.date_input(
            "End date",
            value=today,
            key="report_end_date",
        )

        if report_start_date > report_end_date:
            st.error("Start date cannot be later than end date.")

    else:
        report_start_date = None
        report_end_date = None

    if (
        report_start_date is not None
        and report_end_date is not None
        and report_start_date <= report_end_date
    ):
        filtered_viewings = []

        for viewing in viewings:
            requested_date = viewing.get("requested_date")

            try:
                viewing_date = datetime.fromisoformat(
                    requested_date.replace("Z", "+00:00")
                ).date()

                if report_start_date <= viewing_date <= report_end_date:
                    filtered_viewings.append(viewing)

            except (ValueError, AttributeError):
                continue

    elif reporting_period == "All dates":
        filtered_viewings = viewings

    else:
        filtered_viewings = []

    st.caption(
        f"Showing {len(filtered_viewings)} of {len(viewings)} "
        "viewing appointments for the selected period."
    )

    # Lead distribution
    st.markdown("#### Lead distribution")

    report_col1, report_col2, report_col3 = st.columns(3)

    report_col1.metric("Buyer enquiries", len(buyer_leads))
    report_col2.metric("Seller enquiries", len(seller_leads))

    qualified_leads = [
        lead for lead in leads
        if lead.get("status") == "qualified"
    ]

    report_col3.metric("Qualified leads", len(qualified_leads))

    st.metric(
        "Lead conversion rate",
        f"{lead_conversion_rate:.1f}%",
        help="Percentage of leads with a qualified or closed status."
    )

    # Lead status chart
    st.markdown("#### Lead performance overview")

    lead_col1, lead_col2 = st.columns(2)

    buyer_leads = [
        lead for lead in leads
        if lead.get("lead_type") == "buyer"
    ]

    seller_leads = [
        lead for lead in leads
        if lead.get("lead_type") == "seller"
    ]

    qualified_leads = [
        lead for lead in leads
        if lead.get("status") == "qualified"
    ]

    qualified_percentage = (
        len(qualified_leads) / len(leads) * 100
        if leads else 0
    )

    lead_col1.metric(
        "Buyer enquiries",
        len(buyer_leads)
    )

    lead_col2.metric(
        "Seller enquiries",
        len(seller_leads)
    )

    lead_col3, lead_col4 = st.columns(2)

    lead_col3.metric(
        "Qualified leads",
        len(qualified_leads)
    )

    lead_col4.metric(
        "Qualified lead rate",
        f"{qualified_percentage:.1f}%"
    )

    st.markdown("#### Buyer versus seller enquiries")

    lead_type_counts = {
        "Buyer": len(buyer_leads),
        "Seller": len(seller_leads),
    }

    st.bar_chart(
        lead_type_counts,
        x_label="Lead type",
        y_label="Number of leads",
    )

    st.markdown("#### Leads by Australian state")

    state_counts = {}

    for lead in leads:
        state = lead.get("state", "Unknown")
        state_counts[state] = state_counts.get(state, 0) + 1

    st.bar_chart(
        state_counts,
        x_label="Australian state",
        y_label="Number of leads",
    )

    st.markdown("#### Lead status breakdown")

    lead_status_counts = {
        status: sum(
            1 for lead in leads
            if lead.get("status") == status
        )
        for status in ["new", "contacted", "qualified", "closed"]
    }

    st.bar_chart(
        lead_status_counts,
        x_label="Lead status",
        y_label="Number of leads",
    )

    st.markdown("#### Lead status summary")

    lead_status_summary = []

    for status, count in lead_status_counts.items():
        percentage = (
            count / len(leads) * 100
            if leads else 0
        )

        lead_status_summary.append({
            "Lead status": status.title(),
            "Number of leads": count,
            "Percentage": f"{percentage:.1f}%"
        })

    st.dataframe(
        lead_status_summary,
        use_container_width=True,
        hide_index=True
    )

    # Property inventory
    st.divider()

    st.markdown("#### Property performance overview")

    performance_col1, performance_col2 = st.columns(2)

    average_listing_price = (
        sum(prop.get("price_aud", 0) for prop in properties)
        / len(properties)
        if properties else 0
    )

    average_available_price = (
        sum(prop.get("price_aud", 0) for prop in available_properties)
        / len(available_properties)
        if available_properties else 0
    )

    performance_col1.metric(
        "Average listing price",
        f"AUD ${average_listing_price:,.0f}"
    )

    performance_col2.metric(
        "Average available price",
        f"AUD ${average_available_price:,.0f}"
    )

    st.markdown("#### Property type breakdown")

    property_type_counts = {
        property_type: sum(
            1 for prop in properties
            if prop.get("property_type") == property_type
        )
        for property_type in ["house", "townhouse", "apartment", "unit"]
    }

    st.bar_chart(
        property_type_counts,
        x_label="Property type",
        y_label="Number of properties",
    )

    st.markdown("#### Listings by suburb")

    suburb_counts = {}

    for prop in properties:
        suburb = prop.get("suburb", "Unknown")
        suburb_counts[suburb] = suburb_counts.get(suburb, 0) + 1

    st.bar_chart(
        suburb_counts,
        x_label="Suburb",
        y_label="Number of properties",
    )

    st.markdown("#### Property inventory")

    report_col4, report_col5 = st.columns(2)

    report_col4.metric("Total properties", len(properties))
    report_col5.metric("Available properties", len(available_properties))

    property_status_counts = {
        status: sum(
            1 for prop in properties
            if prop.get("listing_status") == status
        )
        for status in ["available", "under_offer", "sold"]
    }

    sold_properties = [
        prop for prop in properties
        if prop.get("listing_status") == "sold"
    ]

    st.metric("Sold properties", len(sold_properties))

    st.markdown("#### Property listing status breakdown")

    st.bar_chart(
        property_status_counts,
        x_label="Listing status",
        y_label="Number of properties",
    )

    st.markdown("#### Property status summary")

    property_status_summary = []

    for status, count in property_status_counts.items():
        percentage = (
            count / len(properties) * 100
            if properties else 0
        )

        property_status_summary.append({
            "Listing status": status.replace("_", " ").title(),
            "Number of properties": count,
            "Percentage": f"{percentage:.1f}%"
        })

    st.dataframe(
        property_status_summary,
        use_container_width=True,
        hide_index=True
    )


    # Viewing activity
    st.divider()

    st.markdown("#### Viewing activity")

    filtered_confirmed_viewings = [
        viewing for viewing in filtered_viewings
        if viewing.get("status") == "confirmed"
    ]

    report_col6, report_col7 = st.columns(2)

    report_col6.metric(
        "Viewing requests",
        len(filtered_viewings)
    )

    report_col7.metric(
        "Confirmed viewings",
        len(filtered_confirmed_viewings)
    )

    viewing_status_counts = {
        status: sum(
            1 for viewing in filtered_viewings
            if viewing.get("status") == status
        )
        for status in ["requested", "confirmed", "completed", "cancelled"]
    }

    st.markdown("#### Viewing appointment status breakdown")

    st.bar_chart(
        viewing_status_counts,
        x_label="Viewing status",
        y_label="Number of appointments",
    )

    st.markdown("#### Viewing appointment status summary")

    viewing_status_summary = []

    for status, count in viewing_status_counts.items():
        percentage = (
            count / len(filtered_viewings) * 100
            if filtered_viewings else 0
        )

        viewing_status_summary.append({
            "Viewing status": status.title(),
            "Number of appointments": count,
            "Percentage": f"{percentage:.1f}%"
        })

    st.dataframe(
        viewing_status_summary,
        use_container_width=True,
        hide_index=True
    )


    # Data Export Centre
    st.divider()

    st.markdown("#### Data Export Centre")
    st.caption(
        "Download business records as CSV files for reporting "
        "and further analysis."
    )

    def create_csv_export(records):
        output = io.StringIO()

        if records:
            fieldnames = sorted({
                key
                for record in records
                for key in record.keys()
            })

            writer = csv.DictWriter(
                output,
                fieldnames=fieldnames,
                extrasaction="ignore"
            )

            writer.writeheader()

            for record in records:
                row = {}

                for key in fieldnames:
                    value = record.get(key)

                    if isinstance(value, (dict, list)):
                        value = json.dumps(value, ensure_ascii=False)

                    row[key] = value

                writer.writerow(row)

        else:
            output.write("No records available\n")

        return output.getvalue()

    export_col1, export_col2, export_col3 = st.columns(3)

    with export_col1:
        st.download_button(
            label="Download All Leads (CSV)",
            data=create_csv_export(leads),
            file_name="estateflow_all_leads.csv",
            mime="text/csv",
            key="export_all_leads",
        )

    with export_col2:
        st.download_button(
            label="Download All Properties (CSV)",
            data=create_csv_export(properties),
            file_name="estateflow_all_properties.csv",
            mime="text/csv",
            key="export_all_properties",
        )

    with export_col3:
        st.download_button(
            label="Download All Viewings (CSV)",
            data=create_csv_export(viewings),
            file_name="estateflow_all_viewings.csv",
            mime="text/csv",
            key="export_all_viewings",
        )

# ============================================================
# AGENT PRODUCTIVITY
# ============================================================

with tab5:
    st.subheader("Agent Management")

    with st.expander("➕ Register a New Agent", expanded=False):
        with st.form("register_agent_form"):
            new_agent_name = st.text_input(
                "Agent Name",
                placeholder="e.g. James Wilson",
            )

            new_agent_email = st.text_input(
                "Agent Email",
                placeholder="e.g. james.wilson@example.com",
            )

            register_agent_button = st.form_submit_button(
                "Register Agent",
                use_container_width=True,
            )

        if register_agent_button:
            if not new_agent_name.strip() or not new_agent_email.strip():
                st.warning("Please enter both the agent name and email.")

            else:
                registration_result = send_api_request(
                    "/agents",
                    "POST",
                    {
                        "agent_name": new_agent_name.strip(),
                        "agent_email": new_agent_email.strip(),
                    },
                )

                if registration_result is not None:
                    st.success(
                        f"Agent {registration_result['agent_name']} "
                        "registered successfully!"
                    )
                    st.rerun()

    st.divider()

    st.subheader("Agent Productivity")
    st.caption(
        "Monitor agent lead performance and viewing appointment activity."
    )

    if agents_response is not None:
        agents = agents_response.get("agents", [])

        if agents:
            st.success(f"{len(agents)} registered agent(s) found.")

            agent_options = {
                f"{agent['agent_name']} ({agent['agent_email']})":
                agent["agent_id"]
                for agent in agents
            }

            selected_agent = st.selectbox(
                "Select an agent",
                list(agent_options.keys()),
                key="selected_productivity_agent",
            )

            selected_agent_id = agent_options[selected_agent]

            productivity_response = get_api_data(
                f"/agents/{selected_agent_id}/productivity"
            )

            if productivity_response is None:
                st.error("Unable to retrieve this agent's productivity report.")

            else:
                lead_stats = productivity_response.get("lead_statistics", {})
                viewing_stats = productivity_response.get("viewing_statistics", {})

                st.divider()
                st.markdown("### Agent Performance Overview")

                metric1, metric2, metric3, metric4 = st.columns(4)

                metric1.metric(
                    "Total Leads",
                    lead_stats.get("total_leads", 0),
                )

                metric2.metric(
                    "Qualified Leads",
                    lead_stats.get("qualified_leads", 0),
                )

                metric3.metric(
                    "Total Viewings",
                    viewing_stats.get("total_viewings", 0),
                )

                metric4.metric(
                    "Confirmation Rate",
                    f"{viewing_stats.get('confirmation_rate', 0)}%",
                )


                st.divider()
                st.markdown("### Lead Pipeline Breakdown")

                pipeline1, pipeline2, pipeline3, pipeline4 = st.columns(4)

                pipeline1.metric(
                    "New",
                    lead_stats.get("new_leads", 0),
                )

                pipeline2.metric(
                    "Contacted",
                    lead_stats.get("contacted_leads", 0),
                )

                pipeline3.metric(
                    "Qualified",
                    lead_stats.get("qualified_leads", 0),
                )

                pipeline4.metric(
                    "Closed",
                    lead_stats.get("closed_leads", 0),
                )

                st.divider()
                st.markdown("### Viewing Appointment Breakdown")

                viewing1, viewing2, viewing3, viewing4 = st.columns(4)

                viewing1.metric(
                    "Requested",
                    viewing_stats.get("requested_viewings", 0),
                )

                viewing2.metric(
                    "Confirmed",
                    viewing_stats.get("confirmed_viewings", 0),
                )

                viewing3.metric(
                    "Completed",
                    viewing_stats.get("completed_viewings", 0),
                )

                viewing4.metric(
                    "Cancelled",
                    viewing_stats.get("cancelled_viewings", 0),
                )

                st.divider()
                st.markdown("### Assigned Customer Leads")

                assigned_leads_response = get_api_data(
                    f"/agents/{selected_agent_id}/leads"
                )

                if assigned_leads_response is not None:
                    assigned_leads = assigned_leads_response.get("leads", [])

                    if assigned_leads:
                        st.caption(
                            f"{len(assigned_leads)} customer lead(s) assigned to "
                            f"{selected_agent}."
                        )

                        lead_table = []

                        for lead in assigned_leads:
                            lead_table.append({
                                "Customer": lead.get("customer_name", ""),
                                "Email": lead.get("customer_email", ""),
                                "Type": lead.get("lead_type", "").title(),
                                "Suburb": lead.get("suburb", ""),
                                "State": lead.get("state", ""),
                                "Budget Min (AUD)": lead.get("budget_min"),
                                "Budget Max (AUD)": lead.get("budget_max"),
                                "Status": lead.get("status", "").title(),
                            })

                        st.dataframe(
                            lead_table,
                            use_container_width=True,
                            hide_index=True,
                        )

                        assigned_leads_csv = create_csv_export(lead_table)

                        st.download_button(
                            label="Download Assigned Leads (CSV)",
                            data=assigned_leads_csv,
                            file_name="agent_assigned_leads.csv",
                            mime="text/csv",
                            key="download_agent_assigned_leads",
                        )

                    else:
                        st.info("This agent currently has no assigned customer leads.")

                else:
                    st.error("Unable to retrieve this agent's assigned customer leads.")

        else:
            st.info("No agents have been registered yet.")

    else:
        st.error(
            "Unable to retrieve agent information. "
            "Check that the FastAPI server is running."
        )



# ============================================================
# FOLLOW-UP MANAGEMENT TAB
# ============================================================

with tab6:
    st.subheader("Customer Follow-Up Management")

    st.caption(
        "Schedule, review, and manage customer follow-ups."
    )

    # --------------------------------------------------------
    # SCHEDULE A NEW FOLLOW-UP
    # --------------------------------------------------------

    st.markdown("### Schedule a New Follow-Up")

    if not leads:
        st.info(
            "Add a customer lead before scheduling a follow-up."
        )

    else:
        lead_options = {
            (
                f"{lead.get('customer_name', 'Unknown customer')} — "
                f"{lead.get('suburb', 'N/A')}, "
                f"{lead.get('state', 'N/A')} "
                f"({str(lead.get('lead_id'))[-8:]})"
            ): lead.get("lead_id")
            for lead in leads
        }

        with st.form("schedule_follow_up_form"):
            selected_lead_label = st.selectbox(
                "Select customer",
                list(lead_options.keys()),
            )

            melbourne_zone = ZoneInfo("Australia/Melbourne")
            today_melbourne = datetime.now(
                melbourne_zone
            ).date()

            selected_date = st.date_input(
                "Follow-up date (Melbourne time)",
                value=today_melbourne,
                min_value=today_melbourne,
            )

            selected_time = st.time_input(
                "Follow-up time (Melbourne time)",
                value=datetime.strptime(
                    "10:00",
                    "%H:%M",
                ).time(),
            )

            follow_up_notes = st.text_area(
                "Follow-up notes",
                placeholder=(
                    "Example: Contact the customer about "
                    "their property requirements."
                ),
                max_chars=1000,
            )

            submit_follow_up = st.form_submit_button(
                "Schedule Follow-Up",
                type="primary",
            )

            if submit_follow_up:
                scheduled_datetime = datetime.combine(
                    selected_date,
                    selected_time,
                ).replace(tzinfo=melbourne_zone)

                if scheduled_datetime <= datetime.now(melbourne_zone):
                    st.error(
                        "Please select a future date and time."
                    )

                else:
                    response = send_api_request(
                        "/follow-ups",
                        "POST",
                        {
                            "lead_id": lead_options[
                                selected_lead_label
                            ],
                            "scheduled_for": scheduled_datetime.isoformat(),
                            "notes": follow_up_notes.strip() or None,
                        },
                    )

                    if response:
                        st.session_state[
                            "follow_up_create_message"
                        ] = (
                            "New customer follow-up scheduled successfully."
                        )
                        st.rerun()

    creation_message = st.session_state.pop(
        "follow_up_create_message",
        None,
    )

    if creation_message:
        st.success(creation_message)

    update_message = st.session_state.pop(
        "follow_up_update_message",
        None,
    )

    if update_message:
        st.success(update_message)

    # --------------------------------------------------------
    # VIEW AND FILTER EXISTING FOLLOW-UPS
    # --------------------------------------------------------

    st.divider()

    st.markdown("### Scheduled Follow-Ups")

    filter_col1, filter_col2 = st.columns([2, 1])

    with filter_col1:
        follow_up_filter = st.selectbox(
            "Filter by follow-up status",
            ["All", "Pending", "Completed", "Cancelled"],
            key="follow_up_status_filter",
        )

    with filter_col2:
        st.metric("Total Follow-Ups", len(follow_ups))

    if follow_up_filter == "All":
        filtered_follow_ups = follow_ups
    else:
        filtered_follow_ups = [
            item for item in follow_ups
            if item.get("status") == follow_up_filter.lower()
        ]

    st.divider()

    if not filtered_follow_ups:
        st.info("No follow-ups match the selected filter.")

    else:
        for follow_up in filtered_follow_ups:
            with st.container(border=True):
                customer_name = follow_up.get(
                    "customer_name",
                    "Unknown customer",
                )

                scheduled_time = format_melbourne_datetime(
                    follow_up.get("scheduled_for")
                )

                current_status = follow_up.get(
                    "status",
                    "unknown",
                )

                st.markdown(f"**{customer_name}**")
                st.write(f"Scheduled: {scheduled_time}")
                st.write(
                    f"Location: {follow_up.get('suburb', 'N/A')}, "
                    f"{follow_up.get('state', 'N/A')}"
                )
                st.write(f"Status: **{current_status.title()}**")

                notes = follow_up.get("notes")
                if notes:
                    st.write(f"Notes: {notes}")

                if current_status == "pending":
                    new_status = st.selectbox(
                        "Update follow-up status",
                        ["pending", "completed", "cancelled"],
                        index=0,
                        key=f"follow_up_status_{follow_up['follow_up_id']}",
                    )

                    if st.button(
                        "Save Status",
                        key=f"save_follow_up_{follow_up['follow_up_id']}",
                    ):
                        if new_status == current_status:
                            st.info("The follow-up is already pending.")
                        else:
                            response = send_api_request(
                                f"/follow-ups/{follow_up['follow_up_id']}/status",
                                "PATCH",
                                {"status": new_status},
                            )

                            if response:
                                st.session_state[
                                    "follow_up_update_message"
                                ] = (
                                    "Follow-up status updated successfully."
                                )
                                st.rerun()

                else:
                    st.caption(
                        "This follow-up is closed and cannot be reopened."
                    )

# ============================================================
# FOOTER
# ============================================================

if st.button("Refresh Dashboard", type="primary"):
    st.rerun()

st.divider()

if (
    leads_response is not None
    and properties_response is not None
    and viewings_response is not None
):
    st.success("Connected to the EstateFlow AI API.")
else:
    st.warning(
        "Some dashboard information could not be loaded. "
        "Check that the FastAPI server is running."
    )

st.caption(
    "EstateFlow AI — Australian Edition | "
    "Local development prototype"
)
