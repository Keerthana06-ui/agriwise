import streamlit as st
import os
from dotenv import load_dotenv
from google import genai
import pandas as pd
from db import init_db, register_user, authenticate_user
from advisor import extract_text_from_pdf, analyze_pdf_with_ai
from voice_utils import LANG_OPTIONS, render_voice_input_widget, render_tts_player
import html
from schemes import get_eligible_schemes, load_schemes_data, acres_to_hectares
import time
from google.genai import errors
import io
from gtts import gTTS
import i18n
from voice_utils import strip_markdown_for_speech

load_dotenv()
try:
    os.environ.setdefault("GEMINI_API_KEY", st.secrets["GEMINI_API_KEY"])
except Exception:
    pass

def generate_with_retry(client, model: str, contents: str, retries: int = 2):
    last_err = None
    for attempt in range(retries + 1):
        try:
            return client.models.generate_content(model=model, contents=contents)
        except errors.ServerError as e:
            last_err = e
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last_err

# Initialize DB
init_db()

# Page Config
st.set_page_config(
    page_title="AgriWise - Smart Crop Advisory Bot",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="auto"
)
i18n.setup()

# Custom Styling
st.markdown("""
    <style>
    .main-banner {
        background: linear-gradient(135deg, #1b5e20 0%, #43a047 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .feature-card {
        background-color: #f4f9f4;
        border: 1px solid #c8e6c9;
        border-radius: 10px;
        padding: 1.1rem;
        margin-bottom: 0.8rem;
    }
    .scheme-card {
        background-color: #ffffff;
        border-left: 5px solid #2e7d32;
        padding: 1rem 1.2rem;
        border-radius: 8px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.08);
        margin-bottom: 1rem;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
    }
    </style>
""", unsafe_allow_html=True)

# Session State Setup
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None
if "nav_page" not in st.session_state:
    st.session_state.nav_page = "Home"


# ----------------- AUTH PAGE (LOGIN & SIGNUP) -----------------
def show_auth_page():
    col_l, col_m, col_r = st.columns([1, 2.2, 1])
    with col_m:
        st.markdown("""
            <div class="main-banner" style="text-align:center;">
                <h1>🌱 AgriWise</h1>
                <p>Smart Crop Advisory Bot & Government Scheme Portal for Farmers</p>
            </div>
        """, unsafe_allow_html=True)

        tab_login, tab_signup = st.tabs(["🔑 Login", "📝 Register / Sign Up"])

        with tab_login:
            st.subheader("Farmer Login")
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", use_container_width=True, type="primary")
                if submitted:
                    if not username or not password:
                        st.error("Please enter both username and password.")
                    else:
                        user = authenticate_user(username, password)
                        if user:
                            st.session_state.logged_in = True
                            st.session_state.user = user
                            st.session_state.nav_page = "Home"
                            st.rerun()
                        else:
                            st.error("Invalid username or password. Please try again or register.")

        with tab_signup:
            st.subheader("New Farmer Registration Form")
            with st.form("signup_form"):
                c1, c2 = st.columns(2)
                with c1:
                    full_name = st.text_input("Full Name *")
                    username_reg = st.text_input("Username *")
                    email = st.text_input("Email Address *")
                    phone = st.text_input("Mobile Number *")
                    password_reg = st.text_input("Password *", type="password")
                with c2:
                    state = st.selectbox("State *", [
                        "Tamil Nadu", "Andhra Pradesh", "Karnataka", "Kerala",
                        "Maharashtra", "Punjab", "Uttar Pradesh", "Gujarat",
                        "Madhya Pradesh", "Telangana", "West Bengal", "Other"
                    ])
                    district = st.text_input("District *")
                    land_size = st.number_input("Land Size (in Acres) *", min_value=0.0, value=2.0, step=0.5)
                    soil_type = st.selectbox("Primary Soil Type", [
                        "Loamy", "Black Soil (Regur)", "Red Soil", "Alluvial", "Clay", "Sandy", "Not Sure"
                    ])
                    farmer_type = st.selectbox("Ownership Type", ["Landowner", "Tenant / Sharecropper"])

                confirm_pw = st.text_input("Confirm Password *", type="password")
                reg_submit = st.form_submit_button("Create Account", use_container_width=True, type="primary")

                if reg_submit:
                    if not all([full_name, username_reg, email, phone, district, password_reg]):
                        st.error("Please fill out all required fields (*).")
                    elif password_reg != confirm_pw:
                        st.error("Passwords do not match.")
                    elif len(password_reg) < 6:
                        st.error("Password must be at least 6 characters long.")
                    else:
                        ok, msg = register_user(
                            full_name, username_reg, email, phone, state, district,
                            land_size, soil_type, farmer_type, password_reg
                        )
                        if ok:
                            user = authenticate_user(username_reg, password_reg)
                            if user:
                                st.session_state.logged_in = True
                                st.session_state.user = user
                                st.session_state.nav_page = "Home"
                                st.rerun()
                            else:
                                st.success(msg)
                        else:
                            st.error(msg)


# ----------------- MAIN HOMEPAGE -----------------
def show_home_page(user):
    st.markdown(f"""
        <div class="main-banner">
            <h2>👋 Welcome, {user['full_name']}!</h2>
            <p>📍 {user['district']}, {user['state']} &nbsp;|&nbsp; 🌾 Land: {user['land_size']} acres &nbsp;|&nbsp; 🪨 Soil: {user['soil_type']}</p>
        </div>
    """, unsafe_allow_html=True)
    # Quick Stats Colors
    st.markdown("""
    <style>
    [data-testid="stMetricLabel"] {
        color: #2E8B57 !important;
    }

    [data-testid="stMetricValue"] {
        color: #A83255 !important;
    }
    </style>
    """, unsafe_allow_html=True)


    # Quick Stats
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Registered Land", f"{user['land_size']} Acres")
    m2.metric("Soil Type", user['soil_type'])
    m3.metric("Farmer Category", user['farmer_type'])
    m4.metric("Active Season", "Rabi / Winter 2026")

    st.subheader("🚀 Platform Features")
    f1, f2 = st.columns(2)
    with f1:
        st.markdown("""
            <div class="feature-card">
                <h4>🤖 Crop Advisory PDF Bot</h4>
                <p>Upload your soil health report, crop guide, or agricultural PDF. The bot analyzes the document and provides tailored growing, fertilizer, irrigation, and pest-control advice.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Open Crop Advisory Bot", use_container_width=True, type="primary"):
            st.session_state.nav_page = "Crop Advisory Bot"
            st.rerun()

    with f2:
        st.markdown("""
            <div class="feature-card">
                <h4>🏛️ Government Schemes Eligibility</h4>
                <p>Check which Central Government schemes (PM-KISAN, PMFBY, KCC, Soil Health Card, Maandhan, PMKSY) you qualify for along with required documents and official links.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Check Eligible Schemes", use_container_width=True, type="primary"):
            st.session_state.nav_page = "Government Schemes"
            st.rerun()

    st.divider()
    st.subheader("📅 Seasonal Crop & Fertilizer Planner")
    planner_data = pd.DataFrame({
        "Stage": ["Land Preparation", "Sowing & Basal", "Vegetative Growth", "Flowering / Fruiting", "Harvesting"],
        "Recommended Action": [
            "Deep ploughing + add FYM/Compost (5–10 tonnes/acre)",
            "Seed treatment + Basal NPK (DAP/SSP + Potash)",
            "First top dressing (Nitrogen/Urea) + Weed management",
            "Foliar spray (Micronutrients) + Pest scouting via IPM",
            "Stop irrigation 7–10 days prior to harvest; dry grains properly"
        ],
        "Irrigation Tip": [
            "Pre-sowing light irrigation if dry",
            "Light irrigation for even germination",
            "Maintain optimal root-zone moisture",
            "Critical stage — avoid water stress",
            "Keep field dry for easy harvesting"
        ]
    })
    st.dataframe(planner_data, use_container_width=True, hide_index=True)


# ----------------- CROP ADVISORY PDF BOT PAGE -----------------
def show_advisor_page():
    st.title("🤖 Crop Advisory Bot (PDF Analyzer)")
    st.write("Upload your crop information sheet, soil test report, or agronomy guide PDF to get customized growing recommendations.")

    api_key = st.sidebar.text_input(
        "Optional: Gemini API Key",
        type="password",
        help="Leave blank to use the built-in offline PDF analyzer, or paste a Gemini API key for full AI Q&A."
    )

    sample_pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Sample Crop and Soil Health Report.pdf")
    use_sample = False
    if os.path.exists(sample_pdf_path):
        st.info("📄 **Sample PDF available:** `Sample Crop and Soil Health Report.pdf`")
        sc1, sc2 = st.columns([1, 2])
        with sc1:
            with open(sample_pdf_path, "rb") as spf:
                st.download_button(
                    label="⬇️ Download Sample PDF",
                    data=spf.read(),
                    file_name="Sample Crop and Soil Health Report.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
        with sc2:
            use_sample = st.checkbox("Use this sample PDF directly in the chatbot", value=False)

    st.markdown("#### 🎙️ Voice Language & Hands-Free Question")
    selected_lang_label = st.selectbox(
        "Choose Voice & Read-Aloud Language",
        list(LANG_OPTIONS.keys()),
        index=[v["code"] for v in LANG_OPTIONS.values()].index(st.session_state.lang),
    )
    selected_lang_code = LANG_OPTIONS[selected_lang_label]["code"]
    render_voice_input_widget(selected_lang_code)

    uploaded_pdf = st.file_uploader("Upload Crop Info / Soil Report PDF", type=["pdf"])
    user_question = st.text_input(
        "Ask a specific question about the crop (optional — or paste your voice transcript above):",
        placeholder="e.g., What fertilizer schedule should I follow for this soil?"
    )

    pdf_source = uploaded_pdf if uploaded_pdf is not None else (sample_pdf_path if use_sample and os.path.exists(sample_pdf_path) else None)
    if pdf_source is not None:
        with st.spinner("Reading and analyzing PDF..."):
            extracted_text = extract_text_from_pdf(pdf_source)

        if not extracted_text.strip():
            st.warning("Could not extract readable text from this PDF. It may be a scanned image without selectable text.")
            return

        with st.expander("📄 View Extracted PDF Text Preview"):
            st.text(extracted_text[:2500] + ("..." if len(extracted_text) > 2500 else ""))

        if st.button("✨ Analyze PDF & Get Growing Advice", type="primary"):
            with st.spinner("Generating crop advisory..."):
                advice = analyze_pdf_with_ai(extracted_text, user_question, api_key or os.getenv("GEMINI_API_KEY", ""), selected_lang_code)
                st.session_state["last_advice"] = advice
                st.session_state["last_advice_lang"] = selected_lang_code

        if st.session_state.get("last_advice"):
            st.markdown("---")
            if st.button("🔊 Read Aloud"):
                try:
                    audio = io.BytesIO()
                    gTTS(strip_markdown_for_speech(st.session_state["last_advice"]),
                         lang=st.session_state["last_advice_lang"][:2]).write_to_fp(audio)
                    st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
                except Exception:
                    st.error("Could not create the audio. Please try again.")
            st.markdown(st.session_state["last_advice"])


# ----------------- GOVERNMENT SCHEMES PAGE -----------------
def show_schemes_page(user):
    st.title("🏛️ Government Schemes Eligibility Checker")
    _, last_verified = load_schemes_data()
    st.write("Answer a few quick questions below to discover the agricultural schemes you may qualify for.")
    st.caption(
        f"Prefilled from your profile ({user['state']}, {user['district']}) • "
        f"Dataset last verified: {last_verified} • Always confirm final eligibility on official portals."
    )

    states_list = [
        "Tamil Nadu", "Andhra Pradesh", "Karnataka", "Kerala",
        "Maharashtra", "Punjab", "Uttar Pradesh", "Gujarat",
        "Madhya Pradesh", "Telangana", "West Bengal", "Other"
    ]
    default_state_idx = states_list.index(user["state"]) if user.get("state") in states_list else len(states_list) - 1

    with st.form("eligibility_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            selected_state = st.selectbox("State / UT", states_list, index=default_state_idx)
            age = st.number_input("Your Age", min_value=18, max_value=100, value=35)
            land_acres = st.number_input("Land Size (Acres)", min_value=0.0, value=float(user["land_size"]), step=0.5)
            st.caption(f"≈ {acres_to_hectares(land_acres):.2f} hectares")
        with c2:
            is_landowner = st.radio(
                "Do you have cultivable land in your name?",
                ["Yes", "No (Tenant/Sharecropper)"],
                index=0 if user["farmer_type"] == "Landowner" else 1
            ) == "Yes"
            wants_irrigation = st.checkbox("Interested in drip/sprinkler irrigation subsidy?", value=True)
            has_notified_crop = st.checkbox("Growing a notified crop for the current season?", value=True)
        with c3:
            is_taxpayer = st.checkbox("Any family member paid income tax last year?", value=False)
            is_govt_emp = st.checkbox("Serving/retired govt employee or pension ≥ ₹10,000/mo?", value=False)
            has_other_pension = st.checkbox("Already enrolled in NPS / ESIC / EPFO?", value=False)
            has_ekyc = st.checkbox("Aadhaar eKYC & bank seeding completed?", value=True)

        check_btn = st.form_submit_button("Check My Eligibility", type="primary")

    if check_btn:
        profile = {
            "state": selected_state,
            "age": age,
            "land_size_acres": land_acres,
            "is_landowner": is_landowner,
            "wants_irrigation": wants_irrigation,
            "has_notified_crop": has_notified_crop,
            "is_taxpayer": is_taxpayer,
            "is_govt_emp": is_govt_emp,
            "has_other_pension": has_other_pension,
            "has_ekyc": has_ekyc,
        }
        eligible, needs_verification, not_eligible = get_eligible_schemes(profile)
        st.session_state["scheme_results"] = {
            "state": selected_state,
            "land_acres": land_acres,
            "land_ha": acres_to_hectares(land_acres),
            "eligible": eligible,
            "needs_verification": needs_verification,
            "not_eligible": not_eligible,
        }

    results = st.session_state.get("scheme_results")
    if not results:
        st.info("Click **Check My Eligibility** above to run the rule-by-rule screening.")
        return

    all_items = results["eligible"] + results["needs_verification"] + results["not_eligible"]
    categories = ["All"] + sorted({s["category"] for s in all_items})

    fc1, fc2 = st.columns(2)
    with fc1:
        cat_filter = st.selectbox("Filter by Category", categories)
    with fc2:
        status_filter = st.selectbox("Filter by Status", ["All", "Eligible", "Needs Verification", "Not Eligible"])

    def _matches(item):
        return (cat_filter == "All" or item["category"] == cat_filter) and (
            status_filter == "All" or item["status"] == status_filter
        )

    filtered = [s for s in all_items if _matches(s)]

    m1, m2, m3 = st.columns(3)
    m1.metric("Eligible", len(results["eligible"]))
    m2.metric("Needs Verification", len(results["needs_verification"]))
    m3.metric("Not Eligible", len(results["not_eligible"]))

    export_rows = [
        {
            "Scheme": s["name"],
            "Category": s["category"],
            "Status": s["status"],
            "Benefit": s["benefit"],
            "Required Documents": s["docs"],
            "Why / Why Not": " | ".join(s["reasons"]),
            "Last Verified": s.get("last_verified", last_verified),
            "Official Portal": s["link"],
        }
        for s in filtered
    ]
    if export_rows:
        export_df = pd.DataFrame(export_rows)
        st.download_button(
            label="⬇️ Download Summary (CSV)",
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name="agriwise_scheme_eligibility_summary.csv",
            mime="text/csv",
        )

    badge_colors = {
        "Eligible": "#2e7d32",
        "Needs Verification": "#ef6c00",
        "Not Eligible": "#c62828",
    }

    for s in filtered:
        safe_name = html.escape(s["name"])
        safe_cat = html.escape(s["category"])
        safe_status = html.escape(s["status"])
        safe_benefit = html.escape(s["benefit"])
        safe_desc = html.escape(s["eligibility_desc"])
        safe_docs = html.escape(s["docs"])
        safe_state_note = html.escape(s.get("state_note", ""))
        safe_verified = html.escape(s.get("last_verified", last_verified))
        safe_link = html.escape(s["link"], quote=True)
        color = badge_colors.get(s["status"], "#2e7d32")

        st.markdown(f"""
            <div class="scheme-card" style="border-left-color: {color};">
                <h4>{safe_name} <span style="font-size:0.8rem; color:{color};">[{safe_status}]</span> <span style="font-size:0.8rem; color:#555;">({safe_cat})</span></h4>
                <p><strong>Benefit:</strong> {safe_benefit}</p>
                <p><strong>Eligibility:</strong> {safe_desc}</p>
                <p><strong>Documents Required:</strong> {safe_docs}</p>
                <p style="font-size:0.85rem; color:#555;"><strong>{html.escape(results['state'])} Note:</strong> {safe_state_note} • Last verified: {safe_verified}</p>
                <a href="{safe_link}" target="_blank" rel="noopener noreferrer">Official Portal ↗</a>
            </div>
        """, unsafe_allow_html=True)
        with st.expander(f"Why / Why Not: {s['name']}"):
            for r in s["reasons"]:
                st.write(f"- {r}")

    st.caption("Disclaimer: eKYC, Aadhaar seeding, and land-record verification are mandatory prerequisites even when screening rules pass.")


# ----------------- PROFILE PAGE -----------------
def show_profile_page(user):
    st.title("👤 Farmer Profile")
    st.json({
        "Full Name": user["full_name"],
        "Username": user["username"],
        "Email": user["email"],
        "Phone": user["phone"],
        "State": user["state"],
        "District": user["district"],
        "Land Size (Acres)": user["land_size"],
        "Soil Type": user["soil_type"],
        "Ownership Type": user["farmer_type"],
    })


# ----------------- ROUTER -----------------
if not st.session_state.logged_in:
    show_auth_page()
else:
    user = st.session_state.user
    with st.sidebar:
        st.title("🌱 AgriWise")
        st.caption(f"Logged in as **{user['full_name']}**")
        nav = st.radio(
            "Navigation",
            ["Home", "Crop Advisory Bot", "Government Schemes", "My Profile"],
            index=["Home", "Crop Advisory Bot", "Government Schemes", "My Profile"].index(st.session_state.nav_page)
        )
        st.session_state.nav_page = nav
        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.rerun()

    if nav == "Home":
        show_home_page(user)
    elif nav == "Crop Advisory Bot":
        show_advisor_page()
    elif nav == "Government Schemes":
        show_schemes_page(user)
    elif nav == "My Profile":
        show_profile_page(user)
