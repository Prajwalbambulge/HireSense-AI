
import pandas as pd
from pathlib import Path


def generate_candidate_rankings():

    candidates_path = Path("data/candidates.csv")
    results_path = Path("data/assessment_results.csv")

    if not candidates_path.exists():
        return pd.DataFrame()

    if not results_path.exists():
        return pd.DataFrame()

    candidates = pd.read_csv(candidates_path)
    results = pd.read_csv(results_path)

    if candidates.empty or results.empty:
        return pd.DataFrame()

    # Keep only the latest result for each assessment
    results["Date"] = pd.to_datetime(
        results["Date"],
        errors="coerce"
    )

    results = results.sort_values("Date")

    latest_results = results.drop_duplicates(
        subset=["Candidate ID", "Assessment"],
        keep="last"
    )

    # Separate Aptitude and DSA scores
    aptitude = latest_results[
        latest_results["Assessment"] == "Aptitude"
    ][["Candidate ID", "Score (%)"]].rename(
        columns={"Score (%)": "Aptitude Score"}
    )

    dsa = latest_results[
        latest_results["Assessment"] == "DSA"
    ][["Candidate ID", "Score (%)"]].rename(
        columns={"Score (%)": "DSA Score"}
    )

    # Merge assessment scores
    rankings = candidates.merge(
        aptitude,
        on="Candidate ID",
        how="left"
    )

    rankings = rankings.merge(
        dsa,
        on="Candidate ID",
        how="left"
    )

    # Only rank candidates who completed both assessments
    rankings = rankings.dropna(
        subset=["Aptitude Score", "DSA Score"]
    ).copy()

    if rankings.empty:
        return pd.DataFrame()

    # Calculate overall score
    rankings["Overall Score"] = (
        rankings["Aptitude Score"] +
        rankings["DSA Score"]
    ) / 2

    rankings["Overall Score"] = rankings[
        "Overall Score"
    ].round(2)

    # Performance category
    def get_performance(score):

        if score >= 75:
            return "Strong Performer"

        elif score >= 50:
            return "Moderate Performer"

        else:
            return "Needs Improvement"

    rankings["Performance"] = rankings[
        "Overall Score"
    ].apply(get_performance)

    # Rank candidates
    rankings["Rank"] = rankings[
        "Overall Score"
    ].rank(
        ascending=False,
        method="min"
    ).astype(int)

    rankings = rankings.sort_values(
        by=["Overall Score", "Candidate ID"],
        ascending=[False, True]
    )

    return rankings[
        [
            "Rank",
            "Candidate ID",
            "Name",
            "Email",
            "Position",
            "Aptitude Score",
            "DSA Score",
            "Overall Score",
            "Performance"
        ]
    ]
