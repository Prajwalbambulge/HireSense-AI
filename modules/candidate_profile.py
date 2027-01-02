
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
# SAFE CSV READER
# --------------------------------------------------

def safe_read_csv(file_path, required_columns):

    try:

        file_path = Path(file_path).resolve()

        # Ensure file is inside the data directory.
        if not file_path.is_relative_to(DATA_DIR):

            return None

        if not file_path.exists():
            return None

        if not file_path.is_file():
            return None

        # Reject unexpectedly large CSV files.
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
# VALIDATE CANDIDATE ID
# --------------------------------------------------

def validate_candidate_id(candidate_id):

    if candidate_id is None:
        return False

    candidate_id = str(candidate_id).strip()

    if not candidate_id:
        return False

    if len(candidate_id) > 100:
        return False

    # Permit common ID characters only.
    return bool(
        re.fullmatch(
            r"[A-Za-z0-9_-]+",
            candidate_id
        )
    )


# --------------------------------------------------
# GET CANDIDATE PROFILE
# --------------------------------------------------

def get_candidate_profile(candidate_id):

    # --------------------------------------------------
    # VALIDATE INPUT
    # --------------------------------------------------

    if not validate_candidate_id(candidate_id):

        return None

    candidate_id = str(candidate_id).strip()

    # --------------------------------------------------
    # LOAD CANDIDATE DATABASE
    # --------------------------------------------------

    candidates = safe_read_csv(
        CANDIDATES_FILE,
        ["Candidate ID"]
    )

    if candidates is None or candidates.empty:

        return None

    # --------------------------------------------------
    # FIND CANDIDATE
    # --------------------------------------------------

    matching_candidates = candidates[
        candidates["Candidate ID"].astype(str).str.strip()
        == candidate_id
    ]

    if matching_candidates.empty:

        return None

    # Use the first matching record.
    candidate = matching_candidates.iloc[0].to_dict()

    # --------------------------------------------------
    # DEFAULT ASSESSMENT SCORES
    # --------------------------------------------------

    candidate["Aptitude Score"] = None

    candidate["DSA Score"] = None

    # --------------------------------------------------
    # LOAD ASSESSMENT RESULTS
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

        # Filter only the requested candidate.
        candidate_results = results[
            results["Candidate ID"].astype(str).str.strip()
            == candidate_id
        ].copy()

        # --------------------------------------------------
        # PROCESS RESULT DATES
        # --------------------------------------------------

        candidate_results["Parsed Date"] = pd.to_datetime(
            candidate_results["Date"],
            errors="coerce"
        )

        candidate_results = candidate_results.dropna(
            subset=["Parsed Date"]
        )

        candidate_results = candidate_results.sort_values(
            "Parsed Date"
        )

        # --------------------------------------------------
        # KEEP LATEST RESULT FOR EACH ASSESSMENT
        # --------------------------------------------------

        latest_results = candidate_results.drop_duplicates(
            subset=["Assessment"],
            keep="last"
        )

        # --------------------------------------------------
        # EXTRACT SCORES
        # --------------------------------------------------

        for _, result in latest_results.iterrows():

            assessment = str(
                result["Assessment"]
            ).strip()

            try:

                score = float(result["Score (%)"])

            except (ValueError, TypeError):

                continue

            # Accept only valid percentage scores.
            if not 0 <= score <= 100:

                continue

            if assessment == "Aptitude":

                candidate["Aptitude Score"] = round(
                    score,
                    2
                )

            elif assessment == "DSA":

                candidate["DSA Score"] = round(
                    score,
                    2
                )

    # --------------------------------------------------
    # CALCULATE OVERALL SCORE
    # --------------------------------------------------

    scores = [
        candidate["Aptitude Score"],
        candidate["DSA Score"]
    ]

    valid_scores = [
        score
        for score in scores
        if score is not None
    ]

    if valid_scores:

        candidate["Overall Score"] = round(
            sum(valid_scores) / len(valid_scores),
            2
        )

    else:

        candidate["Overall Score"] = None

    return candidate
