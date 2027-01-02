
import pandas as pd

from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

CANDIDATES_FILE = DATA_DIR / "candidates.csv"
ASSESSMENT_FILE = DATA_DIR / "assessment_results.csv"
FEEDBACK_FILE = DATA_DIR / "interview_feedback.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024

APPROVED_STATUSES = {
    "approved",
    "shortlisted"
}

VALID_INTERVIEW_RECOMMENDATIONS = {
    "select",
    "reject",
    "hold"
}


# --------------------------------------------------
# EMPTY DATAFRAME HELPERS
# --------------------------------------------------

def empty_assessment_scores():

    return pd.DataFrame(
        columns=[
            "Candidate ID",
            "Aptitude Score",
            "DSA Score"
        ]
    )


def empty_interview_scores():

    return pd.DataFrame(
        columns=[
            "Candidate ID",
            "Interview Score",
            "Interview Recommendation"
        ]
    )


def empty_final_report():

    return pd.DataFrame(
        columns=[
            "Candidate ID",
            "Name",
            "Position",
            "Aptitude Score",
            "DSA Score",
            "Interview Score",
            "Final Score",
            "Interview Recommendation",
            "Final Decision"
        ]
    )


# --------------------------------------------------
# SAFE CSV READER
# --------------------------------------------------

def load_csv(file_path):

    try:

        file_path = Path(file_path).resolve(strict=True)

        if not file_path.is_relative_to(DATA_DIR):
            return pd.DataFrame()

        if not file_path.is_file():
            return pd.DataFrame()

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return pd.DataFrame()

        return pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8"
        )

    except (
        OSError,
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
        TypeError
    ):

        return pd.DataFrame()


# --------------------------------------------------
# VALIDATE SCORE
# --------------------------------------------------

def validate_score(value, maximum=100):

    try:

        score = float(value)

        if not 0 <= score <= maximum:
            return None

        return score

    except (ValueError, TypeError):

        return None


# --------------------------------------------------
# GET LATEST ASSESSMENT SCORES
# --------------------------------------------------

def get_assessment_scores():

    assessments = load_csv(ASSESSMENT_FILE)

    if assessments.empty:
        return empty_assessment_scores()

    required_columns = [
        "Candidate ID",
        "Assessment",
        "Score (%)"
    ]

    if not all(
        column in assessments.columns
        for column in required_columns
    ):

        return empty_assessment_scores()

    assessments = assessments.copy()

    assessments["Candidate ID"] = (
        assessments["Candidate ID"]
        .astype(str)
        .str.strip()
    )

    assessments["Assessment"] = (
        assessments["Assessment"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    assessments["Assessment"] = assessments[
        "Assessment"
    ].map({
        "aptitude": "Aptitude",
        "dsa": "DSA"
    })

    assessments = assessments.dropna(
        subset=["Assessment"]
    )

    assessments["Score (%)"] = pd.to_numeric(
        assessments["Score (%)"],
        errors="coerce"
    )

    assessments = assessments[
        assessments["Score (%)"].between(0, 100)
    ].copy()

    assessments = assessments[
        assessments["Candidate ID"] != ""
    ].copy()

    if assessments.empty:
        return empty_assessment_scores()

    # --------------------------------------------------
    # SORT BY DATE
    # --------------------------------------------------

    if "Date" in assessments.columns:

        assessments["Parsed Date"] = pd.to_datetime(
            assessments["Date"],
            errors="coerce",
            utc=True
        )

        assessments = assessments.sort_values(
            by=["Parsed Date"],
            ascending=True,
            na_position="first",
            kind="stable"
        )

    # --------------------------------------------------
    # KEEP LATEST RESULT
    # --------------------------------------------------

    assessments = assessments.drop_duplicates(
        subset=[
            "Candidate ID",
            "Assessment"
        ],
        keep="last"
    )

    # --------------------------------------------------
    # PIVOT SCORES
    # --------------------------------------------------

    scores = assessments.pivot(
        index="Candidate ID",
        columns="Assessment",
        values="Score (%)"
    ).reset_index()

    scores.columns.name = None

    scores = scores.rename(
        columns={
            "Aptitude": "Aptitude Score",
            "DSA": "DSA Score"
        }
    )

    for column in [
        "Aptitude Score",
        "DSA Score"
    ]:

        if column not in scores.columns:
            scores[column] = None

    return scores[
        [
            "Candidate ID",
            "Aptitude Score",
            "DSA Score"
        ]
    ]


# --------------------------------------------------
# GET LATEST INTERVIEW SCORES
# --------------------------------------------------

def get_interview_scores():

    feedback = load_csv(FEEDBACK_FILE)

    if feedback.empty:
        return empty_interview_scores()

    required_columns = [
        "Candidate ID",
        "Overall Score",
        "Recommendation"
    ]

    if not all(
        column in feedback.columns
        for column in required_columns
    ):

        return empty_interview_scores()

    feedback = feedback.copy()

    feedback["Candidate ID"] = (
        feedback["Candidate ID"]
        .astype(str)
        .str.strip()
    )

    feedback["Overall Score"] = pd.to_numeric(
        feedback["Overall Score"],
        errors="coerce"
    )

    feedback = feedback[
        feedback["Candidate ID"] != ""
    ].copy()

    feedback = feedback[
        feedback["Overall Score"].between(0, 10)
    ].copy()

    if feedback.empty:
        return empty_interview_scores()

    # --------------------------------------------------
    # NORMALIZE RECOMMENDATIONS
    # --------------------------------------------------

    feedback["Recommendation"] = (
        feedback["Recommendation"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    # --------------------------------------------------
    # SELECT LATEST FEEDBACK
    # --------------------------------------------------

    if "Submitted At" in feedback.columns:

        feedback["Parsed Date"] = pd.to_datetime(
            feedback["Submitted At"],
            errors="coerce",
            utc=True
        )

        feedback = feedback.sort_values(
            by=["Parsed Date"],
            ascending=True,
            na_position="first",
            kind="stable"
        )

    feedback = feedback.drop_duplicates(
        subset=["Candidate ID"],
        keep="last"
    )

    # --------------------------------------------------
    # CONVERT SCORE TO PERCENTAGE
    # --------------------------------------------------

    feedback = feedback[
        [
            "Candidate ID",
            "Overall Score",
            "Recommendation"
        ]
    ].copy()

    feedback = feedback.rename(
        columns={
            "Overall Score": "Interview Score",
            "Recommendation": "Interview Recommendation"
        }
    )

    feedback["Interview Score"] = (
        feedback["Interview Score"] * 10
    ).round(2)

    return feedback.reset_index(drop=True)


# --------------------------------------------------
# DETERMINE FINAL DECISION
# --------------------------------------------------

def determine_selection(row):

    shortlist_status = str(
        row.get("Shortlist Status", "")
    ).strip().casefold()

    # Candidate must be approved or shortlisted.
    if shortlist_status not in APPROVED_STATUSES:
        return "Not Eligible"

    required_scores = [
        "Aptitude Score",
        "DSA Score",
        "Interview Score"
    ]

    # All three scores are mandatory.
    if any(
        pd.isna(row.get(column))
        for column in required_scores
    ):
        return "Pending"

    recommendation = str(
        row.get("Interview Recommendation", "")
    ).strip().casefold()

    # Interviewer's explicit decision.
    if recommendation == "reject":
        return "Reject"

    if recommendation == "hold":
        return "Hold"

    final_score = row["Final Score"]

    if final_score >= 75:
        return "Select"

    elif final_score >= 50:
        return "Hold"

    return "Reject"


# --------------------------------------------------
# GENERATE FINAL SELECTION REPORT
# --------------------------------------------------

def generate_final_selection_report():

    # --------------------------------------------------
    # LOAD CANDIDATES
    # --------------------------------------------------

    candidates = load_csv(CANDIDATES_FILE)

    if candidates.empty:
        return empty_final_report()

    required_columns = [
        "Candidate ID",
        "Name",
        "Position",
        "Shortlist Status"
    ]

    if not all(
        column in candidates.columns
        for column in required_columns
    ):

        return empty_final_report()

    candidates = candidates.copy()

    for column in required_columns:

        candidates[column] = (
            candidates[column]
            .astype(str)
            .str.strip()
        )

    candidates = candidates[
        candidates["Candidate ID"] != ""
    ].copy()

    # Prevent duplicate candidate records.
    candidates = candidates.drop_duplicates(
        subset=["Candidate ID"],
        keep="first"
    )

    if candidates.empty:
        return empty_final_report()

    # --------------------------------------------------
    # LOAD SCORES
    # --------------------------------------------------

    assessment_scores = get_assessment_scores()

    interview_scores = get_interview_scores()

    # --------------------------------------------------
    # MERGE ASSESSMENT RESULTS
    # --------------------------------------------------

    candidates = candidates.merge(
        assessment_scores,
        on="Candidate ID",
        how="left",
        validate="one_to_one"
    )

    # --------------------------------------------------
    # MERGE INTERVIEW RESULTS
    # --------------------------------------------------

    candidates = candidates.merge(
        interview_scores,
        on="Candidate ID",
        how="left",
        validate="one_to_one"
    )

    # --------------------------------------------------
    # VALIDATE SCORE COLUMNS
    # --------------------------------------------------

    score_columns = [
        "Aptitude Score",
        "DSA Score",
        "Interview Score"
    ]

    for column in score_columns:

        if column not in candidates.columns:
            candidates[column] = float("nan")

        candidates[column] = pd.to_numeric(
            candidates[column],
            errors="coerce"
        )

        candidates.loc[
            ~candidates[column].between(0, 100),
            column
        ] = float("nan")

    # --------------------------------------------------
    # CALCULATE FINAL SCORE
    # --------------------------------------------------

    candidates["Final Score"] = (
        candidates["Aptitude Score"] * 0.25
        + candidates["DSA Score"] * 0.25
        + candidates["Interview Score"] * 0.50
    ).round(2)

    # --------------------------------------------------
    # NORMALIZE INTERVIEW RECOMMENDATION
    # --------------------------------------------------

    candidates["Interview Recommendation"] = (
        candidates["Interview Recommendation"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.title()
    )

    # --------------------------------------------------
    # DETERMINE FINAL DECISION
    # --------------------------------------------------

    candidates["Final Decision"] = candidates.apply(
        determine_selection,
        axis=1
    )

    # --------------------------------------------------
    # SORT FINAL REPORT
    # --------------------------------------------------

    candidates["_Sort Score"] = (
        candidates["Final Score"]
        .fillna(-1)
    )

    candidates = candidates.sort_values(
        by=[
            "_Sort Score",
            "Candidate ID"
        ],
        ascending=[
            False,
            True
        ],
        kind="stable"
    )

    candidates = candidates.drop(
        columns=["_Sort Score"]
    )

    # --------------------------------------------------
    # RETURN FINAL REPORT
    # --------------------------------------------------

    report_columns = [
        "Candidate ID",
        "Name",
        "Position",
        "Aptitude Score",
        "DSA Score",
        "Interview Score",
        "Final Score",
        "Interview Recommendation",
        "Final Decision"
    ]

    return candidates[
        report_columns
    ].reset_index(drop=True)


# --------------------------------------------------
# GET FINAL SELECTION SUMMARY
# --------------------------------------------------

def get_final_selection_summary():

    report = generate_final_selection_report()

    if report.empty:

        return {
            "Total Candidates": 0,
            "Selected": 0,
            "On Hold": 0,
            "Rejected": 0,
            "Pending": 0
        }

    decisions = report["Final Decision"]

    return {
        "Total Candidates": len(report),

        "Selected": int(
            (decisions == "Select").sum()
        ),

        "On Hold": int(
            (decisions == "Hold").sum()
        ),

        "Rejected": int(
            (decisions == "Reject").sum()
        ),

        "Pending": int(
            (decisions == "Pending").sum()
        )
    }
