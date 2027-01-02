
import re
import pandas as pd

from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

from modules.email_notification import (
    send_assessment_result_email as send_result_email
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

CANDIDATES_FILE = DATA_DIR / "candidates.csv"
RESULTS_FILE = DATA_DIR / "assessment_results.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024


# --------------------------------------------------
# EMPTY REPORT
# --------------------------------------------------

def empty_report():
    return None


# --------------------------------------------------
# SAFE CSV READER
# --------------------------------------------------

def safe_read_csv(file_path, required_columns):

    try:

        file_path = Path(file_path).resolve(strict=True)

        if not file_path.is_relative_to(DATA_DIR):
            return None

        if not file_path.is_file():
            return None

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return None

        data = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8"
        )

        if not all(
            column in data.columns
            for column in required_columns
        ):
            return None

        return data

    except (
        OSError,
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
        TypeError
    ):

        return None


# --------------------------------------------------
# VALIDATE CANDIDATE ID
# --------------------------------------------------

def validate_candidate_id(candidate_id):

    if candidate_id is None:
        return False

    candidate_id = str(candidate_id).strip()

    if not candidate_id or len(candidate_id) > 100:
        return False

    return bool(
        re.fullmatch(
            r"[A-Za-z0-9_-]+",
            candidate_id
        )
    )


# --------------------------------------------------
# VALIDATE SCORE
# --------------------------------------------------

def validate_score(score):

    try:

        score = float(score)

        if not 0 <= score <= 100:
            return None

        return round(score, 2)

    except (ValueError, TypeError):

        return None


# --------------------------------------------------
# GENERATE CANDIDATE REPORT
# --------------------------------------------------

def generate_candidate_report(candidate_id):

    if not validate_candidate_id(candidate_id):
        return empty_report()

    candidate_id = str(candidate_id).strip()

    # --------------------------------------------------
    # LOAD CANDIDATE DATA
    # --------------------------------------------------

    candidates = safe_read_csv(
        CANDIDATES_FILE,
        [
            "Candidate ID",
            "Name",
            "Email",
            "Position",
            "Experience"
        ]
    )

    if candidates is None or candidates.empty:
        return empty_report()

    candidates = candidates.copy()

    candidates["Candidate ID"] = (
        candidates["Candidate ID"]
        .astype(str)
        .str.strip()
    )

    candidate_rows = candidates[
        candidates["Candidate ID"] == candidate_id
    ]

    if candidate_rows.empty:
        return empty_report()

    candidate = candidate_rows.iloc[0]

    report = {
        "Candidate ID": candidate_id,
        "Candidate Name": str(candidate["Name"]).strip(),
        "Email": str(candidate["Email"]).strip(),
        "Position": str(candidate["Position"]).strip(),
        "Experience": str(candidate["Experience"]).strip()
    }

    # --------------------------------------------------
    # LOAD ASSESSMENT DATA
    # --------------------------------------------------

    aptitude_score = None
    dsa_score = None

    results = safe_read_csv(
        RESULTS_FILE,
        [
            "Candidate ID",
            "Assessment",
            "Score (%)",
            "Date"
        ]
    )

    if results is not None and not results.empty:

        results = results.copy()

        results["Candidate ID"] = (
            results["Candidate ID"]
            .astype(str)
            .str.strip()
        )

        results["Assessment"] = (
            results["Assessment"]
            .astype(str)
            .str.strip()
            .str.casefold()
        )

        # Normalize assessment names.
        results["Assessment"] = results["Assessment"].map({
            "aptitude": "Aptitude",
            "dsa": "DSA"
        })

        candidate_results = results[
            results["Candidate ID"] == candidate_id
        ].copy()

        candidate_results = candidate_results.dropna(
            subset=["Assessment"]
        )

        # --------------------------------------------------
        # VALIDATE SCORES
        # --------------------------------------------------

        candidate_results["Score (%)"] = pd.to_numeric(
            candidate_results["Score (%)"],
            errors="coerce"
        )

        candidate_results = candidate_results[
            candidate_results["Score (%)"].between(0, 100)
        ].copy()

        # --------------------------------------------------
        # VALIDATE DATES
        # --------------------------------------------------

        candidate_results["Parsed Date"] = pd.to_datetime(
            candidate_results["Date"],
            errors="coerce",
            utc=True
        )

        candidate_results = candidate_results.dropna(
            subset=["Parsed Date"]
        )

        # --------------------------------------------------
        # GET LATEST ASSESSMENT RESULTS
        # --------------------------------------------------

        if not candidate_results.empty:

            candidate_results = candidate_results.sort_values(
                by=["Parsed Date"],
                ascending=True,
                kind="stable"
            )

            latest_results = candidate_results.drop_duplicates(
                subset=["Assessment"],
                keep="last"
            )

            for _, row in latest_results.iterrows():

                score = validate_score(
                    row["Score (%)"]
                )

                if row["Assessment"] == "Aptitude":
                    aptitude_score = score

                elif row["Assessment"] == "DSA":
                    dsa_score = score

    # --------------------------------------------------
    # CALCULATE OVERALL SCORE
    # --------------------------------------------------

    report["Aptitude Score"] = aptitude_score
    report["DSA Score"] = dsa_score

    available_scores = [
        score
        for score in [aptitude_score, dsa_score]
        if score is not None
    ]

    if available_scores:

        overall_score = (
            sum(available_scores) / len(available_scores)
        )

        report["Overall Score"] = round(
            overall_score,
            2
        )

    else:

        overall_score = None
        report["Overall Score"] = None

    # --------------------------------------------------
    # GENERATE RECOMMENDATION
    # --------------------------------------------------

    if overall_score is None:

        recommendation = "Assessment Pending"

    elif overall_score >= 85:

        recommendation = "Excellent Performance"

    elif overall_score >= 75:

        recommendation = "Strong Performance"

    elif overall_score >= 60:

        recommendation = "Good Performance"

    elif overall_score >= 50:

        recommendation = "Moderate Performance"

    else:

        recommendation = "Needs Improvement"

    report["Recommendation"] = recommendation

    return report


# --------------------------------------------------
# CREATE PDF REPORT
# --------------------------------------------------

def create_pdf_report(report):

    if not isinstance(report, dict):
        return None

    required_fields = [
        "Candidate ID",
        "Candidate Name",
        "Email",
        "Position",
        "Experience",
        "Aptitude Score",
        "DSA Score",
        "Overall Score",
        "Recommendation"
    ]

    if not all(
        field in report
        for field in required_fields
    ):
        return None

    try:

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=17,
            leading=22,
            spaceAfter=10
        )

        cell_style = ParagraphStyle(
            "CellText",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            wordWrap="CJK"
        )

        heading_style = styles["Heading2"]

        content = []

        # --------------------------------------------------
        # SAFE TEXT FORMATTER
        # --------------------------------------------------

        def safe_text(value):

            if value is None:
                return "Not available"

            value = str(value).strip()

            if not value:
                return "Not available"

            return escape(value).replace("\n", "<br/>")

        # --------------------------------------------------
        # SCORE FORMATTER
        # --------------------------------------------------

        def format_score(score):

            if score is None:
                return "Pending"

            validated = validate_score(score)

            if validated is None:
                return "Invalid"

            return f"{validated:.2f}%"

        # --------------------------------------------------
        # REPORT TITLE
        # --------------------------------------------------

        content.append(
            Paragraph(
                "HireSense AI - Candidate Assessment Report",
                title_style
            )
        )

        content.append(Spacer(1, 20))

        # --------------------------------------------------
        # CANDIDATE INFORMATION
        # --------------------------------------------------

        content.append(
            Paragraph(
                "Candidate Information",
                heading_style
            )
        )

        candidate_data = [
            [
                Paragraph("<b>Candidate ID</b>", cell_style),
                Paragraph(
                    safe_text(report["Candidate ID"]),
                    cell_style
                )
            ],
            [
                Paragraph("<b>Name</b>", cell_style),
                Paragraph(
                    safe_text(report["Candidate Name"]),
                    cell_style
                )
            ],
            [
                Paragraph("<b>Email</b>", cell_style),
                Paragraph(
                    safe_text(report["Email"]),
                    cell_style
                )
            ],
            [
                Paragraph("<b>Position</b>", cell_style),
                Paragraph(
                    safe_text(report["Position"]),
                    cell_style
                )
            ],
            [
                Paragraph("<b>Experience</b>", cell_style),
                Paragraph(
                    safe_text(report["Experience"]),
                    cell_style
                )
            ]
        ]

        candidate_table = Table(
            candidate_data,
            colWidths=[140, 340],
            repeatRows=0
        )

        candidate_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.lightgrey
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    8
                )
            ])
        )

        content.append(candidate_table)
        content.append(Spacer(1, 25))

        # --------------------------------------------------
        # ASSESSMENT PERFORMANCE
        # --------------------------------------------------

        content.append(
            Paragraph(
                "Assessment Performance",
                heading_style
            )
        )

        performance_data = [
            ["Assessment", "Score"],
            [
                "Aptitude",
                format_score(report["Aptitude Score"])
            ],
            [
                "DSA",
                format_score(report["DSA Score"])
            ],
            [
                "Overall",
                format_score(report["Overall Score"])
            ]
        ]

        performance_table = Table(
            performance_data,
            colWidths=[240, 240]
        )

        performance_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.darkblue
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    8
                )
            ])
        )

        content.append(performance_table)
        content.append(Spacer(1, 25))

        # --------------------------------------------------
        # RECOMMENDATION
        # --------------------------------------------------

        content.append(
            Paragraph(
                "Recruitment Recommendation",
                heading_style
            )
        )

        content.append(
            Paragraph(
                safe_text(report["Recommendation"]),
                styles["Normal"]
            )
        )

        content.append(Spacer(1, 30))

        content.append(
            Paragraph(
                "Generated by HireSense AI",
                styles["Italic"]
            )
        )

        document.build(content)

        buffer.seek(0)

        return buffer.getvalue()

    except Exception:

        return None


# --------------------------------------------------
# SEND ASSESSMENT RESULT EMAIL
# --------------------------------------------------

def send_assessment_result_email(report):

    if not isinstance(report, dict):
        return False, "Invalid candidate report."

    required_fields = [
        "Candidate ID",
        "Candidate Name",
        "Email",
        "Position",
        "Aptitude Score",
        "DSA Score",
        "Overall Score",
        "Recommendation"
    ]

    if not all(
        field in report
        for field in required_fields
    ):
        return False, "Candidate report is incomplete."

    # Both assessments must be completed.
    if (
        report["Aptitude Score"] is None
        or report["DSA Score"] is None
    ):
        return False, "Both assessments are not completed yet."

    # Validate email address.
    email = str(report["Email"]).strip()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        return False, "Invalid candidate email address."

    # Validate scores.
    if (
        validate_score(report["Aptitude Score"]) is None
        or validate_score(report["DSA Score"]) is None
        or validate_score(report["Overall Score"]) is None
    ):
        return False, "Invalid assessment scores."

    try:

        return send_result_email(report)

    except Exception:

        return False, "Unable to send assessment result email."
