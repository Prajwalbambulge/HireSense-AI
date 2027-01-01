
import pandas as pd
from pathlib import Path


def get_candidate_timeline(candidate_id):

    candidates_path = Path("data/candidates.csv")
    results_path = Path("data/assessment_results.csv")

    timeline = []

    # --------------------------------------------------
    # APPLICATION ACTIVITY
    # --------------------------------------------------

    if candidates_path.exists():

        candidates = pd.read_csv(candidates_path)

        if not candidates.empty:

            candidate = candidates[
                candidates["Candidate ID"].astype(str)
                == str(candidate_id)
            ]

            if not candidate.empty:

                candidate = candidate.iloc[0]

                application_date = candidate.get(
                    "Application Date",
                    None
                )

                if pd.notna(application_date):

                    timeline.append({
                        "Date": application_date,
                        "Activity": "Application Submitted",
                        "Details": "Candidate submitted an application."
                    })

                shortlist_status = candidate.get(
                    "Shortlist Status",
                    "Pending"
                )

                if pd.notna(shortlist_status):

                    if str(shortlist_status).lower() in [
                        "shortlisted",
                        "rejected"
                    ]:

                        timeline.append({
                            "Date": application_date,
                            "Activity": "Shortlisting Updated",
                            "Details": f"Status: {shortlist_status}"
                        })

                final_status = candidate.get(
                    "Final Status",
                    "Under Review"
                )

                if pd.notna(final_status):

                    if str(final_status).lower() not in [
                        "under review",
                        "pending",
                        ""
                    ]:

                        timeline.append({
                            "Date": application_date,
                            "Activity": "Final Status Updated",
                            "Details": f"Status: {final_status}"
                        })

    # --------------------------------------------------
    # ASSESSMENT ACTIVITIES
    # --------------------------------------------------

    if results_path.exists():

        results = pd.read_csv(results_path)

        if not results.empty:

            candidate_results = results[
                results["Candidate ID"].astype(str)
                == str(candidate_id)
            ]

            for _, result in candidate_results.iterrows():

                assessment = result.get(
                    "Assessment",
                    "Assessment"
                )

                score = result.get(
                    "Score (%)",
                    "N/A"
                )

                assessment_date = result.get(
                    "Date",
                    None
                )

                timeline.append({
                    "Date": assessment_date,
                    "Activity": f"{assessment} Assessment Completed",
                    "Details": f"Score: {score}%"
                })

    # --------------------------------------------------
    # SORT ACTIVITIES BY DATE
    # --------------------------------------------------

    if not timeline:

        return pd.DataFrame(
            columns=["Date", "Activity", "Details"]
        )

    timeline_df = pd.DataFrame(timeline)

    timeline_df["Date"] = pd.to_datetime(
        timeline_df["Date"],
        errors="coerce"
    )

    timeline_df = timeline_df.sort_values(
        by="Date",
        ascending=False,
        na_position="last"
    )

    timeline_df["Date"] = timeline_df["Date"].apply(
        lambda x: x.strftime("%Y-%m-%d %H:%M:%S")
        if pd.notna(x)
        else "Date unavailable"
    )

    return timeline_df.reset_index(drop=True)
