
import pandas as pd

from modules.final_selection import (
    generate_final_selection_report
)


# --------------------------------------------------
# GENERATE HIRING ANALYTICS
# --------------------------------------------------

def generate_hiring_analytics():

    report = generate_final_selection_report()

    if report.empty:
        return {}

    total_candidates = len(report)

    selected = int(
        (report["Final Decision"] == "Select").sum()
    )

    rejected = int(
        (report["Final Decision"] == "Reject").sum()
    )

    on_hold = int(
        (report["Final Decision"] == "Hold").sum()
    )

    pending = int(
        (report["Final Decision"] == "Pending").sum()
    )

    selection_rate = round(
        (selected / total_candidates) * 100,
        2
    ) if total_candidates else 0

    rejection_rate = round(
        (rejected / total_candidates) * 100,
        2
    ) if total_candidates else 0

    # Average scores

    score_columns = [
        "Aptitude Score",
        "DSA Score",
        "Interview Score",
        "Final Score"
    ]

    average_scores = {}

    for column in score_columns:

        average_scores[column] = round(
            pd.to_numeric(
                report[column],
                errors="coerce"
            ).mean(),
            2
        ) if column in report.columns else 0

    # Position-wise candidate count

    position_analysis = (
        report.groupby("Position")
        .size()
        .reset_index(name="Candidate Count")
    )

    # Decision-wise candidate count

    decision_analysis = (
        report["Final Decision"]
        .value_counts()
        .reset_index()
    )

    decision_analysis.columns = [
        "Decision",
        "Candidate Count"
    ]

    # Position-wise selection analysis

    position_selection = pd.crosstab(
        report["Position"],
        report["Final Decision"]
    ).reset_index()

    return {
        "Total Candidates": total_candidates,
        "Selected": selected,
        "Rejected": rejected,
        "On Hold": on_hold,
        "Pending": pending,
        "Selection Rate": selection_rate,
        "Rejection Rate": rejection_rate,
        "Average Scores": average_scores,
        "Position Analysis": position_analysis,
        "Decision Analysis": decision_analysis,
        "Position Selection": position_selection
    }


# --------------------------------------------------
# GET HIRING ANALYTICS SUMMARY
# --------------------------------------------------

def get_hiring_analytics_summary():

    analytics = generate_hiring_analytics()

    if not analytics:
        return {}

    return {
        "Total Candidates": analytics["Total Candidates"],
        "Selected": analytics["Selected"],
        "Rejected": analytics["Rejected"],
        "On Hold": analytics["On Hold"],
        "Pending": analytics["Pending"],
        "Selection Rate": analytics["Selection Rate"],
        "Rejection Rate": analytics["Rejection Rate"]
    }
