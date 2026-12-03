from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
import streamlit as st


# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="ProcureFlow | Supplier & Quote Management",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

APPROVED_CATEGORIES = [
    "Hardware",
    "Electronics",
    "Networking",
    "Office Supplies",
    "Furniture",
]

WEBHOOK_URL = (
    "https://edge-skyrocket-subgroup.ngrok-free.dev/"
    "webhook-test/new-purchase-request"
)

APPROVE_WEBHOOK_URL = (
    "https://edge-skyrocket-subgroup.ngrok-free.dev/"
    "webhook-test/approve-quote"
)

QUOTE_UPLOAD_WEBHOOK_URL = (
    "https://edge-skyrocket-subgroup.ngrok-free.dev/"
    "webhook-test/supplier-quote-upload"
)


# ==========================================================
# 2. MODERN DASHBOARD DESIGN
# ==========================================================

st.markdown("""
<style>

.stApp {
    background: #f5f8fc;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #102a43 0%,
        #12384d 58%,
        #164b59 100%
    );
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
[data-testid="stSidebar"] label {
    color: #e8f2f7 !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.15);
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 10px 12px;
    border-radius: 11px;
    margin: 4px 0;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(255,255,255,0.1);
}

[data-testid="stSidebar"] .stButton button {
    background: rgba(255,255,255,0.1);
    color: white;
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 10px;
}

/* HEADINGS */

h1, h2, h3 {
    color: #16344b;
}

/* METRIC CARDS */

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e4eaf2;
    border-top: 3px solid #168b83;
    padding: 20px;
    border-radius: 17px;
    box-shadow: 0 6px 18px rgba(15,40,65,0.05);
    min-height: 120px;
}

div[data-testid="stMetric"] label {
    color: #64748b !important;
    font-weight: 650;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #102a43;
    font-weight: 800;
}

/* FORMS */

[data-testid="stForm"] {
    background: #fbfdff;
    border: 1px solid #e7edf4;
    border-radius: 15px;
    padding: 1.2rem;
}

div[data-testid="stExpander"] {
    background: white;
    border: 1px solid #e4eaf2;
    border-radius: 16px;
    overflow: hidden;
}

div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input,
div[data-testid="stTextArea"] textarea {
    border-radius: 10px;
}

/* BUTTONS */

div.stButton > button,
div.stFormSubmitButton > button {
    border-radius: 11px;
    font-weight: 700;
    min-height: 2.7rem;
}

div.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(100deg, #174b65, #168b83);
    border: none;
    color: white;
}

/* TABLES */

[data-testid="stDataFrame"] {
    border: 1px solid #e4eaf2;
    border-radius: 14px;
    overflow: hidden;
    background: white;
}

/* SECTION HEADINGS */

.section-heading {
    background: linear-gradient(90deg, #eef7f6, #f8fafc);
    border-left: 4px solid #168b83;
    padding: 12px 16px;
    border-radius: 9px;
    margin: 15px 0;
    font-weight: 700;
    color: #174b65;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# 3. DATABASE CONNECTION
# ==========================================================

def get_db_connection():
    return psycopg2.connect(
        host="aws-0-eu-west-1.pooler.supabase.com",
        database="postgres",
        user="postgres.cpecpyfwmvrcdlaubrjy",
        password=os.getenv("DB_PASSWORD", "YOUR_DB_PASSWORD_HERE"),
        port="6543",
        sslmode="require"
    )


@contextmanager
def db_conn(autocommit=False):
    """Open a connection, roll back on failure and ALWAYS close it."""
    conn = get_db_connection()
    conn.autocommit = autocommit
    try:
        yield conn
    except Exception:
        if not autocommit:
            conn.rollback()
        raise
    finally:
        conn.close()


TABLE_SOURCES = {
    "requests": ("purchase_requests",),
    "suppliers": ("suppliers",),
    "quotes": ("view_quote_comparisons", "quotes"),
    "approvals": ("approvals",),
    "purchase_orders": ("purchase_orders",),
}


def load_data(names):
    data = {name: [] for name in names}
    errors = []

    try:
        with db_conn(autocommit=True) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                for name in names:
                    last_error = None
                    for source in TABLE_SOURCES[name]:
                        try:
                            cur.execute(f"SELECT * FROM {source};")
                            data[name] = [dict(r) for r in cur.fetchall()]
                            last_error = None
                            break
                        except Exception as exc:
                            last_error = f"{source}: {exc}"

                    if last_error:
                        errors.append(last_error)

    except Exception:
        return data, ["Unable to connect to database"], False

    return data, errors, True


def fetch_request_items(request_id):
    try:
        with db_conn(autocommit=True) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT * FROM purchase_request_items "
                    "WHERE request_id = %s;",
                    (request_id,)
                )
                return [dict(r) for r in cur.fetchall()], None
    except Exception as exc:
        return [], str(exc)


def fetch_active_invitations():
    try:
        with db_conn(autocommit=True) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT
                        inv.id AS invitation_id,
                        inv.request_id,
                        inv.supplier_id,
                        inv.status,
                        inv.deadline_date,
                        pr.title AS request_title,
                        s.name AS supplier_name
                    FROM rfq_invitations inv
                    JOIN purchase_requests pr ON pr.id = inv.request_id
                    JOIN suppliers s ON s.id = inv.supplier_id
                    WHERE inv.status = 'SENT'
                    ORDER BY inv.sent_at DESC;
                    """
                )
                return [dict(r) for r in cur.fetchall()], None
    except Exception as exc:
        return [], str(exc)


def insert_row(table, payload):
    columns = list(payload.keys())
    values = list(payload.values())

    query = (
        f"INSERT INTO {table} ({', '.join(columns)}) "
        f"VALUES ({', '.join(['%s'] * len(values))}) "
        "RETURNING *;"
    )

    with db_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, values)
            result = cur.fetchall()
            conn.commit()
            return result


# ==========================================================
# 4. PURCHASE REQUEST + ITEMS
# ==========================================================

def create_purchase_request(payload, items):
    with db_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 1. إدراج الطلب الأساسي
            columns = list(payload.keys())
            values = list(payload.values())

            query = (
                f"INSERT INTO purchase_requests "
                f"({', '.join(columns)}) "
                f"VALUES ({', '.join(['%s'] * len(values))}) "
                "RETURNING *;"
            )

            cur.execute(query, values)
            request = dict(cur.fetchone())
            request_id = request["id"]

            # 2. إدراج جميع العناصر التابعة للطلب
            item_rows = [
                (
                    request_id,
                    item["item_name"],
                    item["specifications"] or None,
                    item["quantity"],
                    item["unit"]
                )
                for item in items
            ]

            cur.executemany(
                """
                INSERT INTO purchase_request_items
                (
                    request_id,
                    item_name,
                    specifications,
                    quantity,
                    unit
                )
                VALUES (%s, %s, %s, %s, %s);
                """,
                item_rows
            )

            conn.commit()
            return request


# ==========================================================
# 5. HELPER FUNCTIONS
# ==========================================================

def as_df(rows):
    return pd.DataFrame(rows) if rows else pd.DataFrame()


DATE_COLUMNS = ("created_at", "issued_at", "decided_at")


def show_table(rows, columns=None, column_config=None):
    df = as_df(rows)

    if df.empty:
        st.info("No records found yet.")
        return

    if columns:
        existing = [c for c in columns if c in df.columns]
        df = df[existing].copy()

    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(
                df[col],
                errors="coerce",
                utc=True
            ).dt.strftime("%Y-%m-%d")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config=column_config
    )


def sort_recent(rows, key="created_at"):
    return sorted(
        rows,
        key=lambda r: str(r.get(key) or ""),
        reverse=True
    )


def name_lookup(rows, id_key, name_key):
    return {
        str(r[id_key]): r.get(name_key)
        for r in rows
        if r.get(id_key) is not None
    }


def json_safe(data):
    if isinstance(data, dict):
        return {k: json_safe(v) for k, v in data.items()}
    if isinstance(data, list):
        return [json_safe(v) for v in data]
    if isinstance(data, (date, datetime, Decimal, UUID)):
        return str(data)
    return data


# ==========================================================
# 6. SIDEBAR
# ==========================================================

with st.sidebar:
    st.markdown(
        '<div style="padding:8px 4px 22px 4px;">'
        '<div style="font-size:1.5rem;font-weight:800;color:white;">'
        '📦 ProcureFlow</div>'
        '<div style="font-size:0.75rem;color:#a9c3d0;margin-top:6px;'
        'letter-spacing:1px;">SUPPLIER & QUOTE MANAGEMENT</div>'
        '</div>',
        unsafe_allow_html=True
    )

    page = st.radio(
        "Workspace menu",
        [
            "Overview",
            "Purchase Requests",
            "Suppliers",
            "Quotations",
            "Approvals",
            "Purchase Orders"
        ]
    )

    st.divider()
    status_slot = st.empty()

    if st.button("↻ Refresh"):
        st.rerun()


# ==========================================================
# 7. LOAD DATA
# ==========================================================

PAGE_DATA = {
    "Overview": ["requests", "quotes", "purchase_orders"],
    "Purchase Requests": ["requests"],
    "Suppliers": ["suppliers"],
    "Quotations": ["quotes"],
    "Approvals": ["approvals", "requests", "quotes", "suppliers"],
    "Purchase Orders": ["purchase_orders", "suppliers"],
}

data, load_errors, connected = load_data(PAGE_DATA[page])

requests_data = sort_recent(data.get("requests", []))
suppliers = data.get("suppliers", [])
quotes = data.get("quotes", [])
approvals = data.get("approvals", [])
purchase_orders = data.get("purchase_orders", [])

if connected:
    status_slot.success("Database connected")
else:
    status_slot.error("Connection failed. Check credentials.")

if load_errors:
    with st.expander("Database messages"):
        for error in load_errors:
            st.error(error)


# ==========================================================
# 8. OVERVIEW PAGE
# ==========================================================

if page == "Overview":
    st.subheader("Dashboard Overview")
    st.caption("Monitor procurement activity and decisions.")

    total_requests = len(requests_data)
    pending = sum(
        1 for r in requests_data
        if str(r.get("status", "")).upper() in ["PENDING", "RFQ_SENT", "COMPARING"]
    )
    needs_review = sum(1 for q in quotes if q.get("needs_review") is True)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Purchase Requests", total_requests)
    c2.metric("Needs Action", pending)
    c3.metric("Quotes to Review", needs_review)
    c4.metric("Purchase Orders Issued", len(purchase_orders))

    st.divider()

    st.markdown("### Purchase Request Pipeline")
    statuses = ["PENDING", "RFQ_SENT", "COMPARING", "APPROVED", "REJECTED", "COMPLETED"]
    status_counts = {
        status: sum(1 for r in requests_data if str(r.get("status", "")).upper() == status)
        for status in statuses
    }

    status_df = pd.DataFrame({
        "Status": statuses,
        "Requests": [status_counts[s] for s in statuses]
    })

    try:
        st.bar_chart(status_df, x="Status", y="Requests", sort=False, height=260)
    except TypeError:
        st.bar_chart(status_df.set_index("Status"), height=260)

    st.divider()

    st.markdown("### Recent Purchase Requests")
    show_table(
        requests_data[:8],
        [
            "title",
            "department",
            "requested_by",
            "category",
            "estimated_budget",
            "currency",
            "status",
            "created_at"
        ]
    )


# ==========================================================
# 9. PURCHASE REQUESTS PAGE
# ==========================================================

elif page == "Purchase Requests":
    st.subheader("Purchase Requests")
    st.caption("Create purchase requests and manage requested items.")

    with st.expander("＋ Create New Purchase Request", expanded=False):
        if "num_items" not in st.session_state:
            st.session_state.num_items = 1

        cols_count = st.columns([2, 1, 1])
        with cols_count[0]:
            st.write(f"**Current Items Count:** {st.session_state.num_items}")
        with cols_count[1]:
            if st.button("➕ Add Item", use_container_width=True):
                st.session_state.num_items += 1
                st.rerun()
        with cols_count[2]:
            if st.button("➖ Remove Item", use_container_width=True):
                if st.session_state.num_items > 1:
                    st.session_state.num_items -= 1
                    st.rerun()

        with st.form("create_request_form", clear_on_submit=False):
            st.markdown("""
            <div class="section-heading">
                Request Information
            </div>
            """, unsafe_allow_html=True)

            title = st.text_input("Request title *", placeholder="e.g. IT Equipment Purchase")

            col1, col2 = st.columns(2)
            department = col1.text_input("Department *", placeholder="e.g. IT Department")
            requested_by = col2.text_input("Requested by *", placeholder="Your name")

            col3, col4 = st.columns(2)
            category = col3.selectbox("Category *", APPROVED_CATEGORIES)
            budget = col4.number_input("Estimated Budget", min_value=0.0, step=100.0)

            col5, col6 = st.columns(2)
            currency = col5.selectbox("Currency", ["USD", "EGP", "EUR", "GBP"])
            delivery_date = col6.date_input("Target Delivery Date", value=date.today())

            st.markdown("""
            <div class="section-heading">
                Requested Items
            </div>
            """, unsafe_allow_html=True)

            items = []
            for item_index in range(st.session_state.num_items):
                st.markdown(f"##### Item {item_index + 1}")

                item_col1, item_col2 = st.columns([3, 1])
                item_name = item_col1.text_input(
                    "Item Name *",
                    placeholder="e.g. Laptop",
                    key=f"item_name_{item_index}"
                )
                item_quantity = item_col2.number_input(
                    "Quantity *",
                    min_value=1,
                    value=1,
                    step=1,
                    key=f"item_quantity_{item_index}"
                )

                unit_col, specs_col = st.columns([1, 2])
                item_unit = unit_col.selectbox(
                    "Unit",
                    ["pcs", "box", "kg", "liter", "meter", "set"],
                    key=f"item_unit_{item_index}"
                )
                item_specs = specs_col.text_input(
                    "Specifications",
                    placeholder="e.g. 16GB RAM, 512GB SSD",
                    key=f"item_specs_{item_index}"
                )

                items.append({
                    "item_name": item_name.strip(),
                    "quantity": int(item_quantity),
                    "unit": item_unit,
                    "specifications": item_specs.strip()
                })

                if item_index < st.session_state.num_items - 1:
                    st.divider()

            st.markdown("""
            <div class="section-heading">
                Additional Information
            </div>
            """, unsafe_allow_html=True)

            notes = st.text_area("Additional Notes", placeholder="Any extra requirements...")

            submitted = st.form_submit_button(
                "Save Purchase Request",
                type="primary",
                use_container_width=True
            )

        if submitted:
            if not all([title.strip(), department.strip(), requested_by.strip()]):
                st.error("Please fill in all required fields.")
            elif any(not item["item_name"] for item in items):
                st.error("Please enter a name for every item.")
            else:
                try:
                    payload = {
                        "title": title.strip(),
                        "department": department.strip(),
                        "requested_by": requested_by.strip(),
                        "category": category,
                        "estimated_budget": budget,
                        "currency": currency,
                        "target_delivery_date": delivery_date.strftime("%Y-%m-%d"),
                        "status": "PENDING"
                    }

                    if notes.strip():
                        payload["notes"] = notes.strip()

                    created_request = create_purchase_request(payload, items)
                    st.success("Purchase request and items saved successfully!")

                    st.session_state.num_items = 1

                    new_item = dict(created_request)
                    new_item["items"] = items
                    new_item = json_safe(new_item)

                    try:
                        resp = requests.post(
                            WEBHOOK_URL,
                            json=new_item,
                            timeout=25
                        )
                        if resp.status_code in [200, 201]:
                            st.toast("Workflow triggered successfully", icon="✅")
                        elif resp.status_code == 409:
                            st.warning("⚠️ Duplicate Request: هذا الطلب مسجل وموجود بالفعل.")
                        else:
                            st.warning(f"Request saved, but workflow returned HTTP {resp.status_code}.")
                    except Exception as webhook_error:
                        st.warning(f"Request saved, but notification failed: {webhook_error}")

                    st.rerun()

                except Exception as exc:
                    st.error(f"Could not save request: {exc}")

    st.markdown("### All Purchase Requests")
    show_table(
        requests_data,
        [
            "title",
            "department",
            "requested_by",
            "category",
            "target_delivery_date",
            "estimated_budget",
            "currency",
            "status",
            "created_at"
        ]
    )

    st.markdown("### Request Items")
    if requests_data:
        request_options = {}
        for r in requests_data:
            created = str(r.get("created_at") or "")[:10]
            label = f"{r.get('title', 'Untitled')} — {created}"
            if label in request_options:
                label = f"{label} ({str(r['id'])[:6]})"
            request_options[label] = str(r["id"])

        selected_label = st.selectbox(
            "Select a Purchase Request",
            list(request_options.keys())
        )

        items_rows, items_error = fetch_request_items(
            request_options[selected_label]
        )

        if items_error:
            st.error(items_error)
        else:
            show_table(
                items_rows,
                [
                    "item_name",
                    "quantity",
                    "unit",
                    "specifications"
                ]
            )
    else:
        st.info("No purchase requests available.")


# ==========================================================
# 10. SUPPLIERS PAGE
# ==========================================================

elif page == "Suppliers":
    st.subheader("Suppliers")
    st.caption("Manage supplier information and categories.")

    with st.expander("＋ Add New Supplier"):
        with st.form("create_supplier_form", clear_on_submit=True):
            name = st.text_input("Supplier Name *")
            email = st.text_input("Email *")

            col1, col2 = st.columns(2)
            category = col1.selectbox("Category *", APPROVED_CATEGORIES)
            phone = col2.text_input("Phone")

            submitted = st.form_submit_button(
                "Save Supplier",
                type="primary",
                use_container_width=True
            )

        if submitted:
            if not all([name.strip(), email.strip(), category.strip()]):
                st.error("Please fill in required fields.")
            else:
                try:
                    insert_row(
                        "suppliers",
                        {
                            "name": name.strip(),
                            "email": email.strip(),
                            "category": category.strip(),
                            "phone": phone.strip() or None
                        }
                    )
                    st.success("Supplier saved successfully!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not save supplier: {exc}")

    st.markdown("### Supplier Directory")
    show_table(
        suppliers,
        [
            "name",
            "email",
            "phone",
            "category",
            "rating",
            "is_active",
            "created_at"
        ]
    )


# ==========================================================
# 11. QUOTATIONS PAGE
# ==========================================================

elif page == "Quotations":
    st.subheader("Supplier Quotations")
    st.caption("Upload supplier quotation PDFs or compare submitted offers.")

    with st.expander("📤 Upload Supplier Quotation (PDF)", expanded=True):
        active_invitations, inv_error = fetch_active_invitations()

        if inv_error:
            st.error(f"Could not load active invitations: {inv_error}")
        elif not active_invitations:
            st.info("No active RFQ invitations (status: SENT) available for quotation upload.")
        else:
            inv_map = {}
            for inv in active_invitations:
                deadline_txt = f" | Deadline: {inv['deadline_date']}" if inv.get("deadline_date") else ""
                label = (
                    f"{inv['supplier_name']} — {inv['request_title']} "
                    f"(Inv: {str(inv['invitation_id'])[:8]}{deadline_txt})"
                )
                inv_map[label] = inv

            with st.form("upload_quote_pdf_form", clear_on_submit=True):
                selected_inv_label = st.selectbox(
                    "Select Active RFQ Invitation (Supplier & Request) *",
                    list(inv_map.keys())
                )
                uploaded_pdf = st.file_uploader(
                    "Upload Quotation PDF *",
                    type=["pdf"],
                    help="Only valid text-based PDF files are accepted."
                )

                upload_submitted = st.form_submit_button(
                    "📤 Submit Quotation PDF",
                    type="primary",
                    use_container_width=True
                )

            if upload_submitted:
                if uploaded_pdf is None:
                    st.error("Please select a PDF file before submitting.")
                else:
                    selected_inv = inv_map[selected_inv_label]
                    form_data = {
                        "invitation_id": str(selected_inv["invitation_id"]),
                        "request_id": str(selected_inv["request_id"]),
                        "supplier_id": str(selected_inv["supplier_id"]),
                        "original_filename": uploaded_pdf.name,
                    }
                    files_payload = {
                        "file": (
                            uploaded_pdf.name,
                            uploaded_pdf.getvalue(),
                            "application/pdf",
                        )
                    }

                    try:
                        with st.spinner("Uploading PDF and running AI extraction..."):
                            resp = requests.post(
                                QUOTE_UPLOAD_WEBHOOK_URL,
                                data=form_data,
                                files=files_payload,
                                timeout=60,
                            )

                        if resp.status_code in (200, 201):
                            st.success(f"Quotation **{uploaded_pdf.name}** uploaded and sent for processing!")
                            st.rerun()
                        else:
                            try:
                                err_msg = resp.json().get("message", resp.text)
                            except Exception:
                                err_msg = resp.text
                            st.error(f"Workflow Error (HTTP {resp.status_code}): {err_msg}")
                    except Exception as exc:
                        st.error(f"Failed to connect to n8n Webhook: {exc}")

    st.divider()

    if quotes:
        show_table(
            quotes,
            [
                "request_title",
                "supplier_name",
                "quotation_reference",
                "calculated_net_total",
                "currency",
                "delivery_time",
                "warranty_period",
                "payment_terms",
                "needs_review",
                "quote_status"
            ]
        )

        with st.expander("Price breakdown"):
            show_table(
                quotes,
                [
                    "request_title",
                    "supplier_name",
                    "total_price",
                    "discount",
                    "shipping_cost",
                    "vat_amount",
                    "calculated_net_total",
                    "currency"
                ]
            )
    else:
        st.info("No quotations found yet.")


# ==========================================================
# 13. APPROVALS PAGE
# ==========================================================

elif page == "Approvals":
    st.subheader("Approvals")
    st.caption("Review quotes in comparison and issue approval or rejection decisions.")

    comparing_requests = [
        r for r in requests_data
        if str(r.get("status", "")).upper() == "COMPARING"
    ]

    with st.expander("⚖️ Make Approval Decision (Requests in COMPARING)", expanded=True):
        if not comparing_requests:
            st.info("No purchase requests are currently awaiting approval (status: COMPARING).")
        else:
            req_map = {
                f"{r.get('title', 'Untitled')} ({r.get('department', 'N/A')}) — {str(r['id'])[:8]}": r
                for r in comparing_requests
            }
            selected_req_label = st.selectbox(
                "Select Purchase Request *",
                list(req_map.keys())
            )
            selected_req = req_map[selected_req_label]
            selected_req_id = str(selected_req["id"])

            req_quotes = [
                q for q in quotes
                if str(q.get("request_id")) == selected_req_id
            ]

            if not req_quotes:
                st.warning("No quotations found linked to this request.")
            else:
                supplier_ids_by_name = name_lookup(suppliers, "name", "id")
                supplier_map = {}

                for q in req_quotes:
                    sup_name = q.get("supplier_name") or ""
                    raw_sup_id = q.get("supplier_id") or supplier_ids_by_name.get(sup_name)
                    sup_id = str(raw_sup_id) if raw_sup_id else ""

                    display_name = sup_name or f"Supplier {sup_id[:6]}"
                    net_total = q.get("calculated_net_total") or q.get("total_price") or 0
                    currency = q.get("currency") or "USD"
                    review_flag = " ⚠️ [Needs Review]" if q.get("needs_review") else ""
                    label = f"{display_name} — {currency} {net_total}{review_flag}"
                    supplier_map[label] = {
                        "supplier_id": sup_id,
                        "needs_review": bool(q.get("needs_review")),
                        "review_reason": q.get("review_reason") or ""
                    }

                selected_sup_label = st.selectbox(
                    "Select Supplier Quotation *",
                    list(supplier_map.keys())
                )
                selected_sup = supplier_map[selected_sup_label]

                if selected_sup["needs_review"]:
                    st.warning(f"Note: This quote is flagged for review ({selected_sup['review_reason']}). A reason is mandatory to approve.")

                col_app1, col_app2 = st.columns(2)
                approved_by = col_app1.text_input(
                    "Decision By (Your Name) *",
                    value="Seleem Salah"
                )
                decision_choice = col_app2.radio(
                    "Decision *",
                    ["APPROVE", "REJECT"],
                    horizontal=True
                )

                reason = st.text_area(
                    "Decision Reason / Notes (Mandatory for REJECT or flagged quotes)",
                    placeholder="e.g., Best net price and fastest delivery schedule..."
                )

                btn_label = "✅ Confirm & Issue Purchase Order" if decision_choice == "APPROVE" else "❌ Reject Purchase Request"
                if st.button(btn_label, type="primary", use_container_width=True):
                    if not approved_by.strip():
                        st.error("Please enter your name in 'Decision By'.")
                    elif decision_choice == "REJECT" and not reason.strip():
                        st.error("Reason is required when rejecting a request.")
                    elif decision_choice == "APPROVE" and selected_sup["needs_review"] and not reason.strip():
                        st.error("Reason is required to approve a quotation flagged for review.")
                    else:
                        payload = {
                            "request_id": selected_req_id,
                            "supplier_id": selected_sup["supplier_id"],
                            "decision": decision_choice,
                            "approved_by": approved_by.strip(),
                            "reason": reason.strip()
                        }
                        try:
                            with st.spinner("Sending decision to ProcureFlow workflow..."):
                                resp = requests.post(
                                    APPROVE_WEBHOOK_URL,
                                    json=payload,
                                    timeout=30
                                )
                            if resp.status_code == 200:
                                res_data = resp.json()
                                if decision_choice == "APPROVE":
                                    st.success(f"Approved! Purchase Order **{res_data.get('po_number', '')}** issued successfully.")
                                else:
                                    st.success("Purchase request has been rejected.")
                                st.rerun()
                            else:
                                try:
                                    err_msg = resp.json().get("message", resp.text)
                                except Exception:
                                    err_msg = resp.text
                                st.error(f"Workflow Error (HTTP {resp.status_code}): {err_msg}")
                        except Exception as e:
                            st.error(f"Failed to connect to n8n Webhook: {e}")

    st.divider()
    st.markdown("### Approval History")

    if approvals:
        request_titles = name_lookup(requests_data, "id", "title")
        quote_suppliers = {}
        for q in quotes:
            for key in ("quote_id", "id"):
                if q.get(key) is not None:
                    quote_suppliers[str(q[key])] = q.get("supplier_name")

        approval_rows = [
            {
                **a,
                "request_title": request_titles.get(str(a.get("request_id")), "—"),
                "supplier_name": quote_suppliers.get(str(a.get("selected_quote_id")), "—"),
            }
            for a in sort_recent(approvals, "decided_at")
        ]

        show_table(
            approval_rows,
            [
                "request_title",
                "supplier_name",
                "approver_name",
                "approver_email",
                "decision",
                "decision_reason",
                "decided_at"
            ]
        )
    else:
        st.info("No approval records found yet.")


# ==========================================================
# 14. PURCHASE ORDERS PAGE
# ==========================================================

elif page == "Purchase Orders":
    st.subheader("Purchase Orders")
    st.caption("View purchase orders generated after human approval.")

    supplier_names = name_lookup(suppliers, "id", "name")
    po_rows = [
        {
            **po,
            "supplier_name": supplier_names.get(str(po.get("supplier_id")), "—"),
        }
        for po in sort_recent(purchase_orders, "issued_at")
    ]

    po_columns = [
        "po_number",
        "supplier_name",
        "final_amount",
        "currency",
        "issued_at"
    ]

    po_config = None
    if any(str(r.get("pdf_path") or "").startswith("http") for r in po_rows):
        po_columns.insert(4, "pdf_path")
        po_config = {"pdf_path": st.column_config.LinkColumn("PDF")}

    show_table(po_rows, po_columns, column_config=po_config)
