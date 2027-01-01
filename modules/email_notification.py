
import smtplib
import streamlit as st
import ssl

from email.message import EmailMessage


# --------------------------------------------------
# EMAIL CONFIGURATION
# --------------------------------------------------

def get_email_credentials():

    sender_email = st.secrets.get(
        "EMAIL_ADDRESS",
        ""
    )

    sender_password = st.secrets.get(
        "EMAIL_PASSWORD",
        ""
    )

    return sender_email, sender_password


# --------------------------------------------------
# COMMON EMAIL SENDER
# --------------------------------------------------

def send_email(message):

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False, "Gmail credentials are missing."

    try:

        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=30,
            context=context
        ) as server:

            server.login(
                sender_email,
                sender_password
            )

            server.send_message(message)

        return True, "Email sent successfully!"

    except Exception as error:

        return False, (
            f"Email sending failed: "
            f"{type(error).__name__}: {error}"
        )


# --------------------------------------------------
# CREATE EMAIL MESSAGE
# --------------------------------------------------

def create_email_message(subject, candidate_email, body):

    sender_email, sender_password = get_email_credentials()

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender_email
    message["To"] = candidate_email

    message.set_content(body)

    return message


# --------------------------------------------------
# SEND ASSESSMENT INVITATION EMAIL
# --------------------------------------------------

def send_assessment_email(
    candidate_name,
    candidate_email,
    assessment_link
):

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False, "Gmail credentials are missing."

    try:

        message = create_email_message(
            "HireSense AI - Assessment Invitation",
            candidate_email,
            f"""
Hello {candidate_name},

Congratulations! Your application has been shortlisted.

You are invited to complete your HireSense AI assessment.

Your Assessment Link:
{assessment_link}

Please complete your assessment within 48 hours.

Best Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception as error:

        return False, str(error)


# --------------------------------------------------
# SEND APPLICATION CONFIRMATION EMAIL
# --------------------------------------------------

def send_application_confirmation(
    candidate_name,
    candidate_email,
    position
):

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False

    try:

        message = create_email_message(
            "HireSense AI - Application Received",
            candidate_email,
            f"""
Dear {candidate_name},

Thank you for applying through HireSense AI!

Your application has been successfully received.

Application Details:

Position: {position}
Email: {candidate_email}

Your application is currently under review.

We will notify you about the next steps through email.

Regards,
HireSense AI Recruitment Team
"""
        )

        success, result = send_email(message)

        return success

    except Exception as error:

        print(
            "Application confirmation email failed:",
            error
        )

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

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False, "Gmail credentials are missing."

    try:

        if status.lower() in [
            "approved",
            "shortlisted"
        ]:

            subject = (
                "HireSense AI - You Have Been Shortlisted"
            )

            body = f"""
Dear {candidate_name},

Congratulations!

Your application for {position} has been shortlisted.

You will receive further instructions about the assessment process.

Regards,
HireSense AI Recruitment Team
"""

        elif status.lower() in [
            "rejected",
            "not selected"
        ]:

            subject = (
                "HireSense AI - Application Update"
            )

            body = f"""
Dear {candidate_name},

Thank you for applying for {position} through HireSense AI.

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

        message = create_email_message(
            subject,
            candidate_email,
            body
        )

        return send_email(message)

    except Exception as error:

        return False, str(error)


# --------------------------------------------------
# SEND ASSESSMENT RESULT EMAIL
# --------------------------------------------------

def send_assessment_result_email(report):

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False, "Gmail credentials are missing."

    if (
        report.get("Aptitude Score") is None
        or report.get("DSA Score") is None
    ):

        return False, (
            "Both assessments are not completed yet."
        )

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

Aptitude Score: {report['Aptitude Score']}%
DSA Score: {report['DSA Score']}%
Overall Score: {report['Overall Score']}%

Performance Recommendation:
{report['Recommendation']}

Thank you for participating in the HireSense AI recruitment process.

Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception as error:

        return False, str(error)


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

    sender_email, sender_password = get_email_credentials()

    if not sender_email or not sender_password:

        return False, "Gmail credentials are missing."

    try:

        meeting_information = (
            meeting_link
            if meeting_link
            else "Will be shared separately."
        )

        message = create_email_message(
            "HireSense AI - Interview Invitation",
            candidate_email,
            f"""
Dear {candidate_name},

Congratulations!

You are invited for an interview through HireSense AI.

INTERVIEW DETAILS:

Position: {position}

Interview Date: {interview_date}

Interview Time: {interview_time}

Interviewer: {interviewer}

Interview Type: {interview_type}

Meeting Link:
{meeting_information}

Please be available at the scheduled time.

We wish you all the best!

Best Regards,
HireSense AI Recruitment Team
"""
        )

        return send_email(message)

    except Exception as error:

        return False, (
            f"Interview email failed: "
            f"{type(error).__name__}: {error}"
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

    if not candidate_email or "@" not in candidate_email:

        return False, "Invalid candidate email address."

    try:

        decision = str(decision).strip().title()

        if decision == "Select":

            subject = "HireSense AI - Congratulations! You Are Selected"

            body = f"""
Dear {candidate_name},

Congratulations!

We are pleased to inform you that you have been selected
for the position of {position}.

Your Final Performance Score: {final_score}/100

Our recruitment team will contact you regarding the
next steps in the hiring process.

We appreciate your effort and wish you success!

Best Regards,
HireSense AI Recruitment Team
"""

        elif decision == "Hold":

            subject = "HireSense AI - Application Update"

            body = f"""
Dear {candidate_name},

Thank you for participating in the recruitment process
for the position of {position}.

Your application is currently on hold for further review.

Your Final Performance Score: {final_score}/100

Our recruitment team will update you when a final
decision is available.

Regards,
HireSense AI Recruitment Team
"""

        elif decision == "Reject":

            subject = "HireSense AI - Recruitment Update"

            body = f"""
Dear {candidate_name},

Thank you for your interest in the position of {position}.

After reviewing your overall performance, we regret to
inform you that you have not been selected at this stage.

Your Final Performance Score: {final_score}/100

We appreciate your time and effort and wish you success
in your future career.

Regards,
HireSense AI Recruitment Team
"""

        else:

            return False, "No email available for this decision."

        message = create_email_message(
            subject,
            candidate_email,
            body
        )

        return send_email(message)

    except Exception as error:

        return False, (
            f"Final selection email failed: "
            f"{type(error).__name__}: {error}"
        )
