
import pandas as pd
from pathlib import Path
import re


# --------------------------------------------------
# FILE CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

CANDIDATES_FILE = DATA_DIR / "candidates.csv"

RESULTS_FILE = DATA_DIR / "assessment_results.csv"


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
# SAFE CSV READER
# --------------------------------------------------

def safe_read_csv(file_path, required_columns):

    try:

        file_path = Path(file_path).resolve()

        if not file_path.is_relative_to(DATA_DIR):
            return None

        if not file_path.is_file():
            return None

        if file_path.stat().st_size > 20 * 1024 * 1024:
            return None

        data = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        if not all(
            column in data.columns
            for column in required_columns
        ):
            return None

        return data

    except Exception:

        return None


# --------------------------------------------------
# FORMAT DATE
# --------------------------------------------------

def format_date(date_value):

    if date_value is None:
        return "Date unavailable"

    parsed_date = pd.to_datetime(
        date_value,
        errors="coerce"
    )

    if pd.isna(parsed_date):
        return "Date unavailable"

    return parsed_date.strftime(
        "%Y-%m-%d %H:%M:%S"
    )


# --------------------------------------------------
# GET CANDIDATE TIMELINE
# --------------------------------------------------

def get_candidate_timeline(candidate_id):

    timeline = []

    # --------------------------------------------------
    # VALIDATE INPUT
    # --------------------------------------------------

    if not validate_candidate_id(candidate_id):

        return pd.DataFrame(
            columns=["Date", "Activity", "Details"]
        )

    candidate_id = str(candidate_id).strip()

    # --------------------------------------------------
    # APPLICATION ACTIVITY
    # --------------------------------------------------

    candidates = safe_read_csv(
        CANDIDATES_FILE,
        ["Candidate ID", "Application Date"]
    )

    if candidates is not None and not candidates.empty:

        candidate_records = candidates[
            candidates["Candidate ID"].str.strip()
            == candidate_id
        ]

        if not candidate_records.empty:

            candidate = candidate_records.iloc[0]

            application_date = candidate.get(
                "Application Date",
                ""
            )

            shortlist_status = candidate.get(
                "Shortlist Status",
                "Pending"
            )

            final_status = candidate.get(
                "Final Status",
                "Under Review"
            )

            # Application submitted.
            if application_date:

                timeline.append({

                    "Date": application_date,

                    "Activity": "Application Submitted",

                    "Details": (
                        "Candidate submitted an application."
                    )

                })

            # Shortlisting activity.
            if str(shortlist_status).strip().lower() in [
                "shortlisted",
                "approved",
                "rejected"
            ]:

                timeline.append({

                    "Date": application_date,

                    "Activity": "Shortlisting Updated",

                    "Details": (
                        f"Status: {shortlist_status}"
                    )

                })

            # Final selection activity.
            if str(final_status).strip().lower() not in [
                "",
                "under review",
                "pending",
                "none",
                "nan"
            ]:

                timeline.append({

                    "Date": application_date,

                    "Activity": "Final Status Updated",

                    "Details": (
                        f"Status: {final_status}"
                    )

                })

    # --------------------------------------------------
    # ASSESSMENT ACTIVITIES
    # --------------------------------------------------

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

        candidate_results = results[
            results["Candidate ID"].str.strip()
            == candidate_id
        ]

        for _, result in candidate_results.iterrows():

            assessment = str(
                result["Assessment"]
            ).strip()

            if assessment not in [
                "Aptitude",
                "DSA"
            ]:

                continue

            try:

                score = float(
                    result["Score (%)"]
                )

            except (ValueError, TypeError):

                continue

            if not 0 <= score <= 100:
                continue

            assessment_date = result["Date"]

            timeline.append({

                "Date": assessment_date,

                "Activity": (
                    f"{assessment} Assessment Completed"
                ),

                "Details": (
                    f"Score: {score:g}%"
                )

            })

    # --------------------------------------------------
    # RETURN EMPTY TIMELINE IF NO ACTIVITIES
    # --------------------------------------------------

    if not timeline:

        return pd.DataFrame(
            columns=[
                "Date",
                "Activity",
                "Details"
            ]
        )

    # --------------------------------------------------
    # SORT ACTIVITIES BY DATE
    # --------------------------------------------------

    timeline_df = pd.DataFrame(timeline)

    timeline_df["Parsed Date"] = pd.to_datetime(
        timeline_df["Date"],
        errors="coerce"
    )

    timeline_df = timeline_df.sort_values(
        by="Parsed Date",
        ascending=False,
        na_position="last"
    )

    # --------------------------------------------------
    # FORMAT DISPLAY DATES
    # --------------------------------------------------

    timeline_df["Date"] = timeline_df[
        "Parsed Date"
    ].apply(
        lambda value: (
            value.strftime("%Y-%m-%d %H:%M:%S")
            if pd.notna(value)
            else "Date unavailable"
        )
    )

    timeline_df = timeline_df[
        ["Date", "Activity", "Details"]
    ]

    return timeline_df.reset_index(
        drop=True
    )
