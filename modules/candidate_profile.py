
import pandas as pd
from pathlib import Path


def get_candidate_profile(candidate_id):

    candidates_path = Path("data/candidates.csv")
    results_path = Path("data/assessment_results.csv")

    # Check candidate file
    if not candidates_path.exists():
        return None

    candidates = pd.read_csv(candidates_path)

    if candidates.empty:
        return None

    # Find candidate
    candidate = candidates[
        candidates["Candidate ID"].astype(str)
        == str(candidate_id)
    ]

    if candidate.empty:
        return None

    candidate = candidate.iloc[0].to_dict()

    # Default assessment scores
    candidate["Aptitude Score"] = None
    candidate["DSA Score"] = None

    # Read assessment results
    if results_path.exists():

        results = pd.read_csv(results_path)

        if not results.empty:

            results["Date"] = pd.to_datetime(
                results["Date"],
                errors="coerce"
            )

            results = results.sort_values("Date")

            latest_results = results.drop_duplicates(
                subset=["Candidate ID", "Assessment"],
                keep="last"
            )

            candidate_results = latest_results[
                latest_results["Candidate ID"].astype(str)
                == str(candidate_id)
            ]

            for _, result in candidate_results.iterrows():

                if result["Assessment"] == "Aptitude":

                    candidate["Aptitude Score"] = result["Score (%)"]

                elif result["Assessment"] == "DSA":

                    candidate["DSA Score"] = result["Score (%)"]

    # Calculate overall score
    scores = [
        candidate["Aptitude Score"],
        candidate["DSA Score"]
    ]

    valid_scores = [
        score for score in scores
        if pd.notna(score)
    ]

    if valid_scores:

        candidate["Overall Score"] = round(
            sum(valid_scores) / len(valid_scores),
            2
        )

    else:

        candidate["Overall Score"] = None

    return candidate
