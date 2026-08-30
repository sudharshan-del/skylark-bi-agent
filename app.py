import streamlit as st
import re
from collections import Counter, defaultdict
from datetime import datetime

from monday_client import fetch_all_data


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Skylark BI Agent",
    page_icon="📊",
    layout="wide"
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_items(board):
    """Safely extract items from a Monday.com board."""
    if not board:
        return []

    return board.get("items_page", {}).get("items", [])


def get_column_values(item):
    """Return column values safely."""
    return item.get("column_values", []) or []


def clean_text(value):
    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    return str(value).strip()


def item_text(item):
    """Create searchable text from an item."""
    parts = []

    parts.append(clean_text(item.get("name", "")))

    for col in get_column_values(item):
        parts.append(clean_text(col.get("text", "")))
        parts.append(clean_text(col.get("value", "")))

    return " ".join(parts).lower()


def get_column_text(item):
    """
    Return:
    {
        column_id: text_value
    }
    """
    result = {}

    for col in get_column_values(item):
        cid = clean_text(col.get("id", "")).lower()
        text = clean_text(col.get("text", ""))

        if cid:
            result[cid] = text

    return result


def get_column_name_map(items):
    """
    Try to build a readable column map from returned data.
    """
    result = {}

    for item in items:
        for col in get_column_values(item):
            cid = clean_text(col.get("id", "")).lower()
            text = clean_text(col.get("text", ""))

            if cid and cid not in result:
                result[cid] = cid

            # Sometimes the API can return title information
            if col.get("title"):
                result[cid] = clean_text(col.get("title"))

    return result


def find_values_for_keywords(items, keywords):
    """
    Search column IDs/text for columns matching keywords.
    """
    found = []

    for item in items:
        for col in get_column_values(item):
            cid = clean_text(col.get("id", "")).lower()
            text = clean_text(col.get("text", ""))

            combined = f"{cid} {text}".lower()

            if any(k in combined for k in keywords):
                if text:
                    found.append(text)

    return found


def parse_number(value):
    """
    Convert values such as:
    ₹50,000
    $20,000
    50,000
    20%
    into numeric values.
    """
    if not value:
        return None

    text = str(value)

    matches = re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)

    if not matches:
        return None

    try:
        return float(matches[0].replace(",", ""))
    except Exception:
        return None


def detect_statuses(items):
    statuses = []

    for item in items:
        for col in get_column_values(item):
            cid = clean_text(col.get("id", "")).lower()
            text = clean_text(col.get("text", ""))

            if (
                "status" in cid
                or "stage" in cid
                or "state" in cid
            ):
                if text:
                    statuses.append(text)

    return statuses


def detect_sectors(items):
    sectors = []

    for item in items:
        for col in get_column_values(item):
            cid = clean_text(col.get("id", "")).lower()
            text = clean_text(col.get("text", ""))

            if (
                "sector" in cid
                or "industry" in cid
                or "vertical" in cid
            ):
                if text:
                    sectors.append(text)

    return sectors


def detect_revenue(items):
    """
    Find monetary/revenue/value columns dynamically.
    """
    total = 0
    count = 0
    fields_found = []

    revenue_keywords = [
        "revenue",
        "amount",
        "value",
        "deal_value",
        "dealvalue",
        "price",
        "budget",
        "contract_value",
        "contractvalue"
    ]

    for item in items:
        for col in get_column_values(item):
            cid = clean_text(col.get("id", "")).lower()
            text = clean_text(col.get("text", ""))

            if any(k in cid for k in revenue_keywords):
                number = parse_number(text)

                if number is not None:
                    total += number
                    count += 1

                if cid and cid not in fields_found:
                    fields_found.append(cid)

    return total, count, fields_found


def count_missing_data(items):
    total_cells = 0
    missing_cells = 0

    for item in items:
        for col in get_column_values(item):
            total_cells += 1

            text = clean_text(col.get("text", ""))

            if not text or text.lower() in [
                "null",
                "none",
                "n/a",
                "na",
                "-"
            ]:
                missing_cells += 1

    return missing_cells, total_cells


def search_items(items, query):
    """
    Search item names and all column values.
    """
    query_words = [
        word.lower()
        for word in re.findall(r"[a-zA-Z0-9]+", query)
        if len(word) > 2
    ]

    matches = []

    for item in items:
        text = item_text(item)

        if all(word in text for word in query_words):
            matches.append(item)

    return matches


def status_summary(items):
    statuses = detect_statuses(items)

    if not statuses:
        return "No status information was available in the returned Monday.com data."

    counts = Counter(statuses)

    lines = []

    for status, count in counts.most_common():
        lines.append(f"- **{status}:** {count}")

    return "\n".join(lines)


def sector_summary(work_orders, deals):
    all_items = work_orders + deals

    sectors = detect_sectors(all_items)

    if not sectors:
        return "No sector/industry column was detected in the returned data."

    counts = Counter(sectors)

    lines = []

    for sector, count in counts.most_common():
        lines.append(f"- **{sector}:** {count} records")

    return "\n".join(lines)


def data_quality_summary(work_orders, deals):
    wo_missing, wo_total = count_missing_data(work_orders)
    deal_missing, deal_total = count_missing_data(deals)

    total_missing = wo_missing + deal_missing
    total_cells = wo_total + deal_total

    if total_cells == 0:
        return "No column-level data was returned."

    percentage = (total_missing / total_cells) * 100

    return (
        f"Across the two boards, approximately **{total_missing}** "
        f"of **{total_cells}** returned column values are blank or null "
        f"({percentage:.1f}%).\n\n"
        "This means some analysis may be affected by incomplete records. "
        "I only use values available from the live Monday.com response."
    )


def leadership_summary(work_orders, deals):
    wo_count = len(work_orders)
    deal_count = len(deals)

    total_revenue, revenue_count, revenue_fields = detect_revenue(deals)

    statuses = detect_statuses(deals)
    status_counts = Counter(statuses)

    sectors = detect_sectors(deals)
    sector_counts = Counter(sectors)

    answer = f"""
### 📊 Leadership Snapshot

**Scale**
- **{wo_count}** work orders are currently available.
- **{deal_count}** deal records are currently available.
- **{wo_count + deal_count}** total records are available across both boards.

"""

    if revenue_count:
        answer += f"""
**Commercial value**
- I detected **{revenue_count}** deal records containing numeric value/revenue information.
- The detected numeric total is approximately **{total_revenue:,.2f}**.
"""
    else:
        answer += """
**Commercial value**
- No reliably identifiable numeric revenue/deal-value field was detected.
"""

    if status_counts:
        answer += "\n**Deal status distribution**\n"

        for status, count in status_counts.most_common():
            answer += f"- {status}: {count}\n"

    if sector_counts:
        answer += "\n**Sector distribution**\n"

        for sector, count in sector_counts.most_common(5):
            answer += f"- {sector}: {count}\n"

    answer += """
\n**Data quality note**

The source data contains incomplete records. Leadership decisions should therefore
consider the availability of status, sector, date and commercial-value fields.
"""

    return answer


# ============================================================
# BUSINESS QUESTION ENGINE
# ============================================================

def answer_question(question, work_orders, deals):
    q = question.lower().strip()

    wo_count = len(work_orders)
    deal_count = len(deals)
    total_count = wo_count + deal_count

    # --------------------------------------------------------
    # TOTAL / RECORD QUESTIONS
    # --------------------------------------------------------

    if (
        "total" in q
        or "how many records" in q
        or "overall records" in q
        or "all records" in q
    ):
        return f"""
### 📊 Overall Records

There are currently **{total_count} records** across the connected Monday.com boards.

- **Work Orders:** {wo_count}
- **Deals:** {deal_count}

The figures were retrieved dynamically from Monday.com.
"""

    # --------------------------------------------------------
    # WORK ORDER QUESTIONS
    # --------------------------------------------------------

    if (
        "work order" in q
        or "work orders" in q
        or "projects" in q
        or "operations" in q
    ):
        if "status" in q or "progress" in q:
            return f"""
### 🛠️ Work Order Status

There are **{wo_count} work orders** currently available.

Status distribution:

{status_summary(work_orders)}
"""

        if "search" in q or "find" in q or "show" in q:
            words = q.replace("work orders", "").replace("work order", "")
            matches = search_items(work_orders, words)

            if matches:
                result = "### 🔎 Matching Work Orders\n\n"

                for item in matches[:10]:
                    result += (
                        f"- **{item.get('name', 'Unnamed')}** "
                        f"(ID: {item.get('id', 'N/A')})\n"
                    )

                return result

            return "I couldn't find matching work orders in the live Monday.com data."

        return f"""
### 🛠️ Work Orders

There are currently **{wo_count} work orders** in the Monday.com Work Orders board.

The data is being read dynamically from Monday.com rather than from the original CSV files.
"""

    # --------------------------------------------------------
    # DEAL QUESTIONS
    # --------------------------------------------------------

    if (
        "deal" in q
        or "deals" in q
        or "sales" in q
    ):
        if (
            "status" in q
            or "stage" in q
            or "pipeline" in q
            or "health" in q
        ):
            total_revenue, revenue_count, revenue_fields = detect_revenue(deals)

            response = f"""
### 💰 Deal Pipeline

There are currently **{deal_count} deals** in the live Monday.com Deals board.

**Status / stage distribution:**

{status_summary(deals)}
"""

            if revenue_count:
                response += f"""
\n**Detected commercial value**

I found numeric values in **{revenue_count}** deal records.

Detected total: **{total_revenue:,.2f}**
"""

            else:
                response += """
\n**Commercial value**

I could not reliably identify a numeric revenue/deal-value field from the returned data.
"""

            response += """
\n**Interpretation**

Pipeline health should be assessed using both deal volume and stage/status distribution.
Missing values in the source data may affect the completeness of this analysis.
"""

            return response

        if "revenue" in q or "value" in q or "amount" in q:
            total_revenue, revenue_count, fields = detect_revenue(deals)

            if revenue_count:
                return f"""
### 💰 Deal Value

I detected numeric commercial values in **{revenue_count} deal records**.

**Detected total:** {total_revenue:,.2f}

This calculation uses the numeric fields dynamically returned by Monday.com.
"""

            return """
### 💰 Deal Value

I could not reliably identify a numeric revenue, amount or deal-value field
in the live Monday.com response.

This is a data-quality/schema limitation rather than assuming a value that
isn't present.
"""

        return f"""
### 💼 Deals

There are currently **{deal_count} deals** in the Monday.com Deals board.

I can analyze their status, pipeline, sectors, values and other fields available
from the live board.
"""

    # --------------------------------------------------------
    # SECTOR QUESTIONS
    # --------------------------------------------------------

    if (
        "sector" in q
        or "industry" in q
        or "vertical" in q
    ):
        return f"""
### 🏢 Sector Analysis

Here is the sector distribution detected from the live Monday.com data:

{sector_summary(work_orders, deals)}

Because the source data contains missing/inconsistent values, this should be
treated as a view of identifiable sector values rather than a perfect classification.
"""

    # --------------------------------------------------------
    # REVENUE QUESTIONS
    # --------------------------------------------------------

    if (
        "revenue" in q
        or "money" in q
        or "amount" in q
        or "commercial value" in q
    ):
        total_revenue, revenue_count, fields = detect_revenue(deals)

        if revenue_count:
            return f"""
### 💰 Revenue / Commercial Value

I found numeric commercial-value information in **{revenue_count} deal records**.

**Detected total:** {total_revenue:,.2f}

Fields used for the detection:
{", ".join(fields)}

This is calculated from live Monday.com data.
"""

        return """
### 💰 Revenue / Commercial Value

I could not reliably calculate revenue because the live Monday.com response
does not expose a clearly identifiable numeric revenue/value field for the
returned records.

I would not invent a revenue figure.
"""

    # --------------------------------------------------------
    # DATA QUALITY QUESTIONS
    # --------------------------------------------------------

    if (
        "missing" in q
        or "null" in q
        or "data quality" in q
        or "incomplete" in q
        or "dirty" in q
    ):
        return f"""
### 🧹 Data Quality

{data_quality_summary(work_orders, deals)}

The agent intentionally avoids treating missing values as zero.
"""

    # --------------------------------------------------------
    # LEADERSHIP / EXECUTIVE QUESTIONS
    # --------------------------------------------------------

    if (
        "leadership" in q
        or "executive" in q
        or "founder" in q
        or "ceo" in q
        or "summary" in q
        or "overview" in q
        or "snapshot" in q
        or "update" in q
    ):
        return leadership_summary(work_orders, deals)

    # --------------------------------------------------------
    # PIPELINE QUESTIONS
    # --------------------------------------------------------

    if "pipeline" in q:
        total_revenue, revenue_count, fields = detect_revenue(deals)

        return f"""
### 📈 Pipeline Overview

**Deal volume:** {deal_count}

**Pipeline stages/statuses:**

{status_summary(deals)}

**Commercial value:**

{
    f"Detected numeric value: **{total_revenue:,.2f}** across {revenue_count} records."
    if revenue_count
    else
    "A reliable numeric deal-value field was not detected."
}

The pipeline analysis is based on the current live Monday.com Deals board.
"""

    # --------------------------------------------------------
    # COUNT QUESTIONS
    # --------------------------------------------------------

    if "count" in q or "number" in q:
        return f"""
### 📊 Record Count

- Work Orders: **{wo_count}**
- Deals: **{deal_count}**
- Total: **{total_count}**

These counts are retrieved dynamically from Monday.com.
"""

    # --------------------------------------------------------
    # HELP
    # --------------------------------------------------------

    if (
        "help" in q
        or "what can you" in q
        or "capabilities" in q
    ):
        return """
### 🤖 Skylark BI Agent

You can ask me questions such as:

- How many work orders do we have?
- How many deals are in the pipeline?
- How is our pipeline looking?
- Show me deal status distribution.
- What sectors are represented?
- What is our revenue?
- Give me a leadership summary.
- What data is missing?
- How many total records do we have?
- Find work orders containing a specific name.
"""

    # --------------------------------------------------------
    # SEARCH / GENERAL QUESTION
    # --------------------------------------------------------

    words = [
        word
        for word in re.findall(r"[a-zA-Z0-9]+", q)
        if len(word) > 2
    ]

    wo_matches = search_items(work_orders, q)
    deal_matches = search_items(deals, q)

    if wo_matches or deal_matches:
        response = "### 🔎 Matching Records\n\n"

        if wo_matches:
            response += "**Work Orders:**\n"

            for item in wo_matches[:5]:
                response += (
                    f"- {item.get('name', 'Unnamed')} "
                    f"(ID: {item.get('id', 'N/A')})\n"
                )

        if deal_matches:
            response += "\n**Deals:**\n"

            for item in deal_matches[:5]:
                response += (
                    f"- {item.get('name', 'Unnamed')} "
                    f"(ID: {item.get('id', 'N/A')})\n"
                )

        return response

    return """
### 🤖 I can analyze the live business data

I couldn't confidently map that question to a supported analysis.

Try asking about:

- work orders
- deals
- pipeline
- revenue
- sectors
- status
- data quality
- total records
- leadership summary

For example:

**"How's our pipeline looking?"**
"""


# ============================================================
# SESSION STATE
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []


if "business_data" not in st.session_state:
    st.session_state.business_data = None


# ============================================================
# HEADER
# ============================================================

st.title("📊 Skylark Drones - Business Intelligence Agent")

st.caption(
    "Founder-level business intelligence powered by live Monday.com data"
)


# ============================================================
# LOAD DATA
# ============================================================

if st.button("🔄 Connect / Refresh Monday.com Data"):

    try:
        with st.spinner("Fetching live data from Monday.com..."):

            data = fetch_all_data()

            st.session_state.business_data = data

        st.success("✅ Monday.com data loaded successfully!")

    except Exception as e:

        st.error("❌ Unable to connect to Monday.com.")
        st.exception(e)


# ============================================================
# GET CURRENT DATA
# ============================================================

if st.session_state.business_data:

    data = st.session_state.business_data

    work_orders_board = data.get("work_orders", {})
    deals_board = data.get("deals", {})

    work_orders = get_items(work_orders_board)
    deals = get_items(deals_board)

    # --------------------------------------------------------
    # BUSINESS OVERVIEW
    # --------------------------------------------------------

    st.divider()

    st.subheader("📈 Business Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Work Orders", len(work_orders))

    with col2:
        st.metric("Deals", len(deals))

    with col3:
        st.metric("Total Records", len(work_orders) + len(deals))

    # --------------------------------------------------------
    # CONNECTED BOARDS
    # --------------------------------------------------------

    st.divider()

    st.subheader("🔗 Connected Monday.com Boards")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Work Orders**")
        st.write(work_orders_board.get("name", "skylark-work-orders"))

    with col2:
        st.write("**Deals**")
        st.write(deals_board.get("name", "skylark-deals"))

    # --------------------------------------------------------
    # QUICK INSIGHTS
    # --------------------------------------------------------

    st.divider()

    st.subheader("⚡ Quick Insights")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("📊 Pipeline Health"):
            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": "How is our pipeline looking?"
                }
            )

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer_question(
                        "How is our pipeline looking?",
                        work_orders,
                        deals
                    )
                }
            )

    with col2:
        if st.button("🏢 Sector Analysis"):
            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": "What sectors are represented?"
                }
            )

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer_question(
                        "What sectors are represented?",
                        work_orders,
                        deals
                    )
                }
            )

    with col3:
        if st.button("👔 Leadership Summary"):
            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": "Give me a leadership summary"
                }
            )

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer_question(
                        "Give me a leadership summary",
                        work_orders,
                        deals
                    )
                }
            )

    # --------------------------------------------------------
    # CHAT
    # --------------------------------------------------------

    st.divider()

    st.subheader("💬 Ask the Skylark BI Agent")

    # Display existing messages
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Ask a business question, e.g. 'How is our pipeline looking?'"
    )

    if question:

        # Add user question
        st.session_state.messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        # Fetch latest data for every question
        try:

            with st.spinner("Analyzing live Monday.com data..."):

                fresh_data = fetch_all_data()

                st.session_state.business_data = fresh_data

                fresh_work_orders = get_items(
                    fresh_data.get("work_orders", {})
                )

                fresh_deals = get_items(
                    fresh_data.get("deals", {})
                )

                response = answer_question(
                    question,
                    fresh_work_orders,
                    fresh_deals
                )

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": response
                }
            )

            st.rerun()

        except Exception as e:

            error_message = f"""
### ⚠️ Data Connection Error

I couldn't refresh the live Monday.com data.

Please check the Monday.com API connection.

**Technical error:** `{str(e)}`
"""

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": error_message
                }
            )

            st.rerun()

else:

    st.info(
        "👆 Click **Connect / Refresh Monday.com Data** to load the live business data."
    )

    st.markdown(
        """
### What this agent can answer

Once connected, you can ask:

- **How many work orders do we have?**
- **How many deals are currently in the pipeline?**
- **How is our pipeline looking?**
- **What sectors are represented?**
- **What is our revenue?**
- **Give me a leadership summary.**
- **What data is missing?**
- **How many total records do we have?**
"""
    )