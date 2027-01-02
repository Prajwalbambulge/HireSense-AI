
import pandas as pd
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

CANDIDATES_FILE = DATA_DIR / "candidates.csv"
RESULTS_FILE = DATA_DIR / "assessment_results.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024

EMPTY_COLUMNS = [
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


# --------------------------------------------------
# SAFE CSV READER
# --------------------------------------------------

def safe_read_csv(file_path, required_columns):

    try:

        file_path = Path(file_path).resolve(strict=True)

        if not file_path.is_relative_to(DATA_DIR):
            return None

        if not file_path.is_file():
            return None

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return None

        data = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8"
        )

        if not all(
            column in data.columns
            for column in required_columns
        ):
            return None

        return data

    except (
        OSError,
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
        TypeError
    ):
        return None


# --------------------------------------------------
# CLEAN TEXT
# --------------------------------------------------

def clean_text(value):

    if not isinstance(value, str):
        return ""

    return value.strip()


# --------------------------------------------------
# PERFORMANCE CATEGORY
# --------------------------------------------------

def get_performance(score):

    try:
        score = float(score)
    except (ValueError, TypeError):
        return "Invalid Score"

    if not 0 <= score <= 100:
        return "Invalid Score"

    if score >= 85:
        return "Excellent Performer"

    elif score >= 75:
        return "Strong Performer"

    elif score >= 60:
        return "Good Performer"

    elif score >= 50:
        return "Moderate Performer"

    return "Needs Improvement"


# --------------------------------------------------
# GENERATE CANDIDATE RANKINGS
# --------------------------------------------------

def generate_candidate_rankings():

    # --------------------------------------------------
    # LOAD CANDIDATE DATA
    # --------------------------------------------------

    candidates = safe_read_csv(
        CANDIDATES_FILE,
        [
            "Candidate ID",
            "Name",
            "Email",
            "Position"
        ]
    )

    if candidates is None or candidates.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    candidates = candidates.copy()

    for column in [
        "Candidate ID",
        "Name",
        "Email",
        "Position"
    ]:

        candidates[column] = (
            candidates[column]
            .apply(clean_text)
        )

    candidates = candidates[
        candidates["Candidate ID"] != ""
    ].copy()

    # Keep one record per candidate.
    candidates = candidates.drop_duplicates(
        subset=["Candidate ID"],
        keep="last"
    )

    if candidates.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    # --------------------------------------------------
    # LOAD ASSESSMENT DATA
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

    if results is None or results.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    results = results.copy()

    results["Candidate ID"] = (
        results["Candidate ID"]
        .apply(clean_text)
    )

    results["Assessment"] = (
        results["Assessment"]
        .apply(clean_text)
        .str.casefold()
    )

    # Keep only recognized assessment types.
    results["Assessment"] = results["Assessment"].map({
        "aptitude": "Aptitude",
        "dsa": "DSA"
    })

    results = results.dropna(
        subset=["Assessment"]
    )

    # --------------------------------------------------
    # VALIDATE SCORES
    # --------------------------------------------------

    results["Score (%)"] = pd.to_numeric(
        results["Score (%)"],
        errors="coerce"
    )

    results = results[
        results["Score (%)"].between(0, 100)
    ].copy()

    # --------------------------------------------------
    # VALIDATE DATES
    # --------------------------------------------------

    results["Parsed Date"] = pd.to_datetime(
        results["Date"],
        errors="coerce",
        utc=True
    )

    results = results.dropna(
        subset=["Parsed Date"]
    )

    results = results[
        results["Candidate ID"] != ""
    ]

    if results.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    # --------------------------------------------------
    # KEEP LATEST ASSESSMENT RESULT
    # --------------------------------------------------

    results = results.sort_values(
        by=["Parsed Date"],
        ascending=True,
        kind="stable"
    )

    latest_results = results.drop_duplicates(
        subset=[
            "Candidate ID",
            "Assessment"
        ],
        keep="last"
    )

    # --------------------------------------------------
    # SEPARATE APTITUDE SCORES
    # --------------------------------------------------

    aptitude = latest_results[
        latest_results["Assessment"] == "Aptitude"
    ][
        ["Candidate ID", "Score (%)"]
    ].rename(
        columns={
            "Score (%)": "Aptitude Score"
        }
    )

    # --------------------------------------------------
    # SEPARATE DSA SCORES
    # --------------------------------------------------

    dsa = latest_results[
        latest_results["Assessment"] == "DSA"
    ][
        ["Candidate ID", "Score (%)"]
    ].rename(
        columns={
            "Score (%)": "DSA Score"
        }
    )

    # --------------------------------------------------
    # MERGE ASSESSMENT SCORES
    # --------------------------------------------------

    rankings = candidates.merge(
        aptitude,
        on="Candidate ID",
        how="inner",
        validate="one_to_one"
    )

    rankings = rankings.merge(
        dsa,
        on="Candidate ID",
        how="inner",
        validate="one_to_one"
    )

    if rankings.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    # --------------------------------------------------
    # CALCULATE OVERALL SCORE
    # --------------------------------------------------

    rankings["Aptitude Score"] = pd.to_numeric(
        rankings["Aptitude Score"],
        errors="coerce"
    )

    rankings["DSA Score"] = pd.to_numeric(
        rankings["DSA Score"],
        errors="coerce"
    )

    rankings = rankings.dropna(
        subset=[
            "Aptitude Score",
            "DSA Score"
        ]
    )

    if rankings.empty:
        return pd.DataFrame(columns=EMPTY_COLUMNS)

    rankings["Overall Score"] = (
        rankings["Aptitude Score"]
        + rankings["DSA Score"]
    ) / 2

    rankings["Overall Score"] = (
        rankings["Overall Score"].round(2)
    )

    # --------------------------------------------------
    # PERFORMANCE CATEGORY
    # --------------------------------------------------

    rankings["Performance"] = (
        rankings["Overall Score"]
        .apply(get_performance)
    )

    # --------------------------------------------------
    # SORT CANDIDATES
    # --------------------------------------------------

    rankings = rankings.sort_values(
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

    # Competition ranking: 1, 2, 2, 4.
    rankings["Rank"] = (
        rankings["Overall Score"]
        .rank(
            ascending=False,
            method="min"
        )
        .astype(int)
    )

    # --------------------------------------------------
    # CLEAN DISPLAY FIELDS
    # --------------------------------------------------

    for column in [
        "Name",
        "Email",
        "Position"
    ]:

        rankings[column] = (
            rankings[column]
            .replace("", "Not available")
            .fillna("Not available")
        )

    # --------------------------------------------------
    # RETURN FINAL RANKINGS
    # --------------------------------------------------

    return rankings[
        EMPTY_COLUMNS
    ].reset_index(drop=True)
