
import re
import pandas as pd

from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

EMAIL_LOG_FILE = DATA_DIR / "final_selection_email_log.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024

EMAIL_COLUMNS = [
    "Candidate ID",
    "Email",
    "Decision",
    "Sent At"
]

VALID_DECISIONS = [
    "Select",
    "Hold",
    "Reject"
]


# --------------------------------------------------
# EMPTY EMAIL HISTORY
# --------------------------------------------------

def empty_email_history():

    return pd.DataFrame(
        columns=EMAIL_COLUMNS
    )


# --------------------------------------------------
# VALIDATE FILE PATH
# --------------------------------------------------

def get_safe_email_path():

    try:

        DATA_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = EMAIL_LOG_FILE.resolve()

        if not file_path.is_relative_to(DATA_DIR):
            return None

        return file_path

    except (OSError, ValueError):

        return None


# --------------------------------------------------
# VALIDATE EMAIL ADDRESS
# --------------------------------------------------

def validate_email(email):

    if email is None:
        return False

    email = str(email).strip()

    if len(email) > 254:
        return False

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?)+$"
    )

    return bool(re.fullmatch(pattern, email))


# --------------------------------------------------
# GET EMAIL HISTORY
# --------------------------------------------------

def get_email_history():

    file_path = get_safe_email_path()

    if file_path is None:
        return empty_email_history()

    try:

        if not file_path.exists():
            return empty_email_history()

        if not file_path.is_file():
            return empty_email_history()

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return empty_email_history()

        history = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        if not all(
            column in history.columns
            for column in EMAIL_COLUMNS
        ):
            return empty_email_history()

        history = history[EMAIL_COLUMNS].copy()

        # Clean text fields.

        for column in EMAIL_COLUMNS:

            history[column] = (
                history[column]
                .fillna("")
                .astype(str)
                .str.strip()
            )

        # Remove invalid candidate IDs.

        history = history[
            history["Candidate ID"].ne("")
            & history["Candidate ID"].str.len().le(100)
        ]

        # Validate email addresses.

        history = history[
            history["Email"].apply(validate_email)
        ]

        # Validate decisions.

        history = history[
            history["Decision"].isin(
                VALID_DECISIONS
            )
        ]

        # Validate timestamps.

        history["_Sort Date"] = pd.to_datetime(
            history["Sent At"],
            errors="coerce",
            format="mixed"
        )

        history = history[
            history["_Sort Date"].notna()
        ]

        if history.empty:
            return empty_email_history()

        # Remove duplicate email records.

        history = history.drop_duplicates(
            subset=[
                "Candidate ID",
                "Email",
                "Decision",
                "Sent At"
            ],
            keep="last"
        )

        # Newest records first.

        history = history.sort_values(
            by="_Sort Date",
            ascending=False
        )

        history = history.drop(
            columns=["_Sort Date"]
        )

        return history.reset_index(drop=True)

    except (
        OSError,
        ValueError,
        TypeError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError
    ):

        return empty_email_history()


# --------------------------------------------------
# GET EMAIL HISTORY SUMMARY
# --------------------------------------------------

def get_email_history_summary():

    history = get_email_history()

    if history.empty:

        return {
            "Total Emails": 0,
            "Selected": 0,
            "On Hold": 0,
            "Rejected": 0
        }

    return {
        "Total Emails": int(len(history)),

        "Selected": int(
            history["Decision"].eq("Select").sum()
        ),

        "On Hold": int(
            history["Decision"].eq("Hold").sum()
        ),

        "Rejected": int(
            history["Decision"].eq("Reject").sum()
        )
    }
