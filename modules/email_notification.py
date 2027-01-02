
import smtplib
import ssl
import re
import math
import streamlit as st

from urllib.parse import urlsplit
from email.message import EmailMessage
from email.utils import parseaddr


# --------------------------------------------------
# EMAIL CONFIGURATION
# --------------------------------------------------

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
SMTP_TIMEOUT = 30

MAX_EMAIL_BODY_LENGTH = 100000

EMAIL_REGEX = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)


# --------------------------------------------------
# CONFIGURATION HELPERS
# --------------------------------------------------

def get_email_credentials():

    try:
        sender_email = str(
            st.secrets.get("EMAIL_ADDRESS", "")
        ).strip()

        sender_password = str(
            st.secrets.get("EMAIL_PASSWORD", "")
        ).strip()

        return sender_email, sender_password

    except Exception:
        return "", ""


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def is_valid_email(email_address):

    if not isinstance(email_address, str):
        return False

    email_address = email_address.strip()

    if not email_address or len(email_address) > 254:
        return False

    _, parsed_address = parseaddr(email_address)

    if parsed_address != email_address:
        return False

    if not EMAIL_REGEX.fullmatch(parsed_address):
        return False

    local_part, domain = parsed_address.rsplit("@", 1)

    if len(local_part) > 64 or len(domain) > 253:
        return False

    if ".." in local_part or ".." in domain:
        return False

    if local_part.startswith(".") or local_part.endswith("."):
        return False

    if domain.startswith("-") or domain.endswith("-"):
        return False

    return True


def validate_text(value, field_name="Value", max_length=500):

    if not isinstance(value, str):
        return False

    value = value.strip()

    if not value or len(value) > max_length:
        return False

    if "\n" in value or "\r" in value:
        return False

    return True


def validate_score(score):

    if isinstance(score, bool):
        return False

    try:
        value = float(score)

    except (TypeError, ValueError):
        return False

    return (
        math.isfinite(value)
        and 0 <= value <= 100
    )


def validate_assessment_link(link):

    if not isinstance(link, str):
        return False

    link = link.strip()

    if not link or len(link) > 2048:
        return False

    if any(character.isspace() for character in link):
        return False

    try:
        parsed = urlsplit(link)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )

    except Exception:
        return False


# --------------------------------------------------
# CREATE EMAIL MESSAGE
# --------------------------------------------------

def create_email_message(subject, candidate_email, body):

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:
        raise ValueError(
            "Email credentials are not configured."
        )

    if not is_valid_email(sender_email):
        raise ValueError(
            "Sender email configuration is invalid."
        )

    if not is_valid_email(candidate_email):
        raise ValueError(
            "Candidate email address is invalid."
        )

    if not isinstance(subject, str):
        raise ValueError("Invalid email subject.")

    subject = subject.strip()

    if (
        not subject
        or len(subject) > 200
        or "\n" in subject
        or "\r" in subject
    ):
        raise ValueError("Invalid email subject.")

    if not isinstance(body, str):
        raise ValueError("Invalid email body.")

    if not body.strip():
        raise ValueError("Email body cannot be empty.")

    if len(body) > MAX_EMAIL_BODY_LENGTH:
        raise ValueError("Email body is too large.")

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender_email
    message["To"] = candidate_email.strip()

    message.set_content(body)

    return message


# --------------------------------------------------
# COMMON EMAIL SENDER
# --------------------------------------------------

def send_email(message):

    if not isinstance(message, EmailMessage):
        return False, "Invalid email message."

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:
        return False, (
            "Email credentials are missing. Configure "
            "EMAIL_ADDRESS and EMAIL_PASSWORD in Streamlit secrets."
        )

    if not is_valid_email(sender_email):
        return False, (
            "The configured sender email address is invalid."
        )

    try:

        message_sender = str(
            message.get("From", "")
        ).strip()

        if message_sender != sender_email:
            return False, (
                "Email sender does not match the configured account."
            )

        recipient = str(
            message.get("To", "")
        ).strip()

        if not is_valid_email(recipient):
            return False, "Invalid email recipient."

        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            SMTP_HOST,
            SMTP_PORT,
            timeout=SMTP_TIMEOUT,
            context=context
        ) as server:

            server.login(
                sender_email,
                sender_password
            )

            server.send_message(message)

        return True, "Email sent successfully!"

    except Exception:

        return False, (
            "Email sending failed. Check the SMTP configuration "
            "and Gmail App Password, then try again."
        )


# --------------------------------------------------
# SEND ASSESSMENT INVITATION EMAIL
# --------------------------------------------------

def send_assessment_email(
    candidate_name,
    candidate_email,
    assessment_link
):

    if not validate_text(candidate_name, "Candidate name"):
        return False, "Invalid candidate name."

    if not validate_assessment_link(assessment_link):
        return False, "Invalid assessment link."

    try:

        message = create_email_message(
            "HireSense AI - Assessment Invitation",
            candidate_email,
            f"""
Hello {candidate_name.strip()},

Congratulations! Your application has been shortlisted.

You are invited to complete your HireSense AI assessment.

Your Assessment Link:
{assessment_link.strip()}

Please complete your assessment within 48 hours.

Best Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception:

        return False, (
            "Could not prepare the assessment email. "
            "Check the candidate details and email configuration."
        )


# --------------------------------------------------
# SEND APPLICATION CONFIRMATION EMAIL
# --------------------------------------------------

def send_application_confirmation(
    candidate_name,
    candidate_email,
    position
):

    if not validate_text(candidate_name, "Candidate name"):
        return False

    if not validate_text(position, "Position"):
        return False

    try:

        message = create_email_message(
            "HireSense AI - Application Received",
            candidate_email,
            f"""
Dear {candidate_name.strip()},

Thank you for applying through HireSense AI!

Your application has been successfully received.

Application Details:

Position: {position.strip()}
Email: {candidate_email.strip()}

Your application is currently under review.

We will notify you about the next steps through email.

Regards,
HireSense AI Recruitment Team
"""
        )

        success, result = send_email(message)

        return success

    except Exception:
        return False


# --------------------------------------------------
# SEND SHORTLISTING / REJECTION EMAIL
# --------------------------------------------------

def send_shortlisting_email(
    candidate_name,
    candidate_email,
    status,
    position
):

    if not validate_text(candidate_name, "Candidate name"):
        return False, "Invalid candidate name."

    if not validate_text(position, "Position"):
        return False, "Invalid position."

    if not isinstance(status, str):
        return False, "Invalid candidate status."

    normalized_status = status.strip().lower()

    if normalized_status in [
        "approved",
        "shortlisted"
    ]:

        subject = (
            "HireSense AI - You Have Been Shortlisted"
        )

        body = f"""
Dear {candidate_name.strip()},

Congratulations!

Your application for {position.strip()} has been shortlisted.

You will receive further instructions about the assessment process.

Regards,
HireSense AI Recruitment Team
"""

    elif normalized_status in [
        "rejected",
        "not selected"
    ]:

        subject = "HireSense AI - Application Update"

        body = f"""
Dear {candidate_name.strip()},

Thank you for applying for {position.strip()} through HireSense AI.

After reviewing your application, we regret to inform you
that you have not been shortlisted at this stage.

We appreciate your interest and wish you success.

Regards,
HireSense AI Recruitment Team
"""

    else:

        return False, (
            "No notification available for this status."
        )

    try:

        message = create_email_message(
            subject,
            candidate_email,
            body
        )

        return send_email(message)

    except Exception:

        return False, (
            "Could not prepare the shortlisting email. "
            "Check the candidate details and email configuration."
        )


# --------------------------------------------------
# SEND ASSESSMENT RESULT EMAIL
# --------------------------------------------------

def send_assessment_result_email(report):

    if not isinstance(report, dict):
        return False, "Invalid assessment report."

    required_fields = [
        "Email",
        "Candidate Name",
        "Position",
        "Candidate ID",
        "Aptitude Score",
        "DSA Score",
        "Overall Score",
        "Recommendation"
    ]

    if any(
        report.get(field) is None
        for field in required_fields
    ):
        return False, "Assessment report is incomplete."

    if (
        not validate_score(report["Aptitude Score"])
        or not validate_score(report["DSA Score"])
        or not validate_score(report["Overall Score"])
    ):
        return False, "Assessment scores are invalid."

    if not validate_text(
        report["Candidate Name"],
        "Candidate name"
    ):
        return False, "Invalid candidate name."

    if not validate_text(
        report["Position"],
        "Position"
    ):
        return False, "Invalid position."

    if not validate_text(
        report["Candidate ID"],
        "Candidate ID",
        max_length=100
    ):
        return False, "Invalid candidate ID."

    if not validate_text(
        report["Recommendation"],
        "Recommendation"
    ):
        return False, "Invalid recommendation."

    try:

        message = create_email_message(
            "HireSense AI - Assessment Results",
            report["Email"],
            f"""
Dear {report['Candidate Name']},

Your HireSense AI assessments have been completed.

Candidate Details:

Name: {report['Candidate Name']}
Position: {report['Position']}
Candidate ID: {report['Candidate ID']}

Assessment Performance:

Aptitude Score: {float(report['Aptitude Score']):.2f}%
DSA Score: {float(report['DSA Score']):.2f}%
Overall Score: {float(report['Overall Score']):.2f}%

Performance Recommendation:
{report['Recommendation']}

Thank you for participating in the HireSense AI recruitment process.

Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception:

        return False, (
            "Could not prepare the assessment result email. "
            "Check the report data and email configuration."
        )


# --------------------------------------------------
# SEND INTERVIEW INVITATION EMAIL
# --------------------------------------------------

def send_interview_invitation(
    candidate_name,
    candidate_email,
    position,
    interview_date,
    interview_time,
    interviewer,
    interview_type,
    meeting_link=""
):

    fields = [
        (candidate_name, "Candidate name"),
        (position, "Position"),
        (interview_date, "Interview date"),
        (interview_time, "Interview time"),
        (interviewer, "Interviewer"),
        (interview_type, "Interview type")
    ]

    for value, field_name in fields:

        if not validate_text(value, field_name):
            return False, f"Invalid {field_name.lower()}."

    if meeting_link:

        if not validate_assessment_link(meeting_link):
            return False, "Invalid interview meeting link."

        meeting_information = meeting_link.strip()

    else:
        meeting_information = "Will be shared separately."

    try:

        message = create_email_message(
            "HireSense AI - Interview Invitation",
            candidate_email,
            f"""
Dear {candidate_name.strip()},

Congratulations!

You are invited for an interview through HireSense AI.

INTERVIEW DETAILS:

Position: {position.strip()}

Interview Date: {interview_date.strip()}

Interview Time: {interview_time.strip()}

Interviewer: {interviewer.strip()}

Interview Type: {interview_type.strip()}

Meeting Link:
{meeting_information}

Please be available at the scheduled time.

We wish you all the best!

Best Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception:

        return False, (
            "Could not prepare the interview email. "
            "Check the candidate details and email configuration."
        )


# --------------------------------------------------
# SEND FINAL SELECTION RESULT EMAIL
# --------------------------------------------------

def send_final_selection_email(
    candidate_name,
    candidate_email,
    position,
    final_score,
    decision
):

    if not validate_text(candidate_name, "Candidate name"):
        return False, "Invalid candidate name."

    if not validate_text(position, "Position"):
        return False, "Invalid position."

    if not validate_score(final_score):
        return False, "Invalid final performance score."

    if not isinstance(decision, str):
        return False, "Invalid final decision."

    normalized_decision = decision.strip().title()

    if normalized_decision == "Select":

        subject = (
            "HireSense AI - Congratulations! You Are Selected"
        )

        body = f"""
Dear {candidate_name.strip()},

Congratulations!

We are pleased to inform you that you have been selected
for the position of {position.strip()}.

Your Final Performance Score: {float(final_score):.2f}/100

Our recruitment team will contact you regarding the
next steps in the hiring process.

We appreciate your effort and wish you success!

Best Regards,
HireSense AI Recruitment Team
"""

    elif normalized_decision == "Hold":

        subject = "HireSense AI - Application Update"

        body = f"""
Dear {candidate_name.strip()},

Thank you for participating in the recruitment process
for the position of {position.strip()}.

Your application is currently on hold for further review.

Your Final Performance Score: {float(final_score):.2f}/100

Our recruitment team will update you when a final
decision is available.

Regards,
HireSense AI Recruitment Team
"""

    elif normalized_decision == "Reject":

        subject = "HireSense AI - Recruitment Update"

        body = f"""
Dear {candidate_name.strip()},

Thank you for your interest in the position of {position.strip()}.

After reviewing your overall performance, we regret to
inform you that you have not been selected at this stage.

Your Final Performance Score: {float(final_score):.2f}/100

We appreciate your time and effort and wish you success
in your future career.

Regards,
HireSense AI Recruitment Team
"""

    else:

        return False, (
            "No email available for this decision."
        )

    try:

        message = create_email_message(
            subject,
            candidate_email,
            body
        )

        return send_email(message)

    except Exception:

        return False, (
            "Could not prepare the final selection email. "
            "Check the candidate details and email configuration."
        )
