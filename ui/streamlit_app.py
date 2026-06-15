"""
Streamlit UI for the Resume Parser application.
Provides a polished interface for user authentication, uploading resumes, and viewing history.
"""

import streamlit as st
import requests
import io
import csv

def format_url(url: str) -> str:
    """Format a URL to be absolute so it opens correctly in a new tab."""
    if not url:
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return f"https://{url}"
    return url

def convert_resumes_to_csv(resumes_list: list[dict]) -> bytes:
    """Convert a list of parsed resume dicts to a single consolidated CSV string/bytes."""
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        "Name", "Email", "Phone", "Location", "LinkedIn", "GitHub", 
        "Summary", "Work Experience", "Education", "Skills", "Certifications"
    ])
    
    for data in resumes_list:
        if not data:
            continue
        contact = data.get("contact", {})
        
        # Format work experience as block text
        work_list = []
        for exp in data.get("work_experience", []):
            role = exp.get("role") or ""
            company = exp.get("company") or ""
            duration = exp.get("duration") or ""
            resp = "; ".join(exp.get("responsibilities", []))
            work_list.append(f"{role} at {company} ({duration}) - [{resp}]")
        work_str = "\n".join(work_list)
        
        # Format education as block text
        edu_list = []
        for edu in data.get("education", []):
            degree = edu.get("degree") or ""
            institution = edu.get("institution") or ""
            year = edu.get("year") or ""
            edu_list.append(f"{degree} from {institution} ({year})")
        edu_str = "\n".join(edu_list)
        
        skills_str = ", ".join(data.get("skills", []))
        certs_str = ", ".join(data.get("certifications", []))
        
        writer.writerow([
            contact.get("name") or "",
            contact.get("email") or "",
            contact.get("phone") or "",
            contact.get("location") or "",
            contact.get("linkedin") or "",
            contact.get("github") or "",
            data.get("summary") or "",
            work_str,
            edu_str,
            skills_str,
            certs_str
        ])
    
    return output.getvalue().encode("utf-8")

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Resume Parser",
    page_icon="📄",
    layout="wide",
)

API_BASE_URL = "http://localhost:8000"

# ---------------------------------------------------------------------------
# Custom Styling
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    .main .block-container {
        max-width: 900px;
        padding-top: 2rem;
    }
    .app-header {
        text-align: center;
        padding: 1.5rem 0;
        margin-bottom: 2rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 12px;
        color: white;
    }
    .app-header h1 {
        margin: 0;
        font-size: 2.2rem;
        font-weight: 700;
    }
    .app-header p {
        margin: 0.5rem 0 0 0;
        font-size: 1rem;
        opacity: 0.9;
    }
    .exp-card {
        background: white;
        border-left: 4px solid #667eea;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
        border-radius: 0 8px 8px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .skill-tag {
        display: inline-block;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        margin: 0.2rem;
        font-size: 0.85rem;
        font-weight: 500;
    }
    .info-item {
        padding: 0.3rem 0;
        color: #4a5568;
    }
    .info-label {
        font-weight: 600;
        color: #2d3748;
    }
    .success-banner {
        background: #f0fff4;
        border: 1px solid #c6f6d5;
        border-radius: 8px;
        padding: 0.8rem 1.2rem;
        color: #276749;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown("""
<div class="app-header">
    <h1>📄 Resume Parser</h1>
    <p>Upload PDF or DOCX resumes and extract structured information using AI</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Authentication Screen
# ---------------------------------------------------------------------------

def login_signup_screen():
    st.markdown("### 🔐 Secure Log In / Sign Up")
    tab1, tab2 = st.tabs(["🔑 Log In", "👤 Sign Up"])

    with tab1:
        login_username = st.text_input("Username", key="login_user")
        login_password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Log In", type="primary", use_container_width=True):
            if not login_username or not login_password:
                st.error("Please enter both username and password.")
                return
            try:
                res = requests.post(
                    f"{API_BASE_URL}/api/auth/login",
                    json={"username": login_username, "password": login_password},
                    timeout=15
                )
                if res.status_code == 200:
                    data = res.json()
                    st.session_state["jwt_token"] = data["access_token"]
                    st.session_state["username"] = login_username
                    st.success("Logged in successfully!")
                    st.rerun()
                else:
                    detail = res.json().get("detail", "Invalid credentials.")
                    st.error(f"❌ Login failed: {detail}")
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to backend server. Make sure FastAPI is running.")
            except Exception as e:
                st.error(f"❌ Connection error: {e}")

    with tab2:
        signup_username = st.text_input("Username", key="signup_user")
        signup_password = st.text_input("Password", type="password", key="signup_pass")
        signup_confirm = st.text_input("Confirm Password", type="password", key="signup_confirm")
        if st.button("Sign Up", type="primary", use_container_width=True):
            if not signup_username or not signup_password or not signup_confirm:
                st.error("Please fill in all fields.")
                return
            if signup_password != signup_confirm:
                st.error("Passwords do not match.")
                return
            try:
                res = requests.post(
                    f"{API_BASE_URL}/api/auth/signup",
                    json={"username": signup_username, "password": signup_password},
                    timeout=15
                )
                if res.status_code == 200:
                    st.success("🎉 Account created successfully! Please switch to 'Log In' tab.")
                else:
                    detail = res.json().get("detail", "Failed to sign up.")
                    st.error(f"❌ Signup failed: {detail}")
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to backend server. Make sure FastAPI is running.")
            except Exception as e:
                st.error(f"❌ Connection error: {e}")


# ---------------------------------------------------------------------------
# Main Application Screen
# ---------------------------------------------------------------------------

def main_app_screen():
    token = st.session_state["jwt_token"]
    username = st.session_state["username"]

    # Sidebar Header
    st.sidebar.markdown(f"### 👤 Logged in as:\n**{username}**")
    if st.sidebar.button("🔓 Log Out", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🕒 Saved Resumes")

    # Fetch History Details (includes full JSON data)
    resumes_details = []
    headers = {"Authorization": f"Bearer {token}"}
    try:
        res = requests.get(f"{API_BASE_URL}/api/resumes/details", headers=headers, timeout=15)
        if res.status_code == 200:
            resumes_details = res.json().get("resumes", [])
    except Exception as e:
        st.sidebar.error(f"Error fetching history: {e}")

    options = ["➕ Upload New Resumes"]
    for r in resumes_details:
        options.append(f"📄 {r['filename']}")

    # Set dropdown defaults
    default_index = 0
    if "last_doc_id" in st.session_state:
        for idx, r in enumerate(resumes_details):
            if r["document_id"] == st.session_state["last_doc_id"]:
                default_index = idx + 1
                break

    selected_option = st.sidebar.selectbox("Select from history:", options, index=default_index)

    # Download All button in sidebar
    if resumes_details:
        st.sidebar.markdown("---")
        all_details = [item["data"] for item in resumes_details]
        all_csv_data = convert_resumes_to_csv(all_details)
        st.sidebar.download_button(
            label="📥 Download All (CSV)",
            data=all_csv_data,
            file_name="all_parsed_resumes.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_all_csv"
        )

    # 1. Main Form: New Upload
    if selected_option == "➕ Upload New Resumes":
        if "last_doc_id" in st.session_state:
            del st.session_state["last_doc_id"]
            if "last_result" in st.session_state:
                del st.session_state["last_result"]
            st.rerun()

        st.markdown("### 📤 Upload Resumes")
        uploaded_files = st.file_uploader(
            "Choose PDF or DOCX files",
            type=["pdf", "docx"],
            accept_multiple_files=True,
            help="Supported formats: PDF, DOCX",
        )

        if uploaded_files:
            st.markdown(f"**Selected files:** {len(uploaded_files)} file(s) selected")

            if st.button("🔍 Extract Resume Data", type="primary", use_container_width=True):
                success_count = 0
                error_count = 0
                
                progress_bar = st.progress(0)
                status_text = st.empty()

                for idx, uploaded_file in enumerate(uploaded_files):
                    status_text.markdown(f"Parsing file {idx+1}/{len(uploaded_files)}: `{uploaded_file.name}`...")
                    progress_bar.progress(int((idx / len(uploaded_files)) * 100))

                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        headers = {"Authorization": f"Bearer {token}"}
                        response = requests.post(f"{API_BASE_URL}/api/upload", files=files, headers=headers, timeout=60)

                        if response.status_code == 200:
                            result = response.json()
                            document_id = result["document_id"]
                            data = result["data"]

                            st.session_state["last_result"] = data
                            st.session_state["last_doc_id"] = document_id
                            success_count += 1
                        else:
                            error_detail = response.json().get("detail", "Unknown error occurred.")
                            st.error(f"❌ Error parsing `{uploaded_file.name}`: {error_detail}")
                            error_count += 1

                    except requests.exceptions.ConnectionError:
                        st.error(f"❌ Cannot connect to backend server for `{uploaded_file.name}`. Make sure FastAPI is running.")
                        error_count += 1
                    except Exception as e:
                        st.error(f"❌ Unexpected error parsing `{uploaded_file.name}`: {e}")
                        error_count += 1

                progress_bar.progress(100)
                status_text.empty()
                
                if success_count > 0:
                    st.success(f"✅ Successfully parsed {success_count} resume(s)!")
                if error_count > 0:
                    st.warning(f"⚠️ Failed to parse {error_count} resume(s).")
                
                if success_count > 0:
                    st.rerun()

    # 2. Main Form: Selected from History
    else:
        selected_index = options.index(selected_option) - 1
        matched_item = resumes_details[selected_index]
        st.session_state["last_result"] = matched_item["data"]
        st.session_state["last_doc_id"] = matched_item["document_id"]

    # ---------------------------------------------------------------------------
    # Render Display Results
    # ---------------------------------------------------------------------------
    if "last_result" in st.session_state:
        data = st.session_state["last_result"]

        st.markdown("---")
        
        head_col, dl_col = st.columns([3, 1])
        with head_col:
            st.markdown("### 📋 Extracted Resume Data")
        with dl_col:
            csv_data = convert_resumes_to_csv([data])
            candidate_name = data.get("contact", {}).get("name") or "parsed_resume"
            safe_name = "".join([c if c.isalnum() else "_" for c in candidate_name])
            st.download_button(
                label="📥 Download CSV",
                data=csv_data,
                file_name=f"{safe_name}_parsed.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_single_csv"
            )

        with st.expander("📇 Contact Information", expanded=True):
            contact = data.get("contact", {})
            if contact:
                cols = st.columns(2)
                with cols[0]:
                    if contact.get("name"):
                        st.markdown(f'<div class="info-item"><span class="info-label">👤 Name:</span> {contact["name"]}</div>', unsafe_allow_html=True)
                    if contact.get("email"):
                        st.markdown(f'<div class="info-item"><span class="info-label">📧 Email:</span> {contact["email"]}</div>', unsafe_allow_html=True)
                    if contact.get("github"):
                        github_url = format_url(contact["github"])
                        st.markdown(f'<div class="info-item"><span class="info-label">💻 GitHub:</span> <a href="{github_url}" target="_blank">{contact["github"]}</a></div>', unsafe_allow_html=True)
                with cols[1]:
                    if contact.get("phone"):
                        st.markdown(f'<div class="info-item"><span class="info-label">📱 Phone:</span> {contact["phone"]}</div>', unsafe_allow_html=True)
                    if contact.get("location"):
                        st.markdown(f'<div class="info-item"><span class="info-label">📍 Location:</span> {contact["location"]}</div>', unsafe_allow_html=True)
                    if contact.get("linkedin"):
                        linkedin_url = format_url(contact["linkedin"])
                        st.markdown(f'<div class="info-item"><span class="info-label">🔗 LinkedIn:</span> <a href="{linkedin_url}" target="_blank">{contact["linkedin"]}</a></div>', unsafe_allow_html=True)
            else:
                st.info("No contact information found.")

        with st.expander("📝 Professional Summary", expanded=True):
            summary = data.get("summary")
            if summary:
                st.write(summary)
            else:
                st.info("No summary found.")

        with st.expander("💼 Work Experience", expanded=True):
            experiences = data.get("work_experience", [])
            if experiences:
                for exp in experiences:
                    role = exp.get("role", "Unknown Role")
                    company = exp.get("company", "Unknown Company")
                    duration = exp.get("duration", "")
                    st.markdown(
                        f'<div class="exp-card">'
                        f'<strong>{role}</strong> at <strong>{company}</strong>'
                        f'{"<br><em>" + duration + "</em>" if duration else ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    responsibilities = exp.get("responsibilities", [])
                    if responsibilities:
                        for resp in responsibilities:
                            st.markdown(f"  - {resp}")
            else:
                st.info("No work experience found.")

        with st.expander("🎓 Education", expanded=True):
            education_list = data.get("education", [])
            if education_list:
                for edu in education_list:
                    degree = edu.get("degree", "Unknown Degree")
                    institution = edu.get("institution", "Unknown Institution")
                    year = edu.get("year", "")
                    st.markdown(
                        f'<div class="exp-card">'
                        f'<strong>{degree}</strong> — {institution}'
                        f'{"<br><em>" + year + "</em>" if year else ""}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No education entries found.")

        with st.expander("🛠️ Skills", expanded=True):
            skills = data.get("skills", [])
            if skills:
                tags_html = " ".join([f'<span class="skill-tag">{skill}</span>' for skill in skills])
                st.markdown(tags_html, unsafe_allow_html=True)
            else:
                st.info("No skills found.")

        with st.expander("📜 Certifications", expanded=True):
            certifications = data.get("certifications", [])
            if certifications:
                for cert in certifications:
                    st.markdown(f"- {cert}")
            else:
                st.info("No certifications found.")

        with st.expander("🔧 Raw JSON Response"):
            st.json(data)


# ---------------------------------------------------------------------------
# Application Entry Point
# ---------------------------------------------------------------------------

if "jwt_token" not in st.session_state:
    login_signup_screen()
else:
    main_app_screen()
