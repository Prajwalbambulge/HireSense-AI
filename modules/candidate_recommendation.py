
import pandas as pd


def recommend_candidates(rankings):

    if rankings is None or rankings.empty:
        return pd.DataFrame()

    recommendations = rankings.copy()

    def evaluate_candidate(row):

        aptitude = row["Aptitude Score"]
        dsa = row["DSA Score"]
        overall = row["Overall Score"]

        if overall >= 75 and aptitude >= 60 and dsa >= 60:

            return pd.Series([
                "Highly Recommended",
                "Strong performance in both assessments."
            ])

        elif overall >= 60:

            if aptitude >= 75 and dsa < 50:
                reason = "Strong aptitude but needs DSA improvement."

            elif dsa >= 75 and aptitude < 50:
                reason = "Strong DSA skills but needs aptitude improvement."

            else:
                reason = "Good overall assessment performance."

            return pd.Series([
                "Recommended",
                reason
            ])

        elif overall >= 50:

            return pd.Series([
                "Consider",
                "Moderate performance. Further evaluation recommended."
            ])

        else:

            return pd.Series([
                "Not Recommended",
                "Assessment performance is below the expected threshold."
            ])

    recommendations[
        ["Hiring Recommendation", "Recommendation Reason"]
    ] = recommendations.apply(
        evaluate_candidate,
        axis=1
    )

    return recommendations.sort_values(
        by="Overall Score",
        ascending=False
    ).reset_index(drop=True)
