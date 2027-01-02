
import streamlit as st
from streamlit_autorefresh import st_autorefresh
import secrets
import pandas as pd
import time

from pathlib import Path
from datetime import datetime, timedelta

from modules.aptitude import generate_aptitude_test
from modules.dsa import generate_dsa_test, evaluate_dsa_test
from modules.candidate_report import generate_candidate_report
from modules.candidate_report import (
    generate_candidate_report,
    create_pdf_report
)

from modules.email_notification import send_application_confirmation
from modules.auth import login_user, logout_user, add_user, change_password
from modules.email_notification import send_shortlisting_email
from modules.email_notification import send_assessment_result_email
from modules.candidate_ranking import generate_candidate_rankings
from modules.candidate_recommendation import recommend_candidates
from modules.candidate_profile import get_candidate_profile
from modules.candidate_timeline import get_candidate_timeline
from modules.interview_management import (
    schedule_interview,
    get_all_interviews,
    update_interview_status,
    delete_interview
)
from modules.email_notification import send_interview_invitation
from modules.interview_feedback import (
    save_interview_feedback,
    get_all_feedback,
    get_candidate_feedback
)
from modules.final_selection import (
    generate_final_selection_report,
    get_final_selection_summary
)
from modules.hiring_analytics import (
    generate_hiring_analytics,
    get_hiring_analytics_summary
)
from modules.email_notification import send_final_selection_email
from modules.email_tracking import (
    was_final_email_sent,
    record_final_email
)
from modules.email_history import (
    get_email_history,
    get_email_history_summary
)



# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------


def generate_assessment_link(candidate_id, candidate_name, candidate_email):

    token = secrets.token_urlsafe(24)

    expiry_date = datetime.now() + timedelta(hours=48)

    invitation_data = {
        "Token": token,
        "Candidate ID": candidate_id,
        "Candidate Name": candidate_name,
        "Candidate Email": candidate_email,
        "Status": "Pending",
        "Expiry": expiry_date.strftime("%Y-%m-%d %H:%M:%S")
    }

    invites_path = Path("data/assessment_invites.csv")
    invites_path.parent.mkdir(parents=True, exist_ok=True)

    new_invite = pd.DataFrame([invitation_data])

    if invites_path.exists():

        existing_invites = pd.read_csv(invites_path)

        existing_invites = existing_invites[
            existing_invites["Candidate ID"] != candidate_id
        ]

        updated_invites = pd.concat(
            [existing_invites, new_invite],
            ignore_index=True
        )

        updated_invites.to_csv(
            invites_path,
            index=False
        )

    else:

        new_invite.to_csv(
            invites_path,
            index=False
        )

    assessment_link = (
        f"http://localhost:8501/?assessment={token}"
    )

    return assessment_link

def update_invitation_status(token, new_status):

    invites_path = Path("data/assessment_invites.csv")

    if not invites_path.exists():
        return

    invitations = pd.read_csv(invites_path)

    matching = invitations["Token"].astype(str) == str(token)

    invitations.loc[matching, "Status"] = new_status

    invitations.to_csv(invites_path, index=False)


def get_approved_candidates():

    shortlist_path = Path("data/shortlisted_candidates.csv")

    if not shortlist_path.exists():
        return pd.DataFrame()

    try:
        candidates = pd.read_csv(shortlist_path)

        if candidates.empty:
            return pd.DataFrame()

        if "Candidate ID" not in candidates.columns:
            return pd.DataFrame()

        if "Name" not in candidates.columns:
            return pd.DataFrame()

        if "Email" not in candidates.columns:
            return pd.DataFrame()

        if "Shortlist Status" in candidates.columns:
            candidates = candidates[
                candidates["Shortlist Status"] == "Approved"
            ]

        return candidates.dropna(
            subset=["Candidate ID", "Name", "Email"]
        )

    except Exception:
        return pd.DataFrame()


def clear_assessment_answers(prefix):

    keys_to_delete = [
        key for key in list(st.session_state.keys())
        if key.startswith(prefix)
    ]

    for key in keys_to_delete:
        del st.session_state[key]


def save_assessment_result(
    candidate_id,
    candidate_name,
    assessment_type,
    result
):
    results_folder = Path("data")
    results_folder.mkdir(parents=True, exist_ok=True)

    results_path = results_folder / "assessment_results.csv"

    result_data = {
        "Candidate ID": candidate_id,
        "Candidate Name": candidate_name,
        "Assessment": assessment_type,
        "Total Questions": result["total_questions"],
        "Correct Answers": result["correct_answers"],
        "Incorrect Answers": result["incorrect_answers"],
        "Unattempted": result["unanswered"],
        "Score (%)": result["percentage"],
        "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    new_result = pd.DataFrame([result_data])

    if results_path.exists():
        new_result.to_csv(
            results_path,
            mode="a",
            header=False,
            index=False
        )
    else:
        new_result.to_csv(
            results_path,
            index=False
        )

def send_assessment_result_once(candidate_id):

    notifications_path = Path("data/email_notifications.csv")

    # Generate candidate report
    report = generate_candidate_report(candidate_id)

    if report is None:
        return

    # Wait until both assessments are completed
    if (
        report["Aptitude Score"] is None
        or report["DSA Score"] is None
    ):
        return

    # Check whether email was already sent
    if notifications_path.exists():

        notifications = pd.read_csv(notifications_path)

        already_sent = notifications[
            (notifications["Candidate ID"] == candidate_id)
            & (notifications["Notification Type"] == "Assessment Results")
            & (notifications["Status"] == "Sent")
        ]

        if not already_sent.empty:
            return

    # Send result email
    success, message = send_assessment_result_email(report)

    if success:

        notification_data = {
            "Candidate ID": candidate_id,
            "Notification Type": "Assessment Results",
            "Status": "Sent",
            "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        new_notification = pd.DataFrame([notification_data])

        if notifications_path.exists():

            new_notification.to_csv(
                notifications_path,
                mode="a",
                header=False,
                index=False
            )

        else:

            new_notification.to_csv(
                notifications_path,
                index=False
            )

        st.success(message)

    else:
        st.warning(message)


def secure_download_button(*args, allowed_roles=None, **kwargs):
    """
    Render a download button only for an authenticated user whose role
    is permitted to access the current page.
    """
    if not st.session_state.get("logged_in", False):
        st.error("Access denied. Please log in to download this file.")
        return False

    current_role = st.session_state.get("role")
    current_page = globals().get("page")
    permissions = globals().get("role_permissions", {})

    if (
        current_role not in permissions
        or current_page not in permissions.get(current_role, [])
        or (
            allowed_roles is not None
            and current_role not in allowed_roles
        )
    ):
        st.error("Access denied. You do not have permission to download this file.")
        return False

    return st.download_button(*args, **kwargs)


def read_validated_candidate_resume(resume_path):
    """
    Read a candidate resume only when it is a PDF inside data/resumes,
    is a regular file, and does not exceed the 5 MB upload limit.
    """
    try:
        resume_root = Path("data/resumes").resolve()
        requested_path = Path(str(resume_path)).resolve()

        requested_path.relative_to(resume_root)

        if not requested_path.is_file():
            return None

        if requested_path.stat().st_size > 5 * 1024 * 1024:
            return None

        resume_bytes = requested_path.read_bytes()

        if not resume_bytes.startswith(b"%PDF-"):
            return None

        return resume_bytes

    except (OSError, ValueError, TypeError):
        return None

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="HireSense AI",
    page_icon="🎯",
    layout="wide"
)



# --------------------------------------------------
# CANDIDATE INVITATION AND ASSESSMENT PORTAL
# --------------------------------------------------

assessment_token = st.query_params.get("assessment")

if assessment_token:

    invites_path = Path("data/assessment_invites.csv")

    if not invites_path.exists():
        st.error("Invitation records not found.")
        st.stop()

    invitations = pd.read_csv(invites_path)

    matching_invite = invitations[
        invitations["Token"].astype(str) == str(assessment_token)
    ]

    if matching_invite.empty:
        st.error("Invalid assessment invitation link.")
        st.stop()

    invite = matching_invite.iloc[0]

    expiry_date = pd.to_datetime(
        invite["Expiry"],
        errors="coerce"
    )

    if invite["Status"] not in ["Pending", "In Progress"]:
        st.error("This invitation is no longer active.")
        st.stop()

    if pd.isna(expiry_date) or expiry_date <= datetime.now():
        st.error("This assessment invitation has expired.")
        st.stop()

    candidate_id = invite["Candidate ID"]
    candidate_name = invite["Candidate Name"]

    st.title("🎯 HireSense AI - Candidate Portal")

    st.success(f"Welcome, {candidate_name}!")

    st.info("Your invitation has been verified successfully.")

    st.subheader("Select Your Assessment")


    active_assessment = (
        st.session_state.get("candidate_token") == assessment_token
        and st.session_state.get("candidate_assessment") in ["Aptitude", "DSA"]
    )

    if active_assessment:

        assessment_type = st.session_state.candidate_assessment

        st.info(
            f"Your {assessment_type} assessment is currently active. "
            "You cannot switch assessments."
        )

    else:

        assessment_type = st.selectbox(
            "Choose assessment",
            ["Aptitude", "DSA"]
        )

    results_path = Path("data/assessment_results.csv")

    already_completed = False

    if results_path.exists():

        previous_results = pd.read_csv(results_path)

        already_completed = not previous_results[
            (previous_results["Candidate ID"].astype(str) == str(candidate_id))
            & (previous_results["Assessment"] == assessment_type)
        ].empty

    if already_completed:

        st.warning(
            f"You have already completed the {assessment_type} assessment."
        )

    else:

        if st.button("Start Assessment"):

            if st.session_state.get("candidate_token") == assessment_token:

                st.warning("You already have an active assessment.")

            else:

                if assessment_type == "Aptitude":
                    test = generate_aptitude_test()
                else:
                    test = generate_dsa_test(10)

                st.session_state.candidate_test = test
                st.session_state.candidate_assessment = assessment_type
                st.session_state.candidate_token = assessment_token
                update_invitation_status(
                    assessment_token,
                    "In Progress"
                )
                st.session_state.assessment_start_time = datetime.now()
                st.session_state.assessment_duration = 15 * 60

                st.rerun()





        if (
            st.session_state.get("candidate_token") == assessment_token
            and st.session_state.get("candidate_assessment") == assessment_type
        ):

            test = st.session_state.candidate_test

            st.divider()

            st.subheader(f"{assessment_type} Assessment")
            st_autorefresh(
                interval=1000,
                key="assessment_timer_refresh"
            )
            # Countdown timer
            elapsed_time = (
                datetime.now() - st.session_state.assessment_start_time
            ).total_seconds()

            remaining_time = max(
                0,
                st.session_state.assessment_duration - int(elapsed_time)
            )

            minutes = remaining_time // 60
            seconds = remaining_time % 60

            st.warning(
            f"⏳ Time Remaining: {minutes:02d}:{seconds:02d}"
            )

            # Collect answers continuously
            candidate_answers = {}

            for i, question in enumerate(test):

                st.write(
                    f"Q{i + 1}. {question['question']}"
                )

                candidate_answers[i] = st.radio(
                    "Select your answer:",
                    question["options"],
                    index=None,
                    key=f"candidate_{assessment_type}_{assessment_token[:8]}_{i}"
                )



            # Manual or automatic submission
            submitted = st.button("Submit Assessment")

            if submitted or remaining_time <= 0:

                if assessment_type == "Aptitude":

                    correct = 0
                    incorrect = 0
                    unanswered = 0

                    for i, question in enumerate(test):

                        answer = candidate_answers[i]

                        if answer is None:
                            unanswered += 1

                        elif answer == question["answer"]:
                            correct += 1

                        else:
                            incorrect += 1

                    total = len(test)

                    percentage = (
                        correct / total * 100 if total else 0
                    )

                    result = {
                        "total_questions": total,
                        "correct_answers": correct,
                        "incorrect_answers": incorrect,
                        "unanswered": unanswered,
                        "percentage": round(percentage, 2)
                    }

                else:

                    result = evaluate_dsa_test(
                        test,
                        candidate_answers
                    )

                save_assessment_result(
                    candidate_id,
                    candidate_name,
                    assessment_type,
                    result
                )

                st.session_state.candidate_token = None
                st.session_state.candidate_assessment = None

                st.success("Assessment submitted successfully!")

                if remaining_time <= 0 and not submitted:
                    st.warning(
                        "Time is up! Your assessment was automatically submitted."
                    )

                st.metric(
                    "Your Assessment Score",
                    f"{result['percentage']}%"
                )

                col1, col2, col3 = st.columns(3)

                col1.metric("Correct", result["correct_answers"])
                col2.metric("Incorrect", result["incorrect_answers"])
                col3.metric("Unattempted", result["unanswered"])

            st.stop()

# --------------------------------------------------
# MAIN HEADING
# --------------------------------------------------

st.title("🎯 HireSense AI")

st.subheader(
    "AI-Powered Recruitment and Assessment Platform"
)

st.write(
    "Find the right candidates through intelligent "
    "resume screening, aptitude tests and DSA assessments."
)

st.divider()


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

st.sidebar.title("HireSense AI")
st.sidebar.write("Recruitment Portal")



# --------------------------------------------------
# LOGIN & ROLE-BASED ACCESS
# --------------------------------------------------


# --------------------------------------------------
# LOGIN AND CANDIDATE APPLICATION TRACKING
# --------------------------------------------------

if not assessment_token and not st.session_state.get("logged_in", False):

    st.title("HireSense AI")
    st.write("Welcome to the recruitment portal.")

    login_tab, tracking_tab = st.tabs([
        "Recruiter / Admin Login",
        "Track Application"
    ])


    # ----------------------------------------------
    # RECRUITER LOGIN
    # ----------------------------------------------

    with login_tab:

        st.subheader("Login")

        username = st.text_input(
            "Username",
            key="login_username"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", key="login_button"):

            if "login_attempts" not in st.session_state:
                st.session_state.login_attempts = 0

            if "login_lock_until" not in st.session_state:
                st.session_state.login_lock_until = 0

            if time.time() < st.session_state.login_lock_until:

                remaining = int(
                    st.session_state.login_lock_until - time.time()
                )

                st.error(
                    f"Too many failed attempts. "
                    f"Try again in {remaining} seconds."
                )

            elif login_user(username, password):

                st.session_state.login_attempts = 0
                st.session_state.login_lock_until = 0

                st.success("Login successful!")
                st.rerun()

            else:

                st.session_state.login_attempts += 1

                if st.session_state.login_attempts >= 5:

                    st.session_state.login_lock_until = time.time() + 300

                    st.error(
                        "Too many failed attempts. "
                        "Login locked for 5 minutes."
                    )

                else:

                    st.error(
                        f"Invalid username or password. "
                        f"Attempts remaining: "
                        f"{5 - st.session_state.login_attempts}"
                    )


    with tracking_tab:

        st.subheader("Track Your Application")
        st.write("Enter your Candidate ID and registered email address.")

        candidate_id = st.text_input(
            "Candidate ID",
            key="tracking_candidate_id"
        )

        candidate_email = st.text_input(
            "Registered Email",
            key="tracking_email"
        )

        if st.button("Track Application", key="track_button"):

            if not candidate_id.strip() or not candidate_email.strip():
                st.warning("Please enter both Candidate ID and Email.")

            else:
                candidates_path = Path("data/candidates.csv")

                if not candidates_path.exists():
                    st.error("Candidate records not found.")

                else:
                    candidates = pd.read_csv(candidates_path)

                    matching_candidate = candidates[
                        (candidates["Candidate ID"].astype(str) == candidate_id.strip())
                        &
                        (candidates["Email"].astype(str).str.lower() == candidate_email.strip().lower())
                    ]

                    if matching_candidate.empty:
                        st.error("No application found. Check your Candidate ID and email.")

                    else:
                        candidate = matching_candidate.iloc[0]

                        st.success("Application found!")

                        st.divider()
                        st.subheader("Candidate Information")

                        col1, col2 = st.columns(2)

                        with col1:
                            st.write(f"**Name:** {candidate.get('Name', 'N/A')}")
                            st.write(f"**Position:** {candidate.get('Position', 'N/A')}")
                            st.write(f"**Experience:** {candidate.get('Experience', 'N/A')}")

                        with col2:
                            st.write(f"**Candidate ID:** {candidate.get('Candidate ID', 'N/A')}")

                            application_date = candidate.get("Application Date", "Not available")

                            if pd.isna(application_date) or str(application_date).strip() == "":
                                application_date = "Not available"

                            st.write(f"**Application Date:** {application_date}")

                        st.divider()
                        st.subheader("Recruitment Progress")

                        shortlist_status = str(
                            candidate.get("Shortlist Status", "Pending")
                        )

                        final_status = str(
                            candidate.get("Final Status", "Under Review")
                        )

                        invites_path = Path("data/assessment_invites.csv")
                        invitation_status = "Not Invited"

                        if invites_path.exists():
                            invites = pd.read_csv(invites_path)

                            if "Candidate ID" in invites.columns and "Status" in invites.columns:
                                matching_invites = invites[
                                    invites["Candidate ID"].astype(str) == candidate_id.strip()
                                ]

                                if not matching_invites.empty:
                                    invitation_status = str(
                                        matching_invites.iloc[-1]["Status"]
                                    )

                        results_path = Path("data/assessment_results.csv")

                        aptitude_completed = False
                        dsa_completed = False

                        if results_path.exists():
                            results = pd.read_csv(results_path)

                            if "Candidate ID" in results.columns and "Assessment" in results.columns:
                                candidate_results = results[
                                    results["Candidate ID"].astype(str) == candidate_id.strip()
                                ]

                                aptitude_completed = candidate_results[
                                    "Assessment"
                                ].astype(str).str.lower().eq("aptitude").any()

                                dsa_completed = candidate_results[
                                    "Assessment"
                                ].astype(str).str.lower().eq("dsa").any()

                        st.write(f"**Shortlisting:** {shortlist_status}")
                        st.write(f"**Assessment Invitation:** {invitation_status}")

                        col1, col2 = st.columns(2)

                        with col1:
                            st.metric(
                                "Aptitude Assessment",
                                "Completed" if aptitude_completed else "Pending"
                            )

                        with col2:
                            st.metric(
                                "DSA Assessment",
                                "Completed" if dsa_completed else "Pending"
                            )

                        # Calculate progress
                        progress = 20

                        if shortlist_status.lower() in ["approved", "shortlisted"]:
                            progress += 20

                        if invitation_status.lower() not in ["not invited", "pending"]:
                            progress += 10

                        if aptitude_completed:
                            progress += 25

                        if dsa_completed:
                            progress += 25

                        if final_status.lower() not in ["under review", "pending", "nan"]:
                            progress = 100

                        progress = min(progress, 100)

                        st.divider()
                        st.subheader("Overall Progress")

                        st.progress(progress / 100)
                        st.write(f"**Progress: {progress}%**")

                        st.divider()
                        st.subheader("Final Recruitment Decision")

                        if final_status.lower() == "selected":
                            st.success("Congratulations! You have been selected.")

                        elif final_status.lower() in ["rejected", "not selected"]:
                            st.error("Your application was not selected.")

                        else:
                            st.info(f"Final Status: {final_status}")

                        if aptitude_completed and dsa_completed:
                            st.success("Both assessments have been completed.")

                        elif aptitude_completed or dsa_completed:
                            st.info("One assessment is completed. The other is still pending.")

                        else:
                            st.info("Assessment completion is pending.")

    st.stop()



# --------------------------------------------------
# SIDEBAR AND ROLE-BASED NAVIGATION
# --------------------------------------------------

# --------------------------------------------------
# CANDIDATE ACCESS
# --------------------------------------------------

if assessment_token:

    page = "Candidate Portal"

# --------------------------------------------------
# ADMIN / RECRUITER ACCESS
# --------------------------------------------------

else:

    current_role = st.session_state.get("role")
    current_username = st.session_state.get("username")

    # --------------------------------------------------
    # ROLE PERMISSIONS
    # --------------------------------------------------

    role_permissions = {

        "Admin": [
            "Home",
            "Candidate Portal",
            "Admin Management",
            "Recruiter Dashboard",
            "Resume Screening",
            "Candidate Shortlisting",
            "Aptitude Assessment",
            "DSA Assessment",
            "Performance Dashboard",
            "Recruiter Analytics",
            "Candidate Report",
            "Candidate Ranking",
            "Candidate Profile",
            "Interview Management",
            "Interview Feedback",
            "Final Selection",
            "Hiring Analytics",
            "Email Notification History"
        ],

        "Recruiter": [
            "Home",
            "Recruiter Dashboard",
            "Resume Screening",
            "Candidate Shortlisting",
            "Performance Dashboard",
            "Recruiter Analytics",
            "Candidate Report",
            "Candidate Ranking",
            "Email Notification History"
        ]
    }

    # --------------------------------------------------
    # VERIFY USER ROLE
    # --------------------------------------------------

    if not current_username or current_role not in role_permissions:

        st.error("Unauthorized user. Please log in again.")
        st.stop()

    # --------------------------------------------------
    # SIDEBAR USER INFORMATION
    # --------------------------------------------------

    st.sidebar.success(
        f"Logged in as: {current_username}"
    )

    st.sidebar.write(
        f"Role: {current_role}"
    )

    # --------------------------------------------------
    # LOGOUT
    # --------------------------------------------------

    if st.sidebar.button("Logout", key="logout_button"):

        logout_user()
        st.rerun()

    # --------------------------------------------------
    # CHANGE PASSWORD
    # --------------------------------------------------

    with st.sidebar.expander("🔐 Change Password"):

        current_password = st.text_input(
            "Current Password",
            type="password",
            key="current_password"
        )

        new_password = st.text_input(
            "New Password",
            type="password",
            key="new_password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Update Password", key="update_password_button"):

            if not current_password or not new_password or not confirm_password:

                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:

                st.error("New passwords do not match.")

            else:

                success, message = change_password(
                    current_username,
                    current_password,
                    new_password
                )

                if success:
                    st.success(message)
                else:
                    st.error(message)

    # --------------------------------------------------
    # ROLE-BASED NAVIGATION
    # --------------------------------------------------

    menu_options = role_permissions[current_role]

    page = st.sidebar.radio(
        "Navigate",
        menu_options,
        key="main_navigation"
    )

    # --------------------------------------------------
    # PAGE-LEVEL SECURITY CHECK
    # --------------------------------------------------

    if page not in role_permissions.get(current_role, []):

        st.error(
            "Access denied. You do not have permission "
            "to access this page."
        )

        st.stop()

# --------------------------------------------------
# END OF ROLE-BASED NAVIGATION
# --------------------------------------------------

# --------------------------------------------------
# HOME
# --------------------------------------------------

if page == "Home":

    st.header("Welcome to HireSense AI")

    st.write(
        "A smart recruitment platform that helps "
        "recruiters identify and evaluate candidates."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Modules", "3")

    with col2:
        st.metric("Assessment Types", "2")

    with col3:
        st.metric("Platform", "AI Powered")

    st.divider()

    st.subheader("Our Features")

    st.markdown("""
    - 📄 Automated Resume Screening
    - 🎯 Candidate Matching and Ranking
    - 👥 Recruiter Shortlisting
    - 🧠 Live Aptitude Assessment
    - 💻 DSA Assessment
    - 📊 Candidate Performance Reports
    """)


# --------------------------------------------------
# ADMIN MANAGEMENT
# --------------------------------------------------


elif page == "Admin Management":

    st.header("Admin Management")
    st.write("Create and manage recruiter accounts.")

    if st.session_state.get("role") != "Admin":
        st.error("Access denied.")
        st.stop()

    users_path = Path("data/users.csv")

    # CREATE RECRUITER
    st.subheader("Create New Recruiter")

    with st.form("create_recruiter_form"):

        new_username = st.text_input("Recruiter Username")

        new_password = st.text_input(
            "Recruiter Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        create_account = st.form_submit_button(
            "Create Recruiter Account"
        )

        if create_account:

            if not new_username.strip() or not new_password:
                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            else:
                success, message = add_user(
                    new_username.strip(),
                    new_password,
                    "Recruiter"
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    st.divider()

    # USER ACCOUNT OVERVIEW
    st.subheader("Registered User Accounts")

    if users_path.exists():

        users = pd.read_csv(users_path)

        users["Active"] = (
            users["Active"].astype(str).str.lower() == "true"
        )

        total_users = len(users)
        active_users = int(users["Active"].sum())
        inactive_users = total_users - active_users

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Users", total_users)
        col2.metric("Active Users", active_users)
        col3.metric("Inactive Users", inactive_users)

        st.divider()

        # SEARCH AND FILTER
        st.subheader("Search and Filter Users")

        search_user = st.text_input(
            "Search by username"
        )

        role_filter = st.selectbox(
            "Filter by Role",
            ["All", "Admin", "Recruiter"]
        )

        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "Active", "Inactive"]
        )

        filtered_users = users.copy()

        if search_user:
            filtered_users = filtered_users[
                filtered_users["Username"].str.contains(
                    search_user,
                    case=False,
                    na=False
                )
            ]

        if role_filter != "All":
            filtered_users = filtered_users[
                filtered_users["Role"] == role_filter
            ]

        if status_filter == "Active":
            filtered_users = filtered_users[
                filtered_users["Active"] == True
            ]

        elif status_filter == "Inactive":
            filtered_users = filtered_users[
                filtered_users["Active"] == False
            ]

        display_users = filtered_users[
            ["Username", "Role", "Active"]
        ].copy()

        display_users["Status"] = display_users["Active"].map(
            {True: "Active", False: "Inactive"}
        )

        display_users = display_users.drop(
            columns=["Active"]
        )

        st.dataframe(
            display_users,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # MANAGE RECRUITER ACCOUNTS
        st.subheader("Manage Recruiter Accounts")

        recruiters = users[
            users["Role"] == "Recruiter"
        ]

        if not recruiters.empty:

            selected_recruiter = st.selectbox(
                "Select Recruiter",
                recruiters["Username"].tolist()
            )

            selected_user = users[
                users["Username"] == selected_recruiter
            ].iloc[0]

            current_status = bool(selected_user["Active"])

            st.write(
                f"Current Status: {'Active' if current_status else 'Inactive'}"
            )

            if current_status:

                if st.button("Deactivate Recruiter"):

                    users.loc[
                        users["Username"] == selected_recruiter,
                        "Active"
                    ] = False

                    users.to_csv(
                        users_path,
                        index=False
                    )

                    st.success("Recruiter deactivated successfully!")
                    st.rerun()

            else:

                if st.button("Activate Recruiter"):

                    users.loc[
                        users["Username"] == selected_recruiter,
                        "Active"
                    ] = True

                    users.to_csv(
                        users_path,
                        index=False
                    )

                    st.success("Recruiter activated successfully!")
                    st.rerun()

        else:
            st.info("No recruiter accounts available.")

    else:
        st.warning("User database not found.")


# --------------------------------------------------
# CANDIDATE PORTAL
# --------------------------------------------------




elif page == "Candidate Portal":

    import uuid
    import re

    st.header("📝 Candidate Registration")

    st.write(
        "Register and submit your resume for recruitment."
    )

    MAX_RESUME_SIZE = 5 * 1024 * 1024  # 5 MB

    with st.form("candidate_registration"):

        st.subheader("Personal Information")

        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        phone = st.text_input("Phone Number")

        st.subheader("Job Information")

        position = st.selectbox(
            "Applying For",
            [
                "Python Developer",
                "Data Analyst",
                "Machine Learning Engineer",
                "Web Developer",
                "Software Engineer"
            ]
        )

        experience = st.selectbox(
            "Experience Level",
            [
                "Fresher",
                "Less than 1 year",
                "1-2 years",
                "2-5 years",
                "5+ years"
            ]
        )

        st.subheader("Upload Resume")

        resume = st.file_uploader(
            "Upload your resume (PDF only, maximum 5 MB)",
            type=["pdf"]
        )

        consent = st.checkbox(
            "I agree to submit my information for recruitment evaluation."
        )

        submit = st.form_submit_button(
            "Submit Application"
        )

    if submit:

        name = name.strip()
        email = email.strip().lower()
        phone = phone.strip()

        email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
        phone_pattern = r"^[6-9]\d{9}$"

        if not name or not email or not phone:

            st.error(
                "Please complete all personal information."
            )

        elif not re.fullmatch(email_pattern, email):

            st.error(
                "Please enter a valid email address."
            )

        elif not re.fullmatch(phone_pattern, phone):

            st.error(
                "Enter a valid 10-digit Indian mobile number."
            )

        elif resume is None:

            st.error(
                "Please upload your resume."
            )

        elif not consent:

            st.error(
                "Please provide consent before submitting."
            )

        else:

            resume_bytes = resume.getvalue()

            # --------------------------------------------------
            # RESUME SIZE VALIDATION
            # --------------------------------------------------

            if len(resume_bytes) > MAX_RESUME_SIZE:

                st.error(
                    "Resume is too large. Maximum allowed size is 5 MB."
                )

            # --------------------------------------------------
            # PDF FILE VALIDATION
            # --------------------------------------------------

            elif not resume_bytes.startswith(b"%PDF-"):

                st.error(
                    "Invalid PDF file. Please upload a valid PDF resume."
                )

            else:

                csv_path = Path("data/candidates.csv")

                duplicate_email = False

                # --------------------------------------------------
                # DUPLICATE EMAIL CHECK
                # --------------------------------------------------

                if csv_path.exists():

                    try:

                        existing_candidates = pd.read_csv(
                            csv_path
                        )

                        if "Email" in existing_candidates.columns:

                            duplicate_email = (
                                existing_candidates["Email"]
                                .fillna("")
                                .astype(str)
                                .str.strip()
                                .str.lower()
                                .eq(email)
                                .any()
                            )

                    except Exception:

                        st.error(
                            "Unable to read candidate records. "
                            "Please contact the administrator."
                        )

                        st.stop()

                if duplicate_email:

                    st.error(
                        "An application with this email already exists."
                    )

                else:

                    # --------------------------------------------------
                    # SECURE RANDOM RESUME FILENAME
                    # --------------------------------------------------

                    resume_folder = Path("data/resumes")

                    file_id = str(uuid.uuid4())

                    file_path = resume_folder / f"{file_id}.pdf"

                    candidate_data = {

                        "Candidate ID": file_id,
                        "Name": name,
                        "Email": email,
                        "Phone": phone,
                        "Position": position,
                        "Experience": experience,
                        "Resume": str(file_path),
                        "Shortlist Status": "Pending",

                        "Application Date": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),

                        "Final Status": "Under Review"
                    }

                    try:

                        # Create resume storage directory
                        resume_folder.mkdir(
                            parents=True,
                            exist_ok=True
                        )

                        # Save uploaded resume
                        with open(file_path, "xb") as file:

                            file.write(resume_bytes)

                        new_candidate = pd.DataFrame(
                            [candidate_data]
                        )

                        if csv_path.exists():

                            existing_candidates = pd.read_csv(
                                csv_path
                            )

                            for column in candidate_data.keys():

                                if column not in existing_candidates.columns:

                                    existing_candidates[column] = ""

                            updated_candidates = pd.concat(
                                [
                                    existing_candidates,
                                    new_candidate
                                ],
                                ignore_index=True
                            )

                        else:

                            updated_candidates = new_candidate

                        # Save candidate records
                        updated_candidates.to_csv(
                            csv_path,
                            index=False
                        )

                        # --------------------------------------------------
                        # APPLICATION CONFIRMATION EMAIL
                        # --------------------------------------------------

                        try:

                            email_sent = send_application_confirmation(
                                name,
                                email,
                                position
                            )

                        except Exception:

                            email_sent = False

                        if email_sent:

                            st.success(
                                "Application confirmation email sent successfully!"
                            )

                        else:

                            st.warning(
                                "Application saved successfully, "
                                "but confirmation email could not be sent."
                            )

                        st.success(
                            "🎉 Application submitted successfully!"
                        )

                        st.info(
                            f"Your Candidate ID: {file_id}"
                        )

                        st.write(
                            "Please save your Candidate ID for future reference."
                        )

                    except Exception:

                        # Remove the newly uploaded resume if saving fails
                        if file_path.exists():

                            try:
                                file_path.unlink()
                            except OSError:
                                pass

                        st.error(
                            "Unable to save your application. "
                            "Please try again or contact the administrator."
                        )

# --------------------------------------------------
# RECRUITER DASHBOARD
# --------------------------------------------------



# --------------------------------------------------
# RECRUITER DASHBOARD
# --------------------------------------------------

elif page == "Recruiter Dashboard":

    from modules.resume_screening import (
        extract_resume_text,
        extract_skills,
        calculate_matching_score
    )

    st.header("👨‍💼 Recruiter Dashboard")

    st.write(
        "View, search, filter and evaluate candidate applications."
    )

    csv_path = Path("data/candidates.csv")

    if not csv_path.exists():

        st.warning("No candidate applications found.")

    else:

        candidates = pd.read_csv(csv_path)

        if candidates.empty:

            st.info("No candidates registered yet.")

        else:

            # ------------------------------------------
            # RECRUITMENT OVERVIEW
            # ------------------------------------------

            st.subheader("📋 Registered Candidates")

            total_candidates = len(candidates)

            st.metric(
                "Total Applications",
                total_candidates
            )

            # Ensure shortlist status is available
            if "Shortlist Status" not in candidates.columns:
                candidates["Shortlist Status"] = "Pending"

            # ------------------------------------------
            # ADVANCED SEARCH AND FILTERS
            # ------------------------------------------

            st.divider()

            st.subheader("🔎 Advanced Candidate Search")

            def reset_recruiter_filters():

                st.session_state["recruiter_search_name"] = ""
                st.session_state["recruiter_search_position"] = "All"
                st.session_state["recruiter_search_experience"] = "All"
                st.session_state["recruiter_search_status"] = "All"
                st.session_state["recruiter_sort"] = "Name (A-Z)"

            if st.button(
                "🔄 Reset All Filters",
                on_click=reset_recruiter_filters
            ):
                pass

            search_name = st.text_input(
                "Search by Candidate Name",
                key="recruiter_search_name"
            )

            position_options = (
                ["All"]
                + candidates["Position"].dropna().unique().tolist()
            )

            search_position = st.selectbox(
                "Filter by Position",
                position_options,
                key="recruiter_search_position"
            )

            experience_options = [
                "All",
                "Fresher",
                "Less than 1 year",
                "1-2 years",
                "2-5 years",
                "5+ years"
            ]

            search_experience = st.selectbox(
                "Filter by Experience",
                experience_options,
                key="recruiter_search_experience"
            )

            status_options = (
                ["All"]
                + candidates["Shortlist Status"].dropna().unique().tolist()
            )

            search_status = st.selectbox(
                "Filter by Shortlist Status",
                status_options,
                key="recruiter_search_status"
            )

            # ------------------------------------------
            # APPLY FILTERS
            # ------------------------------------------

            filtered_candidates = candidates.copy()

            if search_name:

                filtered_candidates = filtered_candidates[
                    filtered_candidates["Name"].astype(str).str.contains(
                        search_name,
                        case=False,
                        na=False
                    )
                ]

            if search_position != "All":

                filtered_candidates = filtered_candidates[
                    filtered_candidates["Position"] == search_position
                ]

            if search_experience != "All":

                filtered_candidates = filtered_candidates[
                    filtered_candidates["Experience"].astype(str)
                    == search_experience
                ]

            if search_status != "All":

                filtered_candidates = filtered_candidates[
                    filtered_candidates["Shortlist Status"] == search_status
                ]

            st.write(
                f"**Matching Candidates: {len(filtered_candidates)}**"
            )

            # ------------------------------------------
            # CANDIDATE SORTING
            # ------------------------------------------

            sort_option = st.selectbox(
                "Sort Candidates By",
                [
                    "Name (A-Z)",
                    "Name (Z-A)",
                    "Experience (Highest First)",
                    "Experience (Lowest First)"
                ],
                key="recruiter_sort"
            )

            # Convert experience labels into sortable values
            experience_order = {
                "Fresher": 0,
                "Less than 1 year": 0.5,
                "1-2 years": 1.5,
                "2-5 years": 3.5,
                "5+ years": 5
            }

            filtered_candidates = filtered_candidates.copy()

            filtered_candidates["_Experience_Sort"] = (
                filtered_candidates["Experience"]
                .astype(str)
                .map(experience_order)
                .fillna(-1)
            )

            if sort_option == "Name (A-Z)":

                filtered_candidates = filtered_candidates.sort_values(
                    "Name",
                    ascending=True
                )

            elif sort_option == "Name (Z-A)":

                filtered_candidates = filtered_candidates.sort_values(
                    "Name",
                    ascending=False
                )

            elif sort_option == "Experience (Highest First)":

                filtered_candidates = filtered_candidates.sort_values(
                    "_Experience_Sort",
                    ascending=False
                )

            elif sort_option == "Experience (Lowest First)":

                filtered_candidates = filtered_candidates.sort_values(
                    "_Experience_Sort",
                    ascending=True
                )

            # ------------------------------------------
            # CANDIDATE TABLE
            # ------------------------------------------

            st.divider()

            st.subheader("📑 Candidate Applications")

            display_columns = [
                "Candidate ID",
                "Name",
                "Email",
                "Position",
                "Experience",
                "Shortlist Status"
            ]

            st.dataframe(
                filtered_candidates[
                    display_columns
                ],
                use_container_width=True,
                hide_index=True
            )

            # ------------------------------------------
            # CANDIDATE PROFILE PREVIEW
            # ------------------------------------------

            st.divider()

            st.subheader("👤 Candidate Profile Preview")

            if not filtered_candidates.empty:

                preview_id = st.selectbox(
                    "Choose Candidate to Preview",
                    filtered_candidates["Candidate ID"].tolist(),
                    format_func=lambda x: (
                        filtered_candidates.loc[
                            filtered_candidates["Candidate ID"] == x,
                            "Name"
                        ].iloc[0]
                    ),
                    key="recruiter_preview_candidate"
                )

                preview_candidate = filtered_candidates[
                    filtered_candidates["Candidate ID"] == preview_id
                ].iloc[0]

                col1, col2 = st.columns(2)

                with col1:

                    st.write(
                        "**Candidate Name:**",
                        preview_candidate["Name"]
                    )

                    st.write(
                        "**Email:**",
                        preview_candidate["Email"]
                    )

                    st.write(
                        "**Position:**",
                        preview_candidate["Position"]
                    )

                with col2:

                    st.write(
                        "**Experience:**",
                        preview_candidate["Experience"]
                    )

                    st.write(
                        "**Candidate ID:**",
                        preview_candidate["Candidate ID"]
                    )

                    st.write(
                        "**Shortlist Status:**",
                        preview_candidate["Shortlist Status"]
                    )

                # --------------------------------------
                # CANDIDATE SKILLS PREVIEW
                # --------------------------------------

                st.divider()

                st.subheader("🛠️ Candidate Skills")

                if "Skills" in preview_candidate.index:

                    st.write(preview_candidate["Skills"])

                else:

                    preview_resume = Path(
                        preview_candidate["Resume"]
                    )

                    if preview_resume.exists():

                        try:

                            preview_text = extract_resume_text(
                                str(preview_resume)
                            )

                            preview_skills = extract_skills(
                                preview_text
                            )

                            if preview_skills:
                                st.write(", ".join(preview_skills))
                            else:
                                st.info("No skills detected in this resume.")

                        except Exception as error:

                            st.warning(
                                f"Unable to extract candidate skills: {error}"
                            )

                    else:

                        st.info("Resume file not found.")

            else:

                st.info(
                    "No candidates match the selected search filters."
                )

            # ------------------------------------------
            # RESUME ANALYSIS
            # ------------------------------------------

            st.divider()

            st.subheader("🔍 Analyse Candidate Resume")

            if not filtered_candidates.empty:

                selected_id = st.selectbox(
                    "Select Candidate for Resume Analysis",
                    filtered_candidates["Candidate ID"].tolist(),
                    format_func=lambda x: (
                        filtered_candidates.loc[
                            filtered_candidates["Candidate ID"] == x,
                            "Name"
                        ].iloc[0]
                    ),
                    key="recruiter_analysis_candidate"
                )

                candidate = filtered_candidates[
                    filtered_candidates["Candidate ID"] == selected_id
                ].iloc[0]

                st.write(
                    "**Candidate:**",
                    candidate["Name"]
                )

                st.write(
                    "**Applied Position:**",
                    candidate["Position"]
                )

                job_requirements = {
                    "Python Developer": [
                        "Python",
                        "SQL",
                        "Django",
                        "Flask",
                        "Problem Solving"
                    ],
                    "Data Analyst": [
                        "Python",
                        "SQL",
                        "Pandas",
                        "NumPy",
                        "Statistics",
                        "Excel"
                    ],
                    "Machine Learning Engineer": [
                        "Python",
                        "Machine Learning",
                        "Deep Learning",
                        "Pandas",
                        "NumPy",
                        "Statistics"
                    ],
                    "Web Developer": [
                        "HTML",
                        "CSS",
                        "JavaScript",
                        "React",
                        "Python"
                    ],
                    "Software Engineer": [
                        "Python",
                        "Java",
                        "SQL",
                        "Problem Solving",
                        "C++"
                    ]
                }

                required_skills = job_requirements.get(
                    candidate["Position"],
                    []
                )

                if st.button("Analyse Resume"):

                    resume_path = Path(candidate["Resume"])

                    if resume_path.exists():

                        try:

                            resume_text = extract_resume_text(
                                str(resume_path)
                            )

                            candidate_skills = extract_skills(
                                resume_text
                            )

                            score, matched, missing = calculate_matching_score(
                                candidate_skills,
                                required_skills
                            )

                            st.success(
                                "Resume analysed successfully!"
                            )

                            st.metric(
                                "Resume Matching Score",
                                f"{score}%"
                            )

                            st.subheader("✅ Matched Skills")

                            if matched:
                                st.write(", ".join(matched))
                            else:
                                st.write("No matching skills found.")

                            st.subheader("❌ Missing Skills")

                            if missing:
                                st.write(", ".join(missing))
                            else:
                                st.write("No missing skills.")

                            st.subheader("📚 All Extracted Skills")

                            st.write(
                                ", ".join(candidate_skills)
                                if candidate_skills
                                else "No skills detected."
                            )

                            st.info(
                                "This score is an initial screening aid. "
                                "Recruiters should review the resume and "
                                "other candidate evidence before deciding."
                            )

                        except Exception as error:

                            st.error(
                                f"Resume analysis failed: {error}"
                            )

                    else:

                        st.error("Resume file not found.")

            else:

                st.info(
                    "Resume analysis is unavailable because no candidates "
                    "match the selected filters."
                )



# --------------------------------------------------
# RESUME SCREENING
# --------------------------------------------------

elif page == "Resume Screening":

    from modules.resume_screening import (
        extract_resume_text,
        extract_skills,
        calculate_matching_score
    )

    st.header("🏆 AI Candidate Ranking")

    st.write(
        "Compare applicants based on their job-related skills."
    )

    csv_path = Path("data/candidates.csv")

    job_requirements = {
        "Python Developer": [
            "Python", "SQL", "Django",
            "Flask", "Problem Solving"
        ],
        "Data Analyst": [
            "Python", "SQL", "Pandas",
            "NumPy", "Statistics", "Excel"
        ],
        "Machine Learning Engineer": [
            "Python", "Machine Learning",
            "Deep Learning", "Pandas",
            "NumPy", "Statistics"
        ],
        "Web Developer": [
            "HTML", "CSS", "JavaScript",
            "React", "Python"
        ],
        "Software Engineer": [
            "Python", "Java", "SQL",
            "Problem Solving", "C++"
        ]
    }

    if csv_path.exists():

        candidates = pd.read_csv(csv_path)

        positions = list(job_requirements.keys())

        selected_position = st.selectbox(
            "Select Job Position",
            positions
        )

        if st.button("Generate Candidate Rankings"):

            required_skills = job_requirements[
                selected_position
            ]

            results = []

            for _, candidate in candidates.iterrows():

                if candidate["Position"] != selected_position:
                    continue

                resume_path = Path(candidate["Resume"])

                if not resume_path.exists():
                    continue

                try:

                    resume_text = extract_resume_text(
                        str(resume_path)
                    )

                    skills = extract_skills(resume_text)

                    score, matched, missing = calculate_matching_score(
                        skills,
                        required_skills
                    )

                    results.append({
                        "Candidate": candidate["Name"],
                        "Email": candidate["Email"],
                        "Position": candidate["Position"],
                        "Matching Score": score,
                        "Matched Skills": ", ".join(matched),
                        "Missing Skills": ", ".join(missing)
                    })

                except Exception as error:

                    st.warning(
                        f"Could not analyse {candidate['Name']}: {error}"
                    )

            if results:

                ranking_df = pd.DataFrame(results)

                ranking_df = ranking_df.sort_values(
                    by="Matching Score",
                    ascending=False
                ).reset_index(drop=True)

                ranking_df.insert(
                    0,
                    "Rank",
                    range(1, len(ranking_df) + 1)
                )

                st.success("Candidate rankings generated!")

                st.dataframe(
                    ranking_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.subheader("📊 Candidate Score Comparison")

                st.bar_chart(
                    ranking_df.set_index("Candidate")[
                        "Matching Score"
                    ]
                )

            else:

                st.warning(
                    "No candidates found for this job position."
                )

    else:

        st.info("No candidate applications available yet.")



# --------------------------------------------------
# CANDIDATE SHORTLISTING
# --------------------------------------------------


elif page == "Candidate Shortlisting":

    st.header("👥 Candidate Shortlisting")

    st.write("Review applications and make recruitment decisions.")

    csv_path = Path("data/candidates.csv")
    shortlist_path = Path("data/shortlisted_candidates.csv")

    if not csv_path.exists():

        st.warning("No candidates have applied yet.")

    else:

        candidates = pd.read_csv(csv_path)

        if "Shortlist Status" not in candidates.columns:
            candidates["Shortlist Status"] = "Pending"

        # Store original statuses to detect changes
        original_statuses = {
            str(row["Candidate ID"]): str(row["Shortlist Status"])
            for _, row in candidates.iterrows()
        }

        st.subheader("Candidate Applications")

        st.write("Select a recruitment decision for each candidate.")

        for index, candidate in candidates.iterrows():

            with st.container(border=True):

                st.write(f"**{candidate['Name']}**")
                st.write(f"Email: {candidate['Email']}")
                st.write(f"Position: {candidate['Position']}")

                current_status = str(candidate["Shortlist Status"])

                if current_status not in ["Pending", "Approved", "Rejected"]:
                    current_status = "Pending"

                new_status = st.selectbox(
                    "Recruitment Decision",
                    ["Pending", "Approved", "Rejected"],
                    index=["Pending", "Approved", "Rejected"].index(current_status),
                    key=f"decision_{candidate['Candidate ID']}"
                )

                candidates.at[index, "Shortlist Status"] = new_status

        if st.button("Save Shortlisting Decisions"):

            # Save decisions first
            candidates.to_csv(csv_path, index=False)

            shortlisted = candidates[
                candidates["Shortlist Status"] == "Approved"
            ]

            shortlisted.to_csv(shortlist_path, index=False)

            st.success("Shortlisting decisions saved successfully!")

            # Send email only when a decision changes
            st.subheader("Email Notifications")

            emails_sent = 0
            emails_failed = 0

            for _, candidate in candidates.iterrows():

                candidate_id = str(candidate["Candidate ID"])
                new_status = str(candidate["Shortlist Status"])
                old_status = original_statuses.get(candidate_id, "Pending")

                if old_status != new_status:

                    if new_status in ["Approved", "Rejected"]:

                        email_result = send_shortlisting_email(
                            candidate["Name"],
                            candidate["Email"],
                            new_status,
                            candidate["Position"]
                        )

                        email_success, email_message = email_result

                        if email_success:
                            emails_sent += 1
                            st.success(
                                f"Email sent to {candidate['Name']}: {new_status}"
                            )
                        else:
                            emails_failed += 1
                            st.warning(
                                f"Email failed for {candidate['Name']}: {email_message}"
                            )

            st.metric("Approved Candidates", len(shortlisted))

            st.metric("Emails Sent", emails_sent)

            st.metric("Emails Failed", emails_failed)

            st.dataframe(
                shortlisted[
                    ["Candidate ID", "Name", "Email", "Position"]
                ],
                use_container_width=True
            )

        st.divider()

        st.subheader("🔗 Generate Candidate Assessment Link")

        approved_candidates = get_approved_candidates()

        if approved_candidates.empty:

            st.info("No approved candidates available.")

        else:

            selected_id = st.selectbox(
                "Select candidate for assessment invitation",
                approved_candidates["Candidate ID"].tolist(),
                format_func=lambda x: (
                    approved_candidates.loc[
                        approved_candidates["Candidate ID"] == x,
                        "Name"
                    ].iloc[0]
                ),
                key="invitation_candidate"
            )

            selected_candidate = approved_candidates[
                approved_candidates["Candidate ID"] == selected_id
            ].iloc[0]

            if st.button("Generate Assessment Invitation"):

                assessment_link = generate_assessment_link(
                    selected_candidate["Candidate ID"],
                    selected_candidate["Name"],
                    selected_candidate["Email"]
                )

                st.session_state.generated_assessment_link = assessment_link

                email_sent, email_message = send_assessment_email(
                    selected_candidate["Name"],
                    selected_candidate["Email"],
                    assessment_link
                )

                st.success("Assessment invitation generated!")

                if email_sent:
                    st.success(email_message)
                else:
                    st.warning(email_message)

            if "generated_assessment_link" in st.session_state:

                st.text_input(
                    "Candidate Assessment Link",
                    value=st.session_state.generated_assessment_link
                )

                st.info(
                    "The assessment invitation is valid for 48 hours."
                )


# --------------------------------------------------
# APTITUDE ASSESSMENT
# --------------------------------------------------

elif page == "Aptitude Assessment":

    st.header("🧠 Aptitude Assessment")

    st.write(
        "Only approved candidates can take this assessment."
    )

    approved_candidates = get_approved_candidates()

    if approved_candidates.empty:

        st.warning(
            "No approved candidates found. "
            "Please approve candidates in Candidate Shortlisting first."
        )

    else:

        candidate_ids = approved_candidates[
            "Candidate ID"
        ].tolist()

        selected_id = st.selectbox(
            "Select Approved Candidate",
            candidate_ids,
            format_func=lambda x: (
                approved_candidates.loc[
                    approved_candidates["Candidate ID"] == x,
                    "Name"
                ].iloc[0]
                + " - "
                + approved_candidates.loc[
                    approved_candidates["Candidate ID"] == x,
                    "Email"
                ].iloc[0]
            ),
            key="aptitude_candidate_select"
        )

        selected_candidate = approved_candidates[
            approved_candidates["Candidate ID"] == selected_id
        ].iloc[0]

        if st.button("Start Aptitude Test"):

            clear_assessment_answers("aptitude_answer_")

            st.session_state.aptitude_test = generate_aptitude_test()

            st.session_state.aptitude_started = True

            st.session_state.aptitude_candidate = selected_candidate["Name"]

            st.session_state.aptitude_candidate_id = selected_id

            st.rerun()

        if st.session_state.get("aptitude_started", False):

            st.subheader(
                f"Assessment for {st.session_state.aptitude_candidate}"
            )

            test = st.session_state.aptitude_test

            with st.form("aptitude_test_form"):

                candidate_answers = {}

                for i, question in enumerate(test):

                    st.write(
                        f"Q{i+1}. {question['question']}"
                    )

                    candidate_answers[i] = st.radio(
                        "Select your answer:",
                        question["options"],
                        index=None,
                        key=f"aptitude_answer_{i}"
                    )

                submitted = st.form_submit_button(
                    "Submit Aptitude Assessment"
                )

            if submitted:

                correct = 0
                incorrect = 0
                unanswered = 0

                for i, question in enumerate(test):

                    selected_answer = candidate_answers[i]

                    if selected_answer is None:

                        unanswered += 1

                    elif selected_answer == question["answer"]:

                        correct += 1

                    else:

                        incorrect += 1

                percentage = (
                    correct / len(test) * 100
                    if len(test) > 0 else 0
                )

                st.session_state.aptitude_started = False
                save_assessment_result(

                    st.session_state.aptitude_candidate_id,
                    st.session_state.aptitude_candidate,
                    "Aptitude",
                    {
                        "total_questions": len(test),
                        "correct_answers": correct,
                        "incorrect_answers": incorrect,
                        "unanswered": unanswered,
                        "percentage": round(percentage, 2)
                    }
)

                st.success(
                    "Aptitude Assessment submitted successfully!"
                )

                st.metric(
                    "Aptitude Score",
                    f"{percentage:.2f}%"
                )

                col1, col2, col3 = st.columns(3)

                col1.metric("Correct", correct)

                col2.metric("Incorrect", incorrect)

                col3.metric("Unattempted", unanswered)

                st.write("Total Questions:", len(test))



# --------------------------------------------------
# DSA ASSESSMENT
# --------------------------------------------------

elif page == "DSA Assessment":

    st.header("💻 DSA Assessment")

    st.write(
        "Only approved candidates can take this assessment."
    )

    approved_candidates = get_approved_candidates()

    if approved_candidates.empty:

        st.warning(
            "No approved candidates found. "
            "Please approve candidates in Candidate Shortlisting first."
        )

    else:

        candidate_ids = approved_candidates[
            "Candidate ID"
        ].tolist()

        selected_id = st.selectbox(
            "Select Approved Candidate",
            candidate_ids,
            format_func=lambda x: (
                approved_candidates.loc[
                    approved_candidates["Candidate ID"] == x,
                    "Name"
                ].iloc[0]
                + " - "
                + approved_candidates.loc[
                    approved_candidates["Candidate ID"] == x,
                    "Email"
                ].iloc[0]
            ),
            key="dsa_candidate_select"
        )

        selected_candidate = approved_candidates[
            approved_candidates["Candidate ID"] == selected_id
        ].iloc[0]

        if st.button("Start DSA Assessment"):

            clear_assessment_answers("dsa_answer_")

            st.session_state.dsa_test = generate_dsa_test(10)

            st.session_state.dsa_started = True

            st.session_state.dsa_candidate = selected_candidate["Name"]

            st.session_state.dsa_candidate_id = selected_id

            st.rerun()

        if st.session_state.get("dsa_started", False):

            st.subheader(
                f"DSA Test for {st.session_state.dsa_candidate}"
            )

            test = st.session_state.dsa_test

            with st.form("dsa_test_form"):

                candidate_answers = {}

                for i, question in enumerate(test):

                    st.write(
                        f"Q{i+1}. {question['question']}"
                    )

                    candidate_answers[i] = st.radio(
                        "Select your answer:",
                        question["options"],
                        index=None,
                        key=f"dsa_answer_{i}"
                    )

                submitted = st.form_submit_button(
                    "Submit DSA Assessment"
                )

            if submitted:

                # Evaluate DSA assessment
                result = evaluate_dsa_test(
                    test,
                    candidate_answers
                )

                st.session_state.dsa_result = result

                # Save assessment result
                save_assessment_result(
                    st.session_state.dsa_candidate_id,
                    st.session_state.dsa_candidate,
                    "DSA",
                    result
                )

                # Stop the assessment
                st.session_state.dsa_started = False

                # Automatically send result email
                # only when both assessments are completed
                send_assessment_result_once(
                    st.session_state.dsa_candidate_id
                )

                st.success(
                    "DSA Assessment submitted successfully!"
                )

                st.metric(
                    "DSA Score",
                    f"{result['percentage']}%"
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Correct",
                    result["correct_answers"]
                )

                col2.metric(
                    "Incorrect",
                    result["incorrect_answers"]
                )

                col3.metric(
                    "Unattempted",
                    result["unanswered"]
                )

                st.write(
                    "Total Questions:",
                    result["total_questions"]
                )


# --------------------------------------------------
# RECRUITER PERFORMANCE DASHBOARD
# --------------------------------------------------

elif page == "Performance Dashboard":

    st.header("📊 Recruiter Performance Dashboard")

    st.write(
        "Analyse candidate performance across Aptitude and DSA assessments."
    )

    results_path = Path("data/assessment_results.csv")

    if not results_path.exists():

        st.warning(
            "No assessment results found. "
            "Candidates must complete assessments first."
        )

    else:

        results = pd.read_csv(results_path)

        if results.empty:

            st.warning("Assessment results are empty.")

        else:

            st.subheader("📋 Assessment Results")

            st.dataframe(
                results,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            st.subheader("🏆 Candidate Performance Summary")

            summary = results.pivot_table(
                index=["Candidate ID", "Candidate Name"],
                columns="Assessment",
                values="Score (%)",
                aggfunc="mean"
            ).reset_index()

            summary.columns.name = None

            for assessment in ["Aptitude", "DSA"]:

                if assessment not in summary.columns:
                    summary[assessment] = float("nan")

            # Average only the assessments the candidate has completed.
            summary["Overall Score (%)"] = (
                summary[["Aptitude", "DSA"]].mean(axis=1).round(2)
            )

            summary = summary.sort_values(
                by="Overall Score (%)",
                ascending=False
            ).reset_index(drop=True)

            summary.insert(
                0,
                "Rank",
                range(1, len(summary) + 1)
            )

            st.dataframe(
                summary,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            st.subheader("📈 Candidate Score Comparison")

            chart_data = summary.set_index(
                "Candidate Name"
            )[
                [
                    "Aptitude",
                    "DSA",
                    "Overall Score (%)"
                ]
            ]

            st.bar_chart(chart_data)

            st.divider()

            st.subheader("🔎 Individual Candidate Performance")

            selected_candidate = st.selectbox(
                "Select Candidate",
                summary["Candidate Name"].tolist()
            )

            candidate_result = summary[
                summary["Candidate Name"] == selected_candidate
            ].iloc[0]

            col1, col2, col3 = st.columns(3)

            aptitude_value = candidate_result["Aptitude"]
            dsa_value = candidate_result["DSA"]

            col1.metric(
                "Aptitude Score",
                f"{aptitude_value:.2f}%" if pd.notna(aptitude_value) else "Not completed"
            )

            col2.metric(
                "DSA Score",
                f"{dsa_value:.2f}%" if pd.notna(dsa_value) else "Not completed"
            )

            col3.metric(
                "Overall Score",
                f"{candidate_result['Overall Score (%)']:.2f}%"
            )

# --------------------------------------------------
# RECRUITER ANALYTICS DASHBOARD
# --------------------------------------------------

elif page == "Recruiter Analytics":

    st.header("📊 Recruiter Analytics Dashboard")

    st.write(
        "Get an overview of recruitment activity and candidate performance."
    )

    candidates_path = Path("data/candidates.csv")
    results_path = Path("data/assessment_results.csv")

    if candidates_path.exists():

        candidates = pd.read_csv(candidates_path)

        total_candidates = len(candidates)

        if "Shortlist Status" in candidates.columns:
            approved = candidates[
                candidates["Shortlist Status"] == "Approved"
            ]
        else:
            approved = pd.DataFrame()

        approved_count = len(approved)

        pending_count = (
            candidates["Shortlist Status"].eq("Pending").sum()
            if "Shortlist Status" in candidates.columns
            else 0
        )

        st.subheader("👥 Recruitment Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Candidates", total_candidates)
        col2.metric("Approved Candidates", approved_count)
        col3.metric("Pending Candidates", pending_count)

        st.divider()
        st.subheader("📊 Recruitment Funnel")

        shortlisted_count = (
            candidates["Shortlist Status"].isin(["Approved", "Shortlisted"]).sum()
            if "Shortlist Status" in candidates.columns
            else 0
        )

        funnel_data = pd.DataFrame({
        "Stage": [
            "Registered",
            "Shortlisted",
            "Approved"
        ],
        "Candidates": [
            total_candidates,
            shortlisted_count,
            approved_count
       ]
        })

        st.bar_chart(
            funnel_data.set_index("Stage")
        )

        if results_path.exists():

            results = pd.read_csv(results_path)

            if not results.empty:

                completed = results.drop_duplicates(
                    subset=["Candidate ID", "Assessment"],
                    keep="last"
                )

                completed_candidates = completed[
                    completed["Assessment"].isin(["Aptitude", "DSA"])
                ]

                both_completed = (
                    completed_candidates.groupby("Candidate ID")[
                        "Assessment"
                    ].nunique().eq(2).sum()
                )

                completion_rate = (
                    both_completed / approved_count * 100
                    if approved_count else 0
                )

                st.subheader("📝 Assessment Statistics")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Completed Assessments",
                    len(completed_candidates)
                )

                col2.metric(
                    "Candidates Completed Both",
                    int(both_completed)
                )

                col3.metric(
                    "Full Completion Rate",
                    f"{completion_rate:.2f}%"
                )

                st.divider()
                st.subheader("📋 Assessment Completion Status")

                st.subheader("📋 Assessment Completion Status")

                if not completed_candidates.empty:

                    aptitude_completed = completed_candidates[
                        completed_candidates["Assessment"] == "Aptitude"
                    ]["Candidate ID"].nunique()

                    dsa_completed = completed_candidates[
                        completed_candidates["Assessment"] == "DSA"
                    ]["Candidate ID"].nunique()

                    both_completed = completed_candidates[
                        completed_candidates["Assessment"].isin(["Aptitude", "DSA"])
                    ].groupby("Candidate ID")["Assessment"].nunique().eq(2).sum()

                    col1, col2, col3 = st.columns(3)

                    col1.metric("Aptitude Completed", int(aptitude_completed))
                    col2.metric("DSA Completed", int(dsa_completed))
                    col3.metric("Both Completed", int(both_completed))

                else:
                    st.info("No assessment completion data available.")

                st.subheader("📈 Average Assessment Scores")

                average_scores = (
                    completed_candidates.groupby("Assessment")[
                        "Score (%)"
                    ].mean().round(2)
                )
                if not average_scores.empty:
                    st.bar_chart(average_scores)

                st.divider()

                st.subheader("🏆 Candidate Ranking & Performance")

                performance = completed_candidates.pivot_table(
                    index=["Candidate ID", "Candidate Name"],
                    columns="Assessment",
                    values="Score (%)",
                    aggfunc="mean"
                ).reset_index()

                performance.columns.name = None

                for assessment in ["Aptitude", "DSA"]:
                    if assessment not in performance.columns:
                        performance[assessment] = float("nan")

                performance["Overall Score (%)"] = (
                    performance[["Aptitude", "DSA"]]
                    .mean(axis=1)
                    .round(2)
                )

                performance = performance.sort_values(
                    "Overall Score (%)",
                    ascending=False
                )

                performance.insert(0, "Rank", range(1, len(performance) + 1))

                st.dataframe(
                    performance,
                    use_container_width=True,
                    hide_index=True
                )

                st.success("Candidates ranked according to their overall assessment scores.")
                csv_report = performance.to_csv(index=False).encode("utf-8")

                secure_download_button(
                    label="📥 Download Candidate Performance Report",
                    data=csv_report,
                    file_name="HireSense_Candidate_Performance.csv",
                    mime="text/csv"
                )
                st.divider()

                st.subheader("📊 Candidate Score Comparison")

                chart_data = performance[
                    ["Candidate Name", "Aptitude", "DSA"]
                ].copy()

                chart_data = chart_data.dropna(
                    subset=["Aptitude", "DSA"],
                    how="all"
                )

                if not chart_data.empty:
                    chart_data = chart_data.head(10)
                    chart_data = chart_data.set_index("Candidate Name")
                    st.bar_chart(chart_data)
                else:
                    st.info("No candidate scores available for comparison.")
            else:
                st.info("No assessment results available yet.")

        else:
            st.info("Candidates have not completed any assessments yet.")

    else:
        st.warning("No candidate registration records found.")

# --------------------------------------------------
# CANDIDATE REPORT
# --------------------------------------------------

elif page == "Candidate Report":

    st.header("📄 Candidate Assessment Report")

    st.write(
        "View individual candidate performance and recruitment recommendations."
    )

    candidates_path = Path("data/candidates.csv")

    if not candidates_path.exists():

        st.warning("No candidate records found.")

    else:

        candidates = pd.read_csv(candidates_path)

        if candidates.empty:

            st.warning("No candidates available.")

        else:

            selected_id = st.selectbox(
                "Select Candidate",
                candidates["Candidate ID"].tolist(),
                format_func=lambda x: (
                    candidates.loc[
                        candidates["Candidate ID"] == x,
                        "Name"
                    ].iloc[0]
                )
            )

            if st.button("Generate Candidate Report"):

                report = generate_candidate_report(selected_id)

                if report is None:

                    st.error("Unable to generate candidate report.")

                else:

                    st.success("Candidate report generated!")

                    st.divider()

                    st.subheader("👤 Candidate Information")

                    st.write("**Name:**", report["Candidate Name"])
                    st.write("**Email:**", report["Email"])
                    st.write("**Position:**", report["Position"])
                    st.write("**Experience:**", report["Experience"])

                    st.divider()

                    st.subheader("📊 Assessment Performance")

                    col1, col2, col3 = st.columns(3)

                    aptitude = report["Aptitude Score"]
                    dsa = report["DSA Score"]
                    overall = report["Overall Score"]

                    col1.metric(
                        "Aptitude Score",
                        f"{aptitude:.2f}%" if aptitude is not None else "Pending"
                    )

                    col2.metric(
                        "DSA Score",
                        f"{dsa:.2f}%" if dsa is not None else "Pending"
                    )

                    col3.metric(
                        "Overall Score",
                        f"{overall:.2f}%" if overall is not None else "Pending"
                    )

                    st.divider()

                    st.subheader("🎯 Recruitment Recommendation")

                    recommendation = report["Recommendation"]

                    if recommendation == "Strong Performance":

                        st.success(recommendation)

                    elif recommendation == "Moderate Performance":

                        st.info(recommendation)

                    elif recommendation == "Needs Improvement":

                        st.warning(recommendation)

                    else:

                        st.info(recommendation)

                    st.divider()

                    st.subheader("📥 Download Candidate Report")

                    report_df = pd.DataFrame(
                        [report]
                    )

                    csv_data = report_df.to_csv(
                        index=False
                    ).encode("utf-8")

                    secure_download_button(
                        label="Download Candidate Report (CSV)",
                        data=csv_data,
                        file_name=f"candidate_report_{selected_id}.csv",
                        mime="text/csv"
                    )
                    pdf_data = create_pdf_report(report)

                    secure_download_button(
                        label="📄 Download PDF Report",
                        data=pdf_data,
                        file_name=f"candidate_report_{selected_id}.pdf",
                        mime="application/pdf"
                    )

# --------------------------------------------------
# CANDIDATE RANKING
# --------------------------------------------------





# --------------------------------------------------
# CANDIDATE RANKING
# --------------------------------------------------

elif page == "Candidate Ranking":

    st.header("🏆 AI-Powered Candidate Ranking")

    st.write(
        "Rank candidates and generate explainable hiring recommendations "
        "using Aptitude and DSA assessment performance."
    )

    rankings = generate_candidate_rankings()

    if rankings.empty:

        st.warning(
            "No candidates have completed both assessments yet."
        )

    else:

        # --------------------------------------------------
        # POSITION-WISE CANDIDATE FILTER
        # --------------------------------------------------

        st.subheader("🎯 Filter Candidates by Job Position")

        positions = [
            "All Positions"
        ] + sorted(
            rankings["Position"].dropna().astype(str).unique().tolist()
        )

        selected_position = st.selectbox(
            "Select Job Position",
            positions,
            key="ranking_position_filter"
        )

        if selected_position != "All Positions":

            rankings = rankings[
                rankings["Position"].astype(str) == selected_position
            ].copy()

        # Recalculate ranks
        rankings = rankings.sort_values(
            by=["Overall Score", "Candidate ID"],
            ascending=[False, True]
        ).reset_index(drop=True)

        rankings["Rank"] = rankings["Overall Score"].rank(
            ascending=False,
            method="min"
        ).astype(int)

        if rankings.empty:

            st.warning(
                "No candidates found for this position."
            )

        else:

            # --------------------------------------------------
            # SUMMARY METRICS
            # --------------------------------------------------

            total_candidates = len(rankings)

            average_score = rankings["Overall Score"].mean()

            highest_score = rankings["Overall Score"].max()

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Candidates Ranked",
                total_candidates
            )

            col2.metric(
                "Average Score",
                f"{average_score:.2f}%"
            )

            col3.metric(
                "Highest Score",
                f"{highest_score:.2f}%"
            )

            st.divider()

            # --------------------------------------------------
            # TOP CANDIDATE HIGHLIGHT
            # --------------------------------------------------

            st.subheader(
                "🥇 Best Candidate for Selected Position"
            )

            top_candidate = rankings.iloc[0]

            st.success(
                f"Top Candidate: {top_candidate['Name']}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Candidate ID",
                top_candidate["Candidate ID"]
            )

            col2.metric(
                "Overall Score",
                f"{top_candidate['Overall Score']}%"
            )

            col3.metric(
                "Performance",
                top_candidate["Performance"]
            )

            st.write(
                f"**Applied Position:** {top_candidate['Position']}"
            )

            st.divider()

            # --------------------------------------------------
            # TOP THREE CANDIDATES
            # --------------------------------------------------

            st.subheader("🥇 Top Candidates")

            st.dataframe(
                rankings.head(3),
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            # --------------------------------------------------
            # PERFORMANCE CHART
            # --------------------------------------------------

            st.subheader("📈 Candidate Score Comparison")

            chart_data = rankings.set_index("Name")[
                [
                    "Aptitude Score",
                    "DSA Score",
                    "Overall Score"
                ]
            ]

            st.bar_chart(chart_data)

            st.divider()

            # --------------------------------------------------
            # COMPLETE RANKINGS
            # --------------------------------------------------

            st.subheader("📊 Complete Candidate Rankings")

            st.dataframe(
                rankings,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            # --------------------------------------------------
            # CANDIDATE HIRING RECOMMENDATIONS
            # --------------------------------------------------

            st.subheader(
                "🤖 Candidate Hiring Recommendations"
            )

            recommendations = recommend_candidates(rankings)

            st.dataframe(
                recommendations[
                    [
                        "Rank",
                        "Name",
                        "Position",
                        "Aptitude Score",
                        "DSA Score",
                        "Overall Score",
                        "Performance",
                        "Hiring Recommendation",
                        "Recommendation Reason"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            # --------------------------------------------------
            # FILTER RECOMMENDATIONS
            # --------------------------------------------------

            st.subheader(
                "🔍 Filter Hiring Recommendations"
            )

            recommendation_options = [
                "All",
                "Highly Recommended",
                "Recommended",
                "Consider",
                "Not Recommended"
            ]

            selected_recommendation = st.selectbox(
                "Select Recommendation",
                recommendation_options,
                key="recommendation_filter"
            )

            if selected_recommendation == "All":

                filtered_recommendations = recommendations

            else:

                filtered_recommendations = recommendations[
                    recommendations["Hiring Recommendation"]
                    == selected_recommendation
                ]

            st.write(
                f"Candidates found: {len(filtered_recommendations)}"
            )

            st.dataframe(
                filtered_recommendations,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            # --------------------------------------------------
            # DOWNLOAD RECOMMENDATION REPORT
            # --------------------------------------------------

            st.subheader(
                "📥 Download Hiring Recommendation Report"
            )

            csv_data = recommendations.to_csv(
                index=False
            ).encode("utf-8")

            if selected_position == "All Positions":

                report_name = "all_candidate_recommendations.csv"

            else:

                safe_position = selected_position.replace(
                    " ",
                    "_"
                )

                report_name = f"{safe_position}_recommendations.csv"

            secure_download_button(
                label="Download AI Recommendation Report",
                data=csv_data,
                file_name=report_name,
                mime="text/csv"
            )

            st.divider()

            # --------------------------------------------------
            # CANDIDATE COMPARISON SYSTEM
            # --------------------------------------------------

            st.subheader("⚖️ Compare Candidates")

            st.write(
                "Select two or more candidates to compare "
                "their assessment performance and recommendations."
            )

            candidate_labels = {
                str(row["Candidate ID"]):
                f"{row['Name']} ({row['Candidate ID']})"
                for _, row in rankings.iterrows()
            }

            selected_candidates = st.multiselect(
                "Select candidates to compare",
                options=list(candidate_labels.keys()),
                format_func=lambda x: candidate_labels[x],
                key="candidate_comparison_selection"
            )

            if len(selected_candidates) >= 2:

                comparison = rankings[
                    rankings["Candidate ID"].astype(str).isin(
                        selected_candidates
                    )
                ].copy()

                comparison = recommend_candidates(comparison)

                comparison = comparison[
                    [
                        "Rank",
                        "Candidate ID",
                        "Name",
                        "Position",
                        "Aptitude Score",
                        "DSA Score",
                        "Overall Score",
                        "Performance",
                        "Hiring Recommendation"
                    ]
                ]

                st.subheader("📊 Candidate Comparison Results")

                st.dataframe(
                    comparison,
                    use_container_width=True,
                    hide_index=True
                )

                st.subheader("📈 Comparison Score Chart")

                score_chart = comparison.set_index("Name")[
                    [
                        "Aptitude Score",
                        "DSA Score",
                        "Overall Score"
                    ]
                ]

                st.bar_chart(score_chart)

                best_candidate = comparison.sort_values(
                    by="Overall Score",
                    ascending=False
                ).iloc[0]

                st.success(
                    f"Highest overall score: {best_candidate['Name']} "
                    f"({best_candidate['Overall Score']}%)"
                )

            elif len(selected_candidates) == 1:

                st.info(
                    "Select at least two candidates to compare."
                )

            else:

                st.info(
                    "Choose at least two candidates to start comparing."
                )

# --------------------------------------------------
# CANDIDATE PROFILE
# --------------------------------------------------


# --------------------------------------------------
# CANDIDATE PROFILE
# --------------------------------------------------

elif page == "Candidate Profile":

    import pandas as pd
    from pathlib import Path

    st.header("👤 Candidate Profile Dashboard")

    st.write(
        "View candidate application details, assessment scores, "
        "resume, progress and hiring recommendations."
    )

    candidates_path = Path("data/candidates.csv")

    if not candidates_path.exists():

        st.warning("Candidate data file not found.")

    else:

        candidates = pd.read_csv(candidates_path)

        if candidates.empty:

            st.info("No candidates are registered yet.")

        else:

            # --------------------------------------------------
            # SEARCH CANDIDATE
            # --------------------------------------------------

            st.subheader("🔍 Search and Select Candidate")

            search_query = st.text_input(
                "Search by Candidate Name or ID",
                placeholder="Enter candidate name or ID..."
            )

            filtered_candidates = candidates.copy()

            if search_query.strip():

                filtered_candidates = filtered_candidates[
                    filtered_candidates["Name"].astype(str).str.contains(
                        search_query,
                        case=False,
                        na=False
                    )
                    |
                    filtered_candidates["Candidate ID"].astype(str).str.contains(
                        search_query,
                        case=False,
                        na=False
                    )
                ]

            if filtered_candidates.empty:

                st.warning("No matching candidates found.")

                st.stop()

            candidate_ids = (
                filtered_candidates["Candidate ID"]
                .dropna()
                .astype(str)
                .tolist()
            )

            candidate_names = {
                str(row["Candidate ID"]):
                f"{row['Name']} ({row['Candidate ID']})"
                for _, row in filtered_candidates.iterrows()
                if pd.notna(row["Candidate ID"])
            }

            selected_candidate_id = st.selectbox(
                "Choose Candidate",
                candidate_ids,
                format_func=lambda x: candidate_names.get(x, x),
                key="profile_candidate_selector"
            )

            # --------------------------------------------------
            # FETCH CANDIDATE PROFILE
            # --------------------------------------------------

            profile = get_candidate_profile(
                selected_candidate_id
            )

            if profile is None:

                st.error("Candidate profile could not be loaded.")

            else:

                st.divider()

                # --------------------------------------------------
                # PERSONAL INFORMATION
                # --------------------------------------------------

                st.subheader("📋 Personal Information")

                col1, col2 = st.columns(2)

                with col1:

                    st.write("**Candidate ID:**")
                    st.write(profile.get("Candidate ID", "N/A"))

                    st.write("**Name:**")
                    st.write(profile.get("Name", "N/A"))

                    st.write("**Email:**")
                    st.write(profile.get("Email", "N/A"))

                with col2:

                    st.write("**Phone:**")
                    st.write(profile.get("Phone", "N/A"))

                    st.write("**Position:**")
                    st.write(profile.get("Position", "N/A"))

                    st.write("**Experience:**")
                    st.write(profile.get("Experience", "N/A"))

                st.divider()

                # --------------------------------------------------
                # APPLICATION STATUS
                # --------------------------------------------------

                st.subheader("📌 Application Status")

                shortlist_status = profile.get(
                    "Shortlist Status",
                    "Pending"
                )

                final_status = profile.get(
                    "Final Status",
                    "Under Review"
                )

                if pd.isna(shortlist_status):
                    shortlist_status = "Pending"

                if pd.isna(final_status):
                    final_status = "Under Review"

                col1, col2 = st.columns(2)

                with col1:

                    st.write("**Shortlisting Status**")

                    st.info(str(shortlist_status))

                with col2:

                    st.write("**Final Application Status**")

                    st.info(str(final_status))

                st.divider()

                # --------------------------------------------------
                # RESUME VIEWING
                # --------------------------------------------------

                st.subheader("📄 Candidate Resume")

                resume_path = profile.get("Resume")

                if resume_path and pd.notna(resume_path):

                    resume_file_path = Path(str(resume_path))

                    resume_data = read_validated_candidate_resume(
                        resume_file_path
                    )

                    if resume_data is not None:

                        secure_download_button(
                            label="📥 Download Candidate Resume",
                            data=resume_data,
                            file_name=resume_file_path.name,
                            mime="application/pdf",
                            allowed_roles=["Admin"]
                        )

                    else:

                        st.warning(
                            "Resume file is unavailable or failed security validation."
                        )

                else:

                    st.warning(
                        "No resume has been uploaded by this candidate."
                    )

                st.divider()

                # --------------------------------------------------
                # ASSESSMENT PERFORMANCE
                # --------------------------------------------------

                st.subheader("📊 Assessment Performance")

                aptitude_score = profile.get("Aptitude Score")

                dsa_score = profile.get("DSA Score")

                overall_score = profile.get("Overall Score")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Aptitude Score",
                    f"{aptitude_score:.2f}%"
                    if pd.notna(aptitude_score)
                    else "Pending"
                )

                col2.metric(
                    "DSA Score",
                    f"{dsa_score:.2f}%"
                    if pd.notna(dsa_score)
                    else "Pending"
                )

                col3.metric(
                    "Overall Score",
                    f"{overall_score:.2f}%"
                    if pd.notna(overall_score)
                    else "Pending"
                )

                st.divider()

                # --------------------------------------------------
                # ASSESSMENT COMPLETION STATUS
                # --------------------------------------------------

                st.subheader("📝 Assessment Progress")

                aptitude_completed = pd.notna(
                    aptitude_score
                )

                dsa_completed = pd.notna(
                    dsa_score
                )

                col1, col2 = st.columns(2)

                with col1:

                    if aptitude_completed:

                        st.success(
                            "✅ Aptitude Assessment Completed"
                        )

                    else:

                        st.warning(
                            "⏳ Aptitude Assessment Pending"
                        )

                with col2:

                    if dsa_completed:

                        st.success(
                            "✅ DSA Assessment Completed"
                        )

                    else:

                        st.warning(
                            "⏳ DSA Assessment Pending"
                        )

                completed_count = sum([
                    aptitude_completed,
                    dsa_completed
                ])

                st.progress(
                    completed_count / 2,
                    text=f"{completed_count}/2 Assessments Completed"
                )

                st.divider()

                # --------------------------------------------------
                # HIRING RECOMMENDATION
                # --------------------------------------------------

                st.subheader("🤖 Hiring Recommendation")

                if not aptitude_completed or not dsa_completed:

                    recommendation = "Assessment Pending"

                    reason = (
                        "Candidate must complete both assessments "
                        "for a complete recommendation."
                    )

                elif (
                    overall_score >= 75
                    and aptitude_score >= 60
                    and dsa_score >= 60
                ):

                    recommendation = "Highly Recommended"

                    reason = (
                        "Strong performance in both assessments."
                    )

                elif overall_score >= 60:

                    recommendation = "Recommended"

                    reason = (
                        "Good overall assessment performance."
                    )

                elif overall_score >= 50:

                    recommendation = "Consider"

                    reason = (
                        "Moderate performance. Further evaluation recommended."
                    )

                else:

                    recommendation = "Not Recommended"

                    reason = (
                        "Assessment performance is below the expected threshold."
                    )

                st.info(
                    f"**Recommendation:** {recommendation}"
                )

                st.write(
                    f"**Reason:** {reason}"
                )

                st.caption(
                    "This recommendation is based on assessment scores "
                    "and should support, not replace, recruiter judgment."
                )

                st.divider()

                # --------------------------------------------------
                # CANDIDATE ACTIVITY TIMELINE
                # --------------------------------------------------

                st.subheader("🕒 Candidate Activity Timeline")

                timeline = get_candidate_timeline(
                    selected_candidate_id
                )

                if timeline.empty:

                    st.info(
                        "No candidate activity records found."
                    )

                else:

                    st.dataframe(
                        timeline,
                        use_container_width=True,
                        hide_index=True
                    )

                    secure_download_button(
                        label="📥 Download Activity Timeline",
                        data=timeline.to_csv(
                            index=False
                        ).encode("utf-8"),
                        file_name=(
                            f"candidate_{selected_candidate_id}_timeline.csv"
                        ),
                        mime="text/csv"
                    )


                # --------------------------------------------------
                # DOWNLOAD CANDIDATE PROFILE
                # --------------------------------------------------

                st.subheader("📥 Download Candidate Profile")

                profile_data = profile.copy()

                profile_data["Hiring Recommendation"] = recommendation

                profile_data["Recommendation Reason"] = reason

                profile_dataframe = pd.DataFrame(
                    [profile_data]
                )

                csv_data = profile_dataframe.to_csv(
                    index=False
                ).encode("utf-8")

                secure_download_button(
                    label="Download Candidate Profile",
                    data=csv_data,
                    file_name=(
                        f"candidate_{selected_candidate_id}_profile.csv"
                    ),
                    mime="text/csv"
                )

# --------------------------------------------------
# INTERVIEW MANAGEMENT
# --------------------------------------------------

elif page == "Interview Management":

    import pandas as pd
    from pathlib import Path
    from datetime import date, time

    st.header("📅 Interview Management Dashboard")

    st.write(
        "Schedule interviews, manage interview details, "
        "track interview status and send automatic email invitations."
    )

    st.divider()

    # --------------------------------------------------
    # LOAD CANDIDATES
    # --------------------------------------------------

    candidates_path = Path("data/candidates.csv")

    if not candidates_path.exists():

        st.warning("Candidate data file not found.")

    else:

        candidates = pd.read_csv(candidates_path)

        if candidates.empty:

            st.info("No candidates available to schedule interviews.")

        else:

            # --------------------------------------------------
            # SCHEDULE INTERVIEW
            # --------------------------------------------------

            st.subheader("➕ Schedule New Interview")

            candidate_ids = (
                candidates["Candidate ID"]
                .dropna()
                .astype(str)
                .tolist()
            )

            candidate_names = {
                str(row["Candidate ID"]):
                f"{row['Name']} ({row['Candidate ID']})"
                for _, row in candidates.iterrows()
                if pd.notna(row["Candidate ID"])
            }

            with st.form("schedule_interview_form"):

                selected_candidate = st.selectbox(
                    "Select Candidate",
                    candidate_ids,
                    format_func=lambda x: candidate_names.get(x, x)
                )

                selected_data = candidates[
                    candidates["Candidate ID"].astype(str)
                    == str(selected_candidate)
                ].iloc[0]

                candidate_name = str(
                    selected_data.get("Name", "N/A")
                )

                position = str(
                    selected_data.get("Position", "N/A")
                )

                st.write(f"**Candidate:** {candidate_name}")
                st.write(f"**Position:** {position}")

                interview_date = st.date_input(
                    "Interview Date",
                    value=date.today()
                )

                interview_time = st.time_input(
                    "Interview Time",
                    value=time(10, 0)
                )

                interviewer = st.text_input(
                    "Interviewer Name"
                )

                interview_type = st.selectbox(
                    "Interview Type",
                    [
                        "Technical",
                        "HR",
                        "Managerial",
                        "Final Round",
                        "Other"
                    ]
                )

                meeting_link = st.text_input(
                    "Meeting Link (Optional)"
                )

                notes = st.text_area(
                    "Interview Notes (Optional)"
                )

                schedule_button = st.form_submit_button(
                    "📅 Schedule Interview"
                )

                if schedule_button:

                    if not interviewer.strip():

                        st.error(
                            "Please enter the interviewer name."
                        )

                    else:

                        # SAVE INTERVIEW

                        interview_id = schedule_interview(
                            candidate_id=selected_candidate,
                            candidate_name=candidate_name,
                            position=position,
                            interview_date=interview_date,
                            interview_time=interview_time,
                            interviewer=interviewer,
                            interview_type=interview_type,
                            meeting_link=meeting_link,
                            notes=notes
                        )

                        # SEND INTERVIEW INVITATION EMAIL

                        candidate_email = str(
                            selected_data.get("Email", "")
                        ).strip()

                        if (
                            candidate_email
                            and candidate_email.lower() != "nan"
                        ):

                            email_sent, email_message = (
                                send_interview_invitation(
                                    candidate_name=candidate_name,
                                    candidate_email=candidate_email,
                                    position=position,
                                    interview_date=interview_date,
                                    interview_time=interview_time,
                                    interviewer=interviewer,
                                    interview_type=interview_type,
                                    meeting_link=meeting_link
                                )
                            )

                            if email_sent:

                                st.success(
                                    "Interview scheduled and invitation email sent successfully!"
                                )

                            else:

                                st.warning(
                                    "Interview scheduled, but email failed."
                                )

                                st.error(email_message)

                        else:

                            st.warning(
                                "Interview scheduled, but candidate email is missing."
                            )

                        st.success(
                            f"Interview ID: {interview_id}"
                        )

                        st.rerun()

    st.divider()

    # --------------------------------------------------
    # VIEW ALL INTERVIEWS
    # --------------------------------------------------

    st.subheader("📋 All Scheduled Interviews")

    interviews = get_all_interviews()

    if interviews.empty:

        st.info("No interviews have been scheduled yet.")

    else:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Interviews",
            len(interviews)
        )

        col2.metric(
            "Scheduled",
            len(
                interviews[
                    interviews["Status"] == "Scheduled"
                ]
            )
        )

        col3.metric(
            "Completed",
            len(
                interviews[
                    interviews["Status"] == "Completed"
                ]
            )
        )

        st.dataframe(
            interviews,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # UPDATE INTERVIEW STATUS
        # --------------------------------------------------

        st.subheader("✏️ Update Interview Status")

        interview_ids = (
            interviews["Interview ID"]
            .astype(str)
            .tolist()
        )

        selected_interview_id = st.selectbox(
            "Select Interview ID",
            interview_ids,
            key="update_interview_selector"
        )

        selected_interview = interviews[
            interviews["Interview ID"].astype(str)
            == str(selected_interview_id)
        ].iloc[0]

        st.write(
            f"**Candidate:** {selected_interview['Candidate Name']}"
        )

        st.write(
            f"**Interview Date:** {selected_interview['Interview Date']}"
        )

        st.write(
            f"**Current Status:** {selected_interview['Status']}"
        )

        new_status = st.selectbox(
            "Choose New Status",
            [
                "Scheduled",
                "Completed",
                "Cancelled",
                "Rescheduled",
                "No Show"
            ],
            key="new_interview_status"
        )

        if st.button("Update Interview Status"):

            success = update_interview_status(
                selected_interview_id,
                new_status
            )

            if success:

                st.success(
                    "Interview status updated successfully!"
                )

                st.rerun()

            else:

                st.error(
                    "Unable to update interview status."
                )

        st.divider()

        # --------------------------------------------------
        # DELETE INTERVIEW
        # --------------------------------------------------

        st.subheader("🗑️ Delete Interview")

        delete_interview_id = st.selectbox(
            "Select Interview to Delete",
            interview_ids,
            key="delete_interview_selector"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this interview."
        )

        if st.button("Delete Interview", type="primary"):

            if confirm_delete:

                success = delete_interview(
                    delete_interview_id
                )

                if success:

                    st.success(
                        "Interview deleted successfully!"
                    )

                    st.rerun()

                else:

                    st.error(
                        "Unable to delete interview."
                    )

            else:

                st.warning(
                    "Please confirm before deleting the interview."
                )

# --------------------------------------------------
# INTERVIEW FEEDBACK
# --------------------------------------------------

elif page == "Interview Feedback":

    st.title("Interview Feedback & Evaluation")

    st.write(
        "Evaluate candidates based on their interview performance."
    )

    interviews = get_all_interviews()

    if interviews.empty:

        st.warning(
            "No interviews available. Schedule an interview first."
        )

    else:

        completed_interviews = interviews[
            interviews["Status"].astype(str).str.lower()
            == "completed"
        ]

        if completed_interviews.empty:

            st.info(
                "No completed interviews available for evaluation."
            )

        else:

            st.subheader("Select Candidate")

            interview_options = {}

            for _, interview in completed_interviews.iterrows():

                label = (
                    f"{interview['Candidate Name']} "
                    f"({interview['Candidate ID']}) - "
                    f"{interview['Interview ID']}"
                )

                interview_options[label] = interview

            selected_label = st.selectbox(
                "Select Completed Interview",
                list(interview_options.keys())
            )

            selected_interview = interview_options[
                selected_label
            ]

            st.divider()

            st.subheader("Candidate Details")

            col1, col2 = st.columns(2)

            with col1:

                st.write(
                    "**Candidate:**",
                    selected_interview["Candidate Name"]
                )

                st.write(
                    "**Candidate ID:**",
                    selected_interview["Candidate ID"]
                )

            with col2:

                st.write(
                    "**Position:**",
                    selected_interview["Position"]
                )

                st.write(
                    "**Interview ID:**",
                    selected_interview["Interview ID"]
                )

            st.divider()

            st.subheader("Performance Evaluation")

            technical = st.slider(
                "Technical Knowledge",
                1, 10, 5
            )

            communication = st.slider(
                "Communication Skills",
                1, 10, 5
            )

            problem_solving = st.slider(
                "Problem-Solving Skills",
                1, 10, 5
            )

            confidence = st.slider(
                "Confidence",
                1, 10, 5
            )

            overall_score = round(
                (
                    technical
                    + communication
                    + problem_solving
                    + confidence
                ) / 4,
                2
            )

            st.metric(
                "Overall Interview Score",
                f"{overall_score}/10"
            )

            recommendation = st.selectbox(
                "Final Recommendation",
                [
                    "Select",
                    "Hold",
                    "Reject"
                ]
            )

            interviewer_remarks = st.text_area(
                "Interviewer Remarks",
                placeholder="Enter detailed interview feedback..."
            )

            if st.button(
                "Submit Interview Feedback",
                type="primary"
            ):

                if not interviewer_remarks.strip():

                    st.error(
                        "Please enter interviewer remarks."
                    )

                else:

                    existing_feedback = get_candidate_feedback(
                        str(selected_interview["Candidate ID"])
                    )

                    existing_feedback = existing_feedback[
                        existing_feedback["Interview ID"].astype(str)
                        == str(selected_interview["Interview ID"])
                    ]

                    if not existing_feedback.empty:

                        st.warning(
                            "Feedback has already been submitted for this interview."
                        )

                    else:

                        feedback_id = save_interview_feedback(
                            interview_id=str(
                                selected_interview["Interview ID"]
                            ),
                            candidate_id=str(
                                selected_interview["Candidate ID"]
                            ),
                            candidate_name=str(
                                selected_interview["Candidate Name"]
                            ),
                            technical_knowledge=technical,
                            communication_skills=communication,
                            problem_solving=problem_solving,
                            confidence=confidence,
                            recommendation=recommendation,
                            interviewer_remarks=interviewer_remarks
                        )

                        st.success(
                            "Interview feedback submitted successfully!"
                        )

                        st.write(
                            f"Feedback ID: {feedback_id}"
                        )

                        st.rerun()

            st.divider()

            st.subheader("Previous Interview Feedback")

            feedback_data = get_all_feedback()

            if feedback_data.empty:

                st.info(
                    "No interview feedback submitted yet."
                )

            else:

                st.dataframe(
                    feedback_data,
                    use_container_width=True,
                    hide_index=True
                )

# --------------------------------------------------
# FINAL SELECTION DASHBOARD
# --------------------------------------------------


elif page == "Final Selection":

    st.title("Final Candidate Selection")

    st.write(
        "Review candidate performance and make final hiring decisions."
    )

    report = generate_final_selection_report()
    summary = get_final_selection_summary()

    if report.empty:

        st.warning("No candidate data available for final selection.")

    else:

        # --------------------------------------------------
        # SELECTION OVERVIEW
        # --------------------------------------------------

        st.subheader("Selection Overview")

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Total Candidates", summary["Total Candidates"])
        col2.metric("Selected", summary["Selected"])
        col3.metric("On Hold", summary["On Hold"])
        col4.metric("Rejected", summary["Rejected"])
        col5.metric("Pending", summary["Pending"])

        st.divider()

        # --------------------------------------------------
        # CANDIDATE SELECTION REPORT
        # --------------------------------------------------

        st.subheader("Candidate Selection Report")

        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # FILTER CANDIDATES
        # --------------------------------------------------

        st.subheader("Filter Candidates")

        decision_filter = st.selectbox(
            "Select Final Decision",
            [
                "All",
                "Select",
                "Hold",
                "Reject",
                "Pending",
                "Not Eligible"
            ]
        )

        if decision_filter != "All":

            filtered_report = report[
                report["Final Decision"] == decision_filter
            ]

        else:

            filtered_report = report

        st.dataframe(
            filtered_report,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # CANDIDATE PERFORMANCE
        # --------------------------------------------------

        st.subheader("Candidate Performance")

        candidate_options = report[
            ["Candidate ID", "Name"]
        ].copy()

        candidate_options["Display"] = (
            candidate_options["Name"].astype(str)
            + " | "
            + candidate_options["Candidate ID"].astype(str)
        )

        selected_candidate_display = st.selectbox(
            "Choose Candidate",
            candidate_options["Display"].tolist()
        )

        selected_candidate_id = candidate_options.loc[
            candidate_options["Display"] == selected_candidate_display,
            "Candidate ID"
        ].iloc[0]

        selected_candidate = report[
            report["Candidate ID"].astype(str)
            == str(selected_candidate_id)
        ].iloc[0]

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Final Score",
                (
                    f"{selected_candidate['Final Score']}/100"
                    if pd.notna(selected_candidate["Final Score"])
                    else "Pending"
                )
            )

            st.write(
                "**Candidate ID:**",
                selected_candidate["Candidate ID"]
            )

            st.write(
                "**Position:**",
                selected_candidate["Position"]
            )

        with col2:

            st.write(
                "**Final Decision:**",
                selected_candidate["Final Decision"]
            )

            st.write(
                "**Interview Recommendation:**",
                selected_candidate["Interview Recommendation"]
            )

        # --------------------------------------------------
        # FINAL SELECTION EMAIL
        # --------------------------------------------------

        st.subheader("Final Selection Email")

        candidates_data = pd.read_csv("data/candidates.csv")

        candidate_details = candidates_data[
            candidates_data["Candidate ID"].astype(str)
            == str(selected_candidate_id)
        ]

        final_decision = selected_candidate["Final Decision"]

        if not candidate_details.empty:

            candidate_email = candidate_details.iloc[0]["Email"]

            if final_decision in ["Select", "Hold", "Reject"]:

                if pd.isna(candidate_email) or not str(candidate_email).strip():

                    st.error("Candidate email address is missing.")

                elif was_final_email_sent(
                    selected_candidate_id,
                    final_decision
                ):

                    st.success(
                        "Final selection email has already been sent."
                    )

                else:

                    st.write(
                        "Candidate Email:",
                        candidate_email
                    )

                    if st.button(
                        "Send Final Selection Email",
                        key=f"final_email_{selected_candidate_id}"
                    ):

                        success, message = send_final_selection_email(
                            candidate_name=selected_candidate["Name"],
                            candidate_email=str(candidate_email).strip(),
                            position=selected_candidate["Position"],
                            final_score=selected_candidate["Final Score"],
                            decision=final_decision
                        )

                        if success:

                            try:

                                record_final_email(
                                    selected_candidate_id,
                                    candidate_email,
                                    final_decision
                                )

                                st.success(
                                    "Email sent and tracking record saved successfully!"
                                )

                            except Exception as error:

                                st.warning(
                                    f"Email sent, but tracking failed: {error}. "
                                    "Do not resend until tracking is fixed."
                                )

                        else:

                            st.error(message)

            else:

                st.info(
                    "Complete the candidate's evaluation before sending an email."
                )

        else:

            st.error("Candidate email details not found.")

        st.divider()

        # --------------------------------------------------
        # DOWNLOAD FINAL SELECTION REPORT
        # --------------------------------------------------

        st.subheader("Download Final Selection Report")

        csv_data = report.to_csv(
            index=False
        ).encode("utf-8")

        secure_download_button(
            label="Download Selection Report (CSV)",
            data=csv_data,
            file_name="HireSense_Final_Selection_Report.csv",
            mime="text/csv"
        )

# --------------------------------------------------
# HIRING ANALYTICS DASHBOARD
# --------------------------------------------------

elif page == "Hiring Analytics":

    st.title("Hiring Analytics & Insights")

    st.write(
        "Analyze recruitment performance and hiring trends."
    )

    analytics = generate_hiring_analytics()

    if not analytics:

        st.warning(
            "No hiring analytics available yet. "
            "Add candidate data and assessment results first."
        )

    else:

        # --------------------------------------------------
        # HIRING OVERVIEW
        # --------------------------------------------------

        st.subheader("Hiring Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Candidates",
            analytics["Total Candidates"]
        )

        col2.metric(
            "Selected",
            analytics["Selected"]
        )

        col3.metric(
            "Rejected",
            analytics["Rejected"]
        )

        col4.metric(
            "On Hold",
            analytics["On Hold"]
        )

        st.divider()

        # --------------------------------------------------
        # HIRING RATES
        # --------------------------------------------------

        st.subheader("Hiring Performance")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Selection Rate",
            f"{analytics['Selection Rate']}%"
        )

        col2.metric(
            "Rejection Rate",
            f"{analytics['Rejection Rate']}%"
        )

        col3.metric(
            "Pending Candidates",
            analytics["Pending"]
        )

        st.divider()

        # --------------------------------------------------
        # AVERAGE PERFORMANCE SCORES
        # --------------------------------------------------

        st.subheader("Average Candidate Performance")

        average_scores = analytics["Average Scores"]

        score_data = pd.DataFrame({
            "Assessment": list(average_scores.keys()),
            "Average Score": list(average_scores.values())
        })

        st.bar_chart(
            score_data.set_index("Assessment")
        )

        st.divider()

        # --------------------------------------------------
        # DECISION ANALYSIS
        # --------------------------------------------------

        st.subheader("Candidate Decision Analysis")

        decision_data = analytics["Decision Analysis"]

        st.bar_chart(
            decision_data.set_index("Decision")
        )

        st.dataframe(
            decision_data,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # POSITION-WISE ANALYSIS
        # --------------------------------------------------

        st.subheader("Position-wise Candidate Analysis")

        position_data = analytics["Position Analysis"]

        st.bar_chart(
            position_data.set_index("Position")
        )

        st.dataframe(
            position_data,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # POSITION-WISE SELECTION
        # --------------------------------------------------

        st.subheader("Position-wise Hiring Decisions")

        position_selection = analytics["Position Selection"]

        st.dataframe(
            position_selection,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # DOWNLOAD ANALYTICS
        # --------------------------------------------------

        st.subheader("Download Hiring Analytics")

        analytics_csv = position_selection.to_csv(
            index=False
        ).encode("utf-8")

        secure_download_button(
            "Download Hiring Analytics CSV",
            data=analytics_csv,
            file_name="HireSense_Hiring_Analytics.csv",
            mime="text/csv"
        )

elif page == "Email Notification History":

    st.title("Email Notification History")

    st.write(
        "Track and review final selection emails sent to candidates."
    )

    # --------------------------------------------------
    # LOAD EMAIL HISTORY
    # --------------------------------------------------

    history = get_email_history()
    summary = get_email_history_summary()

    if history.empty:

        st.info("No email notification history available yet.")

    else:

        # --------------------------------------------------
        # EMAIL SUMMARY
        # --------------------------------------------------

        st.subheader("Email Summary")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Emails",
            summary["Total Emails"]
        )

        col2.metric(
            "Selected",
            summary["Selected"]
        )

        col3.metric(
            "On Hold",
            summary["On Hold"]
        )

        col4.metric(
            "Rejected",
            summary["Rejected"]
        )

        st.divider()

        # --------------------------------------------------
        # ADD CANDIDATE NAMES
        # --------------------------------------------------

        candidates = pd.read_csv("data/candidates.csv")

        history = history.merge(
            candidates[["Candidate ID", "Name", "Position"]],
            on="Candidate ID",
            how="left"
        )

        # --------------------------------------------------
        # FILTER EMAIL HISTORY
        # --------------------------------------------------

        st.subheader("Filter Email Records")

        decision_filter = st.selectbox(
            "Filter by Decision",
            ["All", "Select", "Hold", "Reject"]
        )

        if decision_filter != "All":

            filtered_history = history[
                history["Decision"] == decision_filter
            ]

        else:

            filtered_history = history.copy()

        st.dataframe(
            filtered_history,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # --------------------------------------------------
        # DOWNLOAD EMAIL HISTORY
        # --------------------------------------------------

        st.subheader("Download Email History")

        csv_data = filtered_history.to_csv(
            index=False
        ).encode("utf-8")

        secure_download_button(
            label="Download Email History (CSV)",
            data=csv_data,
            file_name="HireSense_Email_History.csv",
            mime="text/csv"
        )
