
import pandas as pd


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

REQUIRED_COLUMNS = [
    "Candidate ID",
    "Name",
    "Aptitude Score",
    "DSA Score",
    "Overall Score"
]

SCORE_COLUMNS = [
    "Aptitude Score",
    "DSA Score",
    "Overall Score"
]


# --------------------------------------------------
# EMPTY RESULT
# --------------------------------------------------

def empty_recommendations():

    return pd.DataFrame()


# --------------------------------------------------
# VALIDATE INPUT
# --------------------------------------------------

def validate_rankings(rankings):

    if not isinstance(rankings, pd.DataFrame):
        return False

    if rankings.empty:
        return False

    if not all(
        column in rankings.columns
        for column in REQUIRED_COLUMNS
    ):
        return False

    return True


# --------------------------------------------------
# EVALUATE CANDIDATE
# --------------------------------------------------

def evaluate_candidate(row):

    aptitude = row["Aptitude Score"]
    dsa = row["DSA Score"]
    overall = row["Overall Score"]

    # Excellent performance in both assessments.
    if (
        overall >= 75
        and aptitude >= 60
        and dsa >= 60
    ):

        return (
            "Highly Recommended",
            "Strong performance in both assessments."
        )

    # Good overall performance.
    elif overall >= 60:

        if aptitude >= 75 and dsa < 50:

            reason = (
                "Strong aptitude but needs DSA improvement."
            )

        elif dsa >= 75 and aptitude < 50:

            reason = (
                "Strong DSA skills but needs aptitude improvement."
            )

        elif aptitude >= 60 and dsa >= 60:

            reason = (
                "Consistent performance across both assessments."
            )

        else:

            reason = (
                "Good overall performance with scope for improvement."
            )

        return (
            "Recommended",
            reason
        )

    # Moderate performance.
    elif overall >= 50:

        if aptitude < 40:

            reason = (
                "Aptitude performance needs significant improvement."
            )

        elif dsa < 40:

            reason = (
                "DSA performance needs significant improvement."
            )

        else:

            reason = (
                "Moderate performance. Further evaluation recommended."
            )

        return (
            "Consider",
            reason
        )

    # Below expected threshold.
    return (
        "Not Recommended",
        "Assessment performance is below the expected threshold."
    )


# --------------------------------------------------
# RECOMMEND CANDIDATES
# --------------------------------------------------

def recommend_candidates(rankings):

    # --------------------------------------------------
    # CHECK INPUT
    # --------------------------------------------------

    if not validate_rankings(rankings):
        return empty_recommendations()

    recommendations = rankings.copy()

    # --------------------------------------------------
    # CLEAN CANDIDATE IDENTIFIERS
    # --------------------------------------------------

    recommendations["Candidate ID"] = (
        recommendations["Candidate ID"]
        .astype(str)
        .str.strip()
    )

    recommendations = recommendations[
        recommendations["Candidate ID"] != ""
    ].copy()

    if recommendations.empty:
        return empty_recommendations()

    # Avoid duplicate candidate recommendations.
    recommendations = recommendations.drop_duplicates(
        subset=["Candidate ID"],
        keep="first"
    )

    # --------------------------------------------------
    # CLEAN CANDIDATE NAMES
    # --------------------------------------------------

    recommendations["Name"] = (
        recommendations["Name"]
        .fillna("")
        .astype(str)
        .str.strip()
        .replace("", "Not available")
    )

    # --------------------------------------------------
    # VALIDATE SCORES
    # --------------------------------------------------

    for column in SCORE_COLUMNS:

        recommendations[column] = pd.to_numeric(
            recommendations[column],
            errors="coerce"
        )

    recommendations = recommendations.dropna(
        subset=[
            "Aptitude Score",
            "DSA Score"
        ]
    ).copy()

    if recommendations.empty:
        return empty_recommendations()

    # Assessment scores must be between 0 and 100.
    valid_scores = (
        recommendations["Aptitude Score"].between(0, 100)
        & recommendations["DSA Score"].between(0, 100)
    )

    recommendations = recommendations[
        valid_scores
    ].copy()

    if recommendations.empty:
        return empty_recommendations()

    # --------------------------------------------------
    # RECALCULATE OVERALL SCORE
    # --------------------------------------------------

    recommendations["Overall Score"] = (
        recommendations["Aptitude Score"]
        + recommendations["DSA Score"]
    ) / 2

    recommendations["Overall Score"] = (
        recommendations["Overall Score"].round(2)
    )

    # --------------------------------------------------
    # GENERATE RECOMMENDATIONS
    # --------------------------------------------------

    evaluation_results = recommendations.apply(
        evaluate_candidate,
        axis=1
    )

    recommendations[
        "Hiring Recommendation"
    ] = evaluation_results.apply(
        lambda result: result[0]
    )

    recommendations[
        "Recommendation Reason"
    ] = evaluation_results.apply(
        lambda result: result[1]
    )

    # --------------------------------------------------
    # SORT RESULTS
    # --------------------------------------------------

    recommendations = recommendations.sort_values(
        by=[
            "Overall Score",
            "Aptitude Score",
            "DSA Score",
            "Candidate ID"
        ],
        ascending=[
            False,
            False,
            False,
            True
        ],
        kind="stable"
    ).reset_index(drop=True)

    # --------------------------------------------------
    # RETURN RESULTS
    # --------------------------------------------------

    return recommendations
