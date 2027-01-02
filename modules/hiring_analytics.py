
import pandas as pd

from modules.final_selection import (
    generate_final_selection_report
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

REQUIRED_COLUMNS = [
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

VALID_DECISIONS = [
    "Select",
    "Reject",
    "Hold",
    "Pending",
    "Not Eligible"
]

SCORE_COLUMNS = [
    "Aptitude Score",
    "DSA Score",
    "Interview Score",
    "Final Score"
]


# --------------------------------------------------
# EMPTY ANALYTICS
# --------------------------------------------------

def empty_hiring_analytics():

    return {
        "Total Candidates": 0,
        "Selected": 0,
        "Rejected": 0,
        "On Hold": 0,
        "Pending": 0,
        "Selection Rate": 0,
        "Rejection Rate": 0,
        "Average Scores": {
            column: 0
            for column in SCORE_COLUMNS
        },
        "Position Analysis": pd.DataFrame(
            columns=[
                "Position",
                "Candidate Count"
            ]
        ),
        "Decision Analysis": pd.DataFrame(
            columns=[
                "Decision",
                "Candidate Count"
            ]
        ),
        "Position Selection": pd.DataFrame(
            columns=[
                "Position",
                "Select",
                "Reject",
                "Hold",
                "Pending",
                "Not Eligible"
            ]
        )
    }


# --------------------------------------------------
# VALIDATE FINAL SELECTION REPORT
# --------------------------------------------------

def validate_report(report):

    if not isinstance(report, pd.DataFrame):
        return None

    if report.empty:
        return None

    if not all(
        column in report.columns
        for column in REQUIRED_COLUMNS
    ):
        return None

    report = report[REQUIRED_COLUMNS].copy()

    # --------------------------------------------------
    # VALIDATE CANDIDATE ID
    # --------------------------------------------------

    report["Candidate ID"] = (
        report["Candidate ID"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    report = report[
        report["Candidate ID"] != ""
    ]

    if report.empty:
        return None

    # --------------------------------------------------
    # REMOVE DUPLICATE CANDIDATES
    # --------------------------------------------------

    report = report.drop_duplicates(
        subset=["Candidate ID"],
        keep="first"
    )

    # --------------------------------------------------
    # CLEAN CANDIDATE NAMES
    # --------------------------------------------------

    report["Name"] = (
        report["Name"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

    report.loc[
        report["Name"] == "",
        "Name"
    ] = "Unknown"

    # --------------------------------------------------
    # CLEAN POSITION NAMES
    # --------------------------------------------------

    report["Position"] = (
        report["Position"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    report.loc[
        report["Position"] == "",
        "Position"
    ] = "Not Specified"

    # --------------------------------------------------
    # VALIDATE FINAL DECISIONS
    # --------------------------------------------------

    report["Final Decision"] = (
        report["Final Decision"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.title()
    )

    report = report[
        report["Final Decision"].isin(
            VALID_DECISIONS
        )
    ]

    if report.empty:
        return None

    # --------------------------------------------------
    # CLEAN INTERVIEW RECOMMENDATIONS
    # --------------------------------------------------

    report["Interview Recommendation"] = (
        report["Interview Recommendation"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.title()
    )

    # --------------------------------------------------
    # VALIDATE SCORES
    # --------------------------------------------------

    for column in SCORE_COLUMNS:

        report[column] = pd.to_numeric(
            report[column],
            errors="coerce"
        )

        report.loc[
            ~report[column].between(0, 100),
            column
        ] = float("nan")

    return report.reset_index(drop=True)


# --------------------------------------------------
# SAFE AVERAGE CALCULATION
# --------------------------------------------------

def calculate_average(series):

    values = pd.to_numeric(
        series,
        errors="coerce"
    )

    values = values[
        values.between(0, 100)
    ]

    if values.empty:
        return 0

    return round(float(values.mean()), 2)


# --------------------------------------------------
# GENERATE HIRING ANALYTICS
# --------------------------------------------------

def generate_hiring_analytics():

    try:

        # Generate final selection report.

        report = generate_final_selection_report()

        report = validate_report(report)

        if report is None:
            return empty_hiring_analytics()

        # --------------------------------------------------
        # BASIC COUNTS
        # --------------------------------------------------

        total_candidates = len(report)

        decision_counts = (
            report["Final Decision"]
            .value_counts()
        )

        selected = int(
            decision_counts.get("Select", 0)
        )

        rejected = int(
            decision_counts.get("Reject", 0)
        )

        on_hold = int(
            decision_counts.get("Hold", 0)
        )

        pending = int(
            decision_counts.get("Pending", 0)
        )

        # --------------------------------------------------
        # SELECTION AND REJECTION RATES
        # --------------------------------------------------

        selection_rate = round(
            selected / total_candidates * 100,
            2
        ) if total_candidates else 0

        rejection_rate = round(
            rejected / total_candidates * 100,
            2
        ) if total_candidates else 0

        # --------------------------------------------------
        # AVERAGE SCORES
        # --------------------------------------------------

        average_scores = {}

        for column in SCORE_COLUMNS:

            average_scores[column] = calculate_average(
                report[column]
            )

        # --------------------------------------------------
        # POSITION-WISE CANDIDATE COUNT
        # --------------------------------------------------

        position_analysis = (
            report.groupby(
                "Position",
                dropna=False
            )
            .size()
            .reset_index(name="Candidate Count")
            .sort_values(
                by="Candidate Count",
                ascending=False
            )
            .reset_index(drop=True)
        )

        # --------------------------------------------------
        # DECISION-WISE CANDIDATE COUNT
        # --------------------------------------------------

        decision_order = [
            "Select",
            "Reject",
            "Hold",
            "Pending",
            "Not Eligible"
        ]

        decision_analysis = pd.DataFrame({
            "Decision": decision_order,
            "Candidate Count": [
                int(decision_counts.get(decision, 0))
                for decision in decision_order
            ]
        })

        # --------------------------------------------------
        # POSITION-WISE SELECTION ANALYSIS
        # --------------------------------------------------

        position_selection = pd.crosstab(
            report["Position"],
            report["Final Decision"]
        )

        position_selection = (
            position_selection
            .reindex(
                columns=decision_order,
                fill_value=0
            )
            .reset_index()
        )

        # --------------------------------------------------
        # RETURN ANALYTICS
        # --------------------------------------------------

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

    except Exception:

        return empty_hiring_analytics()


# --------------------------------------------------
# GET HIRING ANALYTICS SUMMARY
# --------------------------------------------------

def get_hiring_analytics_summary():

    analytics = generate_hiring_analytics()

    return {
        "Total Candidates": analytics["Total Candidates"],
        "Selected": analytics["Selected"],
        "Rejected": analytics["Rejected"],
        "On Hold": analytics["On Hold"],
        "Pending": analytics["Pending"],
        "Selection Rate": analytics["Selection Rate"],
        "Rejection Rate": analytics["Rejection Rate"]
    }
