
import pandas as pd
from pathlib import Path


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

CANDIDATES_FILE = Path("data/candidates.csv")
ASSESSMENT_FILE = Path("data/assessment_results.csv")
FEEDBACK_FILE = Path("data/interview_feedback.csv")


# --------------------------------------------------
# LOAD CSV SAFELY
# --------------------------------------------------

def load_csv(file_path):

    if not file_path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(file_path)

    except Exception:
        return pd.DataFrame()


# --------------------------------------------------
# GET LATEST ASSESSMENT SCORES
# --------------------------------------------------

def get_assessment_scores():

    assessments = load_csv(ASSESSMENT_FILE)

    if assessments.empty:
        return pd.DataFrame(
            columns=[
                "Candidate ID",
                "Aptitude Score",
                "DSA Score"
            ]
        )

    required_columns = [
        "Candidate ID",
        "Assessment",
        "Score (%)"
    ]

    if not all(
        column in assessments.columns
        for column in required_columns
    ):
        return pd.DataFrame(
            columns=[
                "Candidate ID",
                "Aptitude Score",
                "DSA Score"
            ]
        )

    assessments["Candidate ID"] = (
        assessments["Candidate ID"].astype(str)
    )

    assessments["Score (%)"] = pd.to_numeric(
        assessments["Score (%)"],
        errors="coerce"
    )

    if "Date" in assessments.columns:

        assessments["Date"] = pd.to_datetime(
            assessments["Date"],
            errors="coerce"
        )

        assessments = assessments.sort_values("Date")

    assessments = assessments.drop_duplicates(
        subset=["Candidate ID", "Assessment"],
        keep="last"
    )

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

    # Create missing score columns automatically

    for column in [
        "Aptitude Score",
        "DSA Score"
    ]:

        if column not in scores.columns:
            scores[column] = None

    return scores


# --------------------------------------------------
# GET INTERVIEW SCORES
# --------------------------------------------------

def get_interview_scores():

    feedback = load_csv(FEEDBACK_FILE)

    if feedback.empty:
        return pd.DataFrame(
            columns=[
                "Candidate ID",
                "Interview Score",
                "Interview Recommendation"
            ]
        )

    required_columns = [
        "Candidate ID",
        "Overall Score",
        "Recommendation"
    ]

    if not all(
        column in feedback.columns
        for column in required_columns
    ):
        return pd.DataFrame(
            columns=[
                "Candidate ID",
                "Interview Score",
                "Interview Recommendation"
            ]
        )

    feedback["Candidate ID"] = (
        feedback["Candidate ID"].astype(str)
    )

    feedback["Overall Score"] = pd.to_numeric(
        feedback["Overall Score"],
        errors="coerce"
    )

    if "Submitted At" in feedback.columns:

        feedback["Submitted At"] = pd.to_datetime(
            feedback["Submitted At"],
            errors="coerce"
        )

        feedback = feedback.sort_values(
            "Submitted At"
        )

    feedback = feedback.drop_duplicates(
        subset=["Candidate ID"],
        keep="last"
    )

    feedback = feedback[
        [
            "Candidate ID",
            "Overall Score",
            "Recommendation"
        ]
    ]

    feedback = feedback.rename(
        columns={
            "Overall Score": "Interview Score",
            "Recommendation": "Interview Recommendation"
        }
    )

    feedback["Interview Score"] = (
        feedback["Interview Score"] * 10
    )

    return feedback


# --------------------------------------------------
# GENERATE FINAL SELECTION REPORT
# --------------------------------------------------

def generate_final_selection_report():

    candidates = load_csv(CANDIDATES_FILE)

    if candidates.empty:
        return pd.DataFrame()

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
        return pd.DataFrame()

    candidates["Candidate ID"] = (
        candidates["Candidate ID"].astype(str)
    )

    assessment_scores = get_assessment_scores()

    interview_scores = get_interview_scores()

    # Merge assessment results

    candidates = candidates.merge(
        assessment_scores,
        on="Candidate ID",
        how="left"
    )

    # Merge interview results

    candidates = candidates.merge(
        interview_scores,
        on="Candidate ID",
        how="left"
    )

    # Ensure all score columns exist

    score_columns = [
        "Aptitude Score",
        "DSA Score",
        "Interview Score"
    ]

    for column in score_columns:

        if column not in candidates.columns:
            candidates[column] = None

        candidates[column] = pd.to_numeric(
            candidates[column],
            errors="coerce"
        )

    # Calculate final score

    candidates["Final Score"] = (
        candidates["Aptitude Score"] * 0.25
        + candidates["DSA Score"] * 0.25
        + candidates["Interview Score"] * 0.50
    ).round(2)

    # Determine final decision

    def determine_selection(row):

        if str(
            row["Shortlist Status"]
        ).strip().lower() not in [
            "approved",
            "shortlisted"
        ]:

            return "Not Eligible"

        if pd.isna(row["Aptitude Score"]):
            return "Pending"

        if pd.isna(row["DSA Score"]):
            return "Pending"

        if pd.isna(row["Interview Score"]):
            return "Pending"

        recommendation = str(
            row["Interview Recommendation"]
        ).strip().lower()

        if recommendation == "reject":
            return "Reject"

        if recommendation == "hold":
            return "Hold"

        if row["Final Score"] >= 75:
            return "Select"

        elif row["Final Score"] >= 50:
            return "Hold"

        else:
            return "Reject"

    candidates["Final Decision"] = candidates.apply(
        determine_selection,
        axis=1
    )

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

    return candidates[report_columns]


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

    return {
        "Total Candidates": len(report),

        "Selected": int(
            (report["Final Decision"] == "Select").sum()
        ),

        "On Hold": int(
            (report["Final Decision"] == "Hold").sum()
        ),

        "Rejected": int(
            (report["Final Decision"] == "Reject").sum()
        ),

        "Pending": int(
            (report["Final Decision"] == "Pending").sum()
        )
    }
