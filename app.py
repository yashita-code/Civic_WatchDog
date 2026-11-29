"""
app.py — Civic-Watchdog Platform
Production-grade Streamlit interface with Navy/Off-White/Coral UI system,
Pydantic schema enforcement, AWS S3 storage integration, and single-vote
citizen prioritization.
"""

import os
import json
import uuid
import datetime
from typing import Any, Dict, List, Optional

import boto3
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

# -----------------------------------------------------------------------------
# Page Configuration & Bespoke Navy / Off-White / Coral Design System
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Civic-Watchdog | Public Works & Neighbourhood Accountability",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* 90% Palette Base: Off-White Main Canvas (#F6F7F9) & Deep Navy (#0B1F3A) */
    .stApp {
        background-color: #F6F7F9;
        color: #0B1F3A;
    }

        /* Deep Navy Sidebar */
    [data-testid="stSidebar"] {
        background-color: #0B1F3A;
        border-right: 1px solid #16325C;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label {
        color: #F6F7F9 !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] div {
        color: #0B1F3A !important;
    }
    .s3-badge-connected {
        background-color: #E6F4EA;
        color: #0D5C2E !important;
        border-left: 4px solid #1E8E3E;
        padding: 10px 12px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    .s3-badge-local {
        background-color: #EBF3FA;
        color: #0B1F3A !important;
        border-left: 4px solid #334E68;
        padding: 10px 12px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.9rem;
    }


    /* Typography Hierarchy */
    h1, h2, h3, h4 {
        color: #0B1F3A !important;
        letter-spacing: -0.015em;
    }
    .hero-banner {
        background-color: #0B1F3A;
        color: #F6F7F9;
        padding: 22px 26px;
        border-radius: 10px;
        margin-bottom: 20px;
        border-bottom: 4px solid #FF5A4E;
    }
    .hero-title {
        font-size: 1.55rem;
        font-weight: 700;
        color: #FFFFFF;
        margin: 0 0 6px 0;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        color: #D9E2EC;
        margin: 0;
        line-height: 1.45;
    }

    /* Full-Width Fact Cards (Prevents Text Truncation) */
    .fact-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
        margin: 12px 0 14px 0;
    }
    @media (max-width: 900px) {
        .fact-grid {
            grid-template-columns: 1fr;
        }
    }
    .fact-card {
        background-color: #FFFFFF;
        border: 1px solid #D9E2EC;
        border-top: 3px solid #0B1F3A;
        border-radius: 8px;
        padding: 12px 14px;
    }
    .fact-label {
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #486581;
        margin-bottom: 5px;
    }
    .fact-value {
        font-size: 0.98rem;
        font-weight: 600;
        color: #0B1F3A;
        line-height: 1.4;
        word-break: break-word;
    }

    /* Plain-English Specification Rows */
    .spec-row {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 10px 14px;
        margin-bottom: 8px;
    }
    .spec-title {
        font-weight: 600;
        color: #0B1F3A;
        font-size: 0.92rem;
    }
    .spec-desc {
        color: #334E68;
        font-size: 0.88rem;
        margin-top: 2px;
    }

    /* 10% Highlight Accent: Coral (#FF5A4E) for Primary Calls to Action */
    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button {
        background-color: #FF5A4E !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 600 !important;
        border-radius: 6px !important;
        padding: 0.5rem 1.1rem !important;
        transition: background-color 0.15s ease;
    }
    .stButton > button[kind="primary"]:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        background-color: #E0483D !important;
        color: #FFFFFF !important;
    }

    /* Active Tab Indicator in Coral */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        color: #334E68 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #0B1F3A !important;
        border-bottom: 3px solid #FF5A4E !important;
    }

    /* Community Confirmation Pill */
    .impact-pill {
        display: inline-block;
        background-color: #FFF0EE;
        color: #C93B30;
        border: 1px solid #FFC9C2;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        margin-bottom: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Defensive Data Schema Validation (Pydantic)
# -----------------------------------------------------------------------------
class ProjectRecordSchema(BaseModel):
    project_id: str = "CW-PROJ-000"
    title: str = ""
    authority: str = "Not stated in reviewed pages"
    locality: str = "Not stated in reviewed pages"
    work_category: str = "Civil & Public Infrastructure"
    stated_budget_inr: float = 0.0
    currency: str = "INR"
    source: Dict[str, Any] = Field(default_factory=dict)
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    summary: Dict[str, str] = Field(default_factory=lambda: {"en": "No plain-English summary available."})
    checks: List[Dict[str, Any]] = Field(default_factory=list)
    record_status: str = "needs_review"


def validate_project_record(raw_project: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(raw_project, dict):
        return ProjectRecordSchema().model_dump()
    cleaned = {k: v for k, v in raw_project.items() if v is not None}
    return ProjectRecordSchema(**cleaned).model_dump()


# -----------------------------------------------------------------------------
# AWS S3 Gateway & Single-Vote Anonymous Citizen Persistence
# -----------------------------------------------------------------------------
def get_s3_bucket() -> Optional[str]:
    bucket = os.getenv("S3_BUCKET_NAME") or os.getenv("AWS_S3_BUCKET")
    if not bucket:
        try:
            bucket = st.secrets.get("S3_BUCKET_NAME") or st.secrets.get("AWS_S3_BUCKET")
        except Exception:
            bucket = None
    return bucket


def upload_pdf_to_s3(file_path: str, file_name: str) -> Optional[str]:
    bucket_name = get_s3_bucket()
    if not bucket_name:
        return None
    try:
        client = boto3.client("s3", region_name=os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
        s3_key = f"tenders/{file_name}"
        client.upload_file(file_path, bucket_name, s3_key)
        return f"s3://{bucket_name}/{s3_key}"
    except Exception:
        return None


ENDORSEMENTS_FILE = "report_endorsements.json"


def get_anonymous_citizen_id() -> str:
    cid = st.query_params.get("citizen_id")
    if not cid:
        cid = uuid.uuid4().hex[:12]
        st.query_params["citizen_id"] = cid
    return str(cid)


def load_endorsements() -> Dict[str, List[str]]:
    if not os.path.exists(ENDORSEMENTS_FILE):
        return dict()
    try:
        with open(ENDORSEMENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return dict()
            normalized: Dict[str, List[str]] = dict()
            for rid, val in data.items():
                if isinstance(val, list):
                    normalized[rid] = val
                elif isinstance(val, int) and val > 1:
                    normalized[rid] = [f"legacy_{i}" for i in range(val - 1)]
                else:
                    normalized[rid] = list()
            return normalized
    except Exception:
        return dict()


def add_endorsement(report_id: str, citizen_id: str) -> int:
    data = load_endorsements()
    voters = data.get(report_id, list())
    if citizen_id not in voters:
        voters.append(citizen_id)
        data[report_id] = voters
        with open(ENDORSEMENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    return 1 + len(voters)
# -----------------------------------------------------------------------------
# Modular Backend Imports (with Resilient Fallbacks)
# -----------------------------------------------------------------------------
try:
    from ingestion import fetch_tender_pdf
except ImportError:
    def fetch_tender_pdf(path=None):
        return {
            "document_name": path or "Tender_Chikhloli.pdf",
            "pdf_url": "sample_tenders/Tender_Chikhloli.pdf",
            "retrieved_at": datetime.datetime.now().isoformat(),
            "pages_text": [{"page_number": 1, "text": "Sample Tender Text"}],
        }

try:
    from extractor import extract_project_details
except ImportError:
    def extract_project_details(ingest_data):
        return {
            "project_id": "CW-PROJ-001",
            "title": "Construction of RCC Storm Water Drain & Road Improvement at Chikhloli",
            "authority": "Ambernath Municipal Council",
            "locality": "Chikhloli, Ambernath",
            "work_category": "Roads & Drainage",
            "stated_budget_inr": 6626532,
            "currency": "INR",
            "source": {"document_name": ingest_data.get("document_name", "Tender.pdf"), "page_references": list()},
            "extracted_fields": {"completion_period": "6 Months", "defect_liability_period": None},
            "summary": {
                "en": "Public works tender for RCC storm water drainage and road improvement in Chikhloli, Ambernath with a stated budget of INR 66,26,532."
            },
            "checks": list(),
            "record_status": "needs_review",
        }

try:
    from rules_and_reports import run_checks, save_citizen_report, load_citizen_reports
except ImportError:
    def run_checks(project):
        checks = list()
        if not project.get("extracted_fields", {}).get("defect_liability_period"):
            checks.append({
                "check_id": "CHK-001",
                "check_type": "missing_field",
                "field_checked": "defect_liability_period",
                "result": "not_found",
                "explanation": "No defect liability period was found in the reviewed tender pages.",
                "requires_human_review": True,
            })
        project["checks"] = checks
        return project

    def save_citizen_report(category, locality, landmark, description, duration):
        return {
            "report_id": f"NEED-{datetime.datetime.now().strftime('%M%S')}",
            "category": category,
            "locality": locality,
            "landmark": landmark,
            "description": description,
            "duration": duration,
            "submitted_at": datetime.datetime.now().isoformat(),
            "status": "received_by_civic_watchdog",
        }

    def load_citizen_reports():
        return list()


# -----------------------------------------------------------------------------
# Initial Public Project Registry Loader (Ensures Project 1 Always Loads)
# -----------------------------------------------------------------------------
def get_baseline_chikhloli_project() -> Dict[str, Any]:
    baseline = {
        "project_id": "CW-PILOT-001",
        "title": "Construction of RCC Storm Water Drain & Road Improvement at Chikhloli",
        "authority": "Ambernath Municipal Council",
        "locality": "Chikhloli, Ambernath",
        "work_category": "Roads & Drainage",
        "stated_budget_inr": 6626532,
        "currency": "INR",
        "source": {"document_name": "Tender_Form_ChikhloliIICall.pdf", "page_references": list()},
        "extracted_fields": {
            "completion_period": "6 Months",
            "defect_liability_period": None,
        },
        "summary": {
            "en": (
                "Municipal civil work covering RCC storm water drainage and road improvement in Chikhloli, "
                "Ambernath with a stated budget of ₹66,26,532. A contractor defect liability period was not "
                "located in the reviewed pages."
            )
        },
        "checks": list(),
        "record_status": "needs_review",
    }
    return validate_project_record(run_checks(baseline))


def load_initial_projects() -> List[Dict[str, Any]]:
    projects: List[Dict[str, Any]] = list()
    seen_titles = set()

    for folder in ["sample_tenders", "Sample_data", "."]:
        if os.path.isdir(folder):
            for fname in sorted(os.listdir(folder)):
                if fname.lower().endswith(".pdf"):
                    fpath = os.path.join(folder, fname)
                    try:
                        ing = fetch_tender_pdf(fpath)
                        ext = validate_project_record(extract_project_details(ing))
                        chk = validate_project_record(run_checks(ext))
                        title = chk.get("title", "").strip()
                        if title and "untitled" not in title.lower() and title not in seen_titles:
                            seen_titles.add(title)
                            projects.append(chk)
                    except Exception:
                        continue

    pilot = get_baseline_chikhloli_project()
    if pilot["title"] not in seen_titles:
        projects.append(pilot)

    return projects


if "stored_projects" not in st.session_state:
    st.session_state.stored_projects = load_initial_projects()

# -----------------------------------------------------------------------------
# Sidebar Navigation & Status (Deep Navy)
# -----------------------------------------------------------------------------
st.sidebar.title("🛡️ Civic-Watchdog")
st.sidebar.markdown(
    '<p style="color:#D9E2EC; font-size:0.9rem; margin-top:-8px;">Public Works &amp; Neighbourhood Accountability</p>',
    unsafe_allow_html=True,
)
st.sidebar.markdown("---")

available_localities = ["All Localities"] + sorted(
    {p.get("locality", "Unknown") for p in st.session_state.stored_projects if p.get("locality")}
)
locality_filter = st.sidebar.selectbox("📍 Filter Public Works by Locality", available_localities)

st.sidebar.markdown("---")
if get_s3_bucket():
    st.sidebar.markdown('<div class="s3-badge-connected">☁️ AWS S3 Archive Connected</div>', unsafe_allow_html=True)
else:
    st.sidebar.markdown('<div class="s3-badge-local">💻 Local + Cached Storage Active</div>', unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Hero Header (Deep Navy + Coral Accent Line)
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-title">🛡️ Civic-Watchdog — Public Works &amp; Neighbourhood Accountability</div>
        <div class="hero-subtitle">
            Inspect sanctioned municipal projects in plain language, spot missing contractor guarantees,
            prioritize local civic issues with your neighbours, and generate official information requests.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3 = st.tabs([
    "📋 Public Project Watch",
    "🏘️ Your Neighbourhood Needs",
    "📊 Spending vs. Needs Analytics",
])
# =============================================================================
# TAB 1: PUBLIC PROJECT WATCH
# =============================================================================
with tab1:
    st.subheader("Municipal Tender Inspection & Citizen Action")
    st.caption("Upload a municipal tender PDF to extract its public commitments, check missing contract terms, and draft an official inquiry.")

    with st.expander("➕ Upload a Municipal Tender PDF", expanded=False):
        uploaded_file = st.file_uploader("Select Tender Document (PDF)", type=["pdf"])
        if uploaded_file is not None:
            if st.button("🚀 Analyze Tender PDF", type="primary"):
                with st.spinner("Reading tender pages, extracting project terms, and checking accountability clauses..."):
                    os.makedirs("temp_uploads", exist_ok=True)
                    temp_path = os.path.join("temp_uploads", uploaded_file.name)
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    s3_uri = upload_pdf_to_s3(temp_path, uploaded_file.name)
                    ingest_res = fetch_tender_pdf(temp_path)
                    extracted_proj = validate_project_record(extract_project_details(ingest_res))
                    final_proj = validate_project_record(run_checks(extracted_proj))

                    if not final_proj.get("title"):
                        final_proj["title"] = uploaded_file.name

                    st.session_state.stored_projects = [
                        p for p in st.session_state.stored_projects if p.get("title") != final_proj.get("title")
                    ]
                    st.session_state.stored_projects.insert(0, final_proj)

                    if s3_uri:
                        st.success(f"Processed {uploaded_file.name} and archived to AWS S3 ({s3_uri}).")
                    else:
                        st.success(f"Processed {uploaded_file.name} successfully.")
                    st.rerun()

    filtered_projects = st.session_state.stored_projects
    if locality_filter != "All Localities":
        filtered_projects = [p for p in filtered_projects if p.get("locality") == locality_filter]

    st.markdown(f"#### Indexed Public Projects ({len(filtered_projects)})")

    for idx, proj in enumerate(filtered_projects):
        with st.container(border=True):
            st.markdown(f"### 🏗️ {proj.get('title')}")

            budget = proj.get("stated_budget_inr", 0)
            budget_str = f"₹{budget:,.0f}" if budget else "Not stated in PDF"
            loc_str = proj.get("locality") or "Not stated in PDF"
            auth_str = proj.get("authority") or "Not stated in PDF"

            st.markdown(
                f"""
                <div class="fact-grid">
                    <div class="fact-card">
                        <div class="fact-label">Stated Budget (INR)</div>
                        <div class="fact-value">{budget_str}</div>
                    </div>
                    <div class="fact-card">
                        <div class="fact-label">Project Locality</div>
                        <div class="fact-value">{loc_str}</div>
                    </div>
                    <div class="fact-card">
                        <div class="fact-label">Overseeing Authority</div>
                        <div class="fact-value">{auth_str}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("**Plain-English Summary**")
            st.info(proj.get("summary", {}).get("en", "No summary available."))

            fields = proj.get("extracted_fields", dict()) or dict()
            comp_period = fields.get("completion_period")
            dlp_period = fields.get("defect_liability_period")

            with st.expander("📑 Contract Terms & Citizen Explanation (What Was Found vs. Missing)"):
                comp_status = (
                    f"Stated as: <strong>{comp_period}</strong>"
                    if comp_period
                    else "<strong>Not found in reviewed pages</strong> — Without a clear deadline, residents cannot track if work is delayed."
                )
                dlp_status = (
                    f"Stated as: <strong>{dlp_period}</strong>"
                    if dlp_period
                    else "<strong>Not found in reviewed pages</strong> — This is the contractor's mandatory repair period if the road or drain breaks soon after completion."
                )
                st.markdown(
                    f"""
                    <div class="spec-row">
                        <div class="spec-title">1. Work Completion Timeline</div>
                        <div class="spec-desc">{comp_status}</div>
                    </div>
                    <div class="spec-row">
                        <div class="spec-title">2. Defect Liability Period (Contractor Repair Guarantee)</div>
                        <div class="spec-desc">{dlp_status}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("**⚠️ Accountability Screening Flags (Items Worth Verifying)**")
            checks = proj.get("checks", list())
            if checks:
                for chk in checks:
                    chk_label = str(chk.get("check_type", "notice")).replace("_", " ").title()
                    explanation = chk.get("explanation", "Requires human verification.")
                    pages = chk.get("source_pages_reviewed") or list()
                    page_note = f" (Pages: {', '.join(map(str, pages))})" if pages else ""
                    st.warning(f"🚩 **{chk_label}:** {explanation}{page_note}")
            else:
                st.success("✅ No missing accountability clauses flagged in automated screening.")

            with st.expander("📝 Take Action: Generate RTI / Municipal Inquiry Letter"):
                missing_items = [c.get("explanation", "") for c in checks]
                missing_block = "\n- ".join(missing_items) if missing_items else "Current physical progress and quality inspection records."
                rti_text = (
                    f"To,\n"
                    f"The Public Information Officer,\n"
                    f"{auth_str}\n\n"
                    f"Subject: Request for Public Work Details under RTI Act, 2005 — {proj.get('title')}\n\n"
                    f"Respected Sir/Madam,\n"
                    f"Kindly provide certified public records regarding the sanctioned project '{proj.get('title')}' "
                    f"at {loc_str} (Stated Budget: {budget_str}):\n"
                    f"1. Sanctioned work order date, completion deadline, and current physical progress.\n"
                    f"2. Defect Liability Period (contractor maintenance guarantee) and quality test certificates.\n"
                    f"3. Clarification regarding the following details not located in the public tender notice:\n"
                    f"- {missing_block}\n\n"
                    f"Sincerely,\n"
                    f"Concerned Resident, {loc_str}"
                )
                st.text_area(
                    "Copy this draft to file an RTI or submit a written inquiry at the municipal office:",
                    value=rti_text,
                    height=225,
                    key=f"rti_box_{idx}_{proj.get('project_id')}",
                )
# =============================================================================
# TAB 2: YOUR NEIGHBOURHOOD NEEDS (Balanced Two-Column Workspace)
# =============================================================================
with tab2:
    st.subheader("Report & Prioritize Neighbourhood Issues")
    st.caption(
        "Log civic problems in your area without sharing personal phone numbers or home addresses. "
        "Confirm issues reported by neighbours so shared problems rise to the top."
    )

    col_form, col_feed = st.columns([1, 1.4], gap="large")

    with col_form:
        with st.container(border=True):
            st.markdown("#### 📝 Log a Neighbourhood Issue")
            with st.form("citizen_form", clear_on_submit=True):
                cat_label = st.selectbox(
                    "Issue Category",
                    ["Drainage", "Potholes", "Garbage"],
                )
                loc = st.text_input("Locality / Ward", value="Chikhloli, Ambernath")
                land = st.text_input("Nearest Landmark", placeholder="e.g., Near Railway Crossing")
                desc = st.text_area(
                    "What is happening?",
                    placeholder="Describe the issue clearly (do not enter phone numbers or names)...",
                    height=110,
                )
                dur = st.selectbox(
                    "How long has this persisted?",
                    ["recently", "several_weeks", "several_months", "ongoing"],
                )

                submitted = st.form_submit_button("📢 Submit Neighbourhood Report", type="primary", use_container_width=True)
                if submitted:
                    if desc.strip() and loc.strip():
                        new_rep = save_citizen_report(
                            category=cat_label.lower(),
                            locality=loc.strip(),
                            landmark=land.strip() or "Not specified",
                            description=desc.strip(),
                            duration=dur,
                        )
                        st.toast("Report added to Civic-Watchdog", icon="✅")
                        st.success(f"Saved! Tracking ID: **{new_rep.get('report_id')}**")
                    else:
                        st.error("Please fill in both the Locality and Description fields.")

            with col_feed:
                st.markdown("#### 📢 Community Priority Feed")
                sort_mode = st.radio(
                    "Sort issues by:",
                    ["Most Affected Citizens", "Newest First"],
                    horizontal=True,
                )

                citizen_id = get_anonymous_citizen_id()
                reports = load_citizen_reports()
                endorsements = load_endorsements()

                if reports:
                    enriched = list()
                    for r in reports:
                        rid = r.get("report_id", "NEED-XXXX")
                        voters = endorsements.get(rid, list())
                        count = 1 + len(voters)
                        enriched.append((count, voters, r))

                    if sort_mode == "Most Affected Citizens":
                        enriched.sort(key=lambda item: item[0], reverse=True)
                    else:
                        enriched.reverse()

                    for count, voters, r in enriched:
                        rep_id = r.get("report_id", "NEED-XXXX")
                        cat_text = str(r.get("category", "other")).replace("_", " ").title()
                        loc_text = r.get("locality", "Unknown")
                        land_text = r.get("landmark") or "Not specified"
                        desc_text = r.get("description", "")
                        date_text = str(r.get("submitted_at", ""))[:10]

                        with st.container(border=True):
                            top_l, top_r = st.columns([2.7, 1.3])
                            with top_l:
                                st.markdown(f'<span class="impact-pill">{count} resident(s) affected</span>', unsafe_allow_html=True)
                                st.markdown(f"**📍 {rep_id} — {cat_text}** • {loc_text}")
                            with top_r:
                                already_voted = citizen_id in voters
                                btn_label = f"👍 I Face This ({count})" if not already_voted else f"✅ Confirmed ({count})"
                                if st.button(btn_label, key=f"endorse_{rep_id}", disabled=already_voted, use_container_width=True):
                                    add_endorsement(rep_id, citizen_id)
                                    st.toast(f"Added your confirmation to {rep_id}", icon="👍")
                                    st.rerun()

                            st.write(f"**Landmark:** {land_text}")
                            st.write(desc_text)
                            st.caption(f"Unverified community report • Logged on {date_text}")
                else:
                    st.info("No neighbourhood issues logged yet. Use the form on the left to submit the first report.")


# =============================================================================
# TAB 3: SPENDING VS. NEEDS ANALYTICS (Navy & Coral Palette)
# =============================================================================
with tab3:
    st.subheader("📊 Public Spending vs. Neighbourhood Needs")
    st.caption("Compare sanctioned municipal budgets against resident-reported priorities across localities.")

    col_chart1, col_chart2 = st.columns(2, gap="large")

    with col_chart1:
        with st.container(border=True):
            st.markdown("#### Sanctioned Tender Budgets (INR)")
            chart_data = [
                {
                    "Project": (p.get("title", "Project")[:28] + "...") if len(p.get("title", "")) > 28 else p.get("title", "Project"),
                    "Budget (INR)": p.get("stated_budget_inr", 0),
                }
                for p in st.session_state.stored_projects
            ]
            if chart_data:
                fig1 = px.bar(
                    chart_data,
                    x="Project",
                    y="Budget (INR)",
                    color_discrete_sequence=["#0B1F3A"],
                )
                fig1.update_layout(
                    paper_bgcolor="#FFFFFF",
                    plot_bgcolor="#F6F7F9",
                    margin=dict(t=20, b=20, l=10, r=10),
                )
                st.plotly_chart(fig1, use_container_width=True)
            else:
                st.info("Analyze a tender PDF in Tab 1 to view budget comparisons.")

    with col_chart2:
        with st.container(border=True):
            st.markdown("#### Citizen-Reported Issues by Category")
            reps = load_citizen_reports()
            cat_counts: Dict[str, int] = dict()
            for r in reps:
                c = str(r.get("category", "other")).replace("_", " ").title()
                cat_counts[c] = cat_counts.get(c, 0) + 1

            donut_data = [{"Category": k, "Count": v} for k, v in cat_counts.items()]
            if donut_data:
                fig2 = px.pie(
                    donut_data,
                    names="Category",
                    values="Count",
                    hole=0.48,
                    color_discrete_sequence=["#0B1F3A", "#FF5A4E", "#334E68", "#829AB1"],
                )
                fig2.update_layout(
                    paper_bgcolor="#FFFFFF",
                    margin=dict(t=20, b=20, l=10, r=10),
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("Submit reports in Tab 2 to view category breakdowns.")
