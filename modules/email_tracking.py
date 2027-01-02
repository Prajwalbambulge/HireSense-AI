
import os
import re
import uuid
import math
import pandas as pd

from pathlib import Path
from datetime import datetime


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
# EMPTY EMAIL LOG
# --------------------------------------------------

def empty_email_log():

    return pd.DataFrame(
        columns=EMAIL_COLUMNS
    )


# --------------------------------------------------
# SAFE FILE PATH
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
# VALIDATE EMAIL
# --------------------------------------------------

def validate_email(email):

    if email is None:
        return False

    email = str(email).strip()

    if not email or len(email) > 254:
        return False

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
        r"[A-Za-z0-9])?)+$"
    )

    return bool(
        re.fullmatch(pattern, email)
    )


# --------------------------------------------------
# VALIDATE DECISION
# --------------------------------------------------

def validate_decision(decision):

    if not isinstance(decision, str):
        return False

    return decision.strip() in VALID_DECISIONS


# --------------------------------------------------
# SAFE EMAIL LOG READER
# --------------------------------------------------

def load_email_log():

    file_path = get_safe_email_path()

    if file_path is None:
        return empty_email_log()

    try:

        if not file_path.exists():
            return empty_email_log()

        if not file_path.is_file():
            return empty_email_log()

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return empty_email_log()

        history = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        if not all(
            column in history.columns
            for column in EMAIL_COLUMNS
        ):
            return empty_email_log()

        history = history[EMAIL_COLUMNS].copy()

        # Clean fields.

        for column in EMAIL_COLUMNS:

            history[column] = (
                history[column]
                .fillna("")
                .astype(str)
                .str.strip()
            )

        # Validate records.

        history = history[
            history["Candidate ID"].apply(
                validate_candidate_id
            )
        ]

        history = history[
            history["Email"].apply(
                validate_email
            )
        ]

        history = history[
            history["Decision"].apply(
                validate_decision
            )
        ]

        # Remove invalid timestamps.

        history["_Sort Date"] = pd.to_datetime(
            history["Sent At"],
            errors="coerce"
        )

        history = history[
            history["_Sort Date"].notna()
        ]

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

        return empty_email_log()


# --------------------------------------------------
# SAFE EMAIL LOG WRITER
# --------------------------------------------------

def save_email_log(history):

    file_path = get_safe_email_path()

    if file_path is None:
        return False

    temp_file = None

    try:

        if not isinstance(history, pd.DataFrame):
            return False

        if not all(
            column in history.columns
            for column in EMAIL_COLUMNS
        ):
            return False

        history = history[EMAIL_COLUMNS].copy()

        # Validate complete records before saving.

        for column in EMAIL_COLUMNS:

            history[column] = (
                history[column]
                .fillna("")
                .astype(str)
                .str.strip()
            )

        if not history["Candidate ID"].apply(
            validate_candidate_id
        ).all():
            return False

        if not history["Email"].apply(
            validate_email
        ).all():
            return False

        if not history["Decision"].apply(
            validate_decision
        ).all():
            return False

        timestamps = pd.to_datetime(
            history["Sent At"],
            errors="coerce"
        )

        if timestamps.isna().any():
            return False

        temp_file = file_path.with_name(
            f".{file_path.stem}_{uuid.uuid4().hex}.tmp"
        )

        history.to_csv(
            temp_file,
            index=False,
            encoding="utf-8"
        )

        if temp_file.stat().st_size > MAX_FILE_SIZE:
            return False

        os.replace(
            temp_file,
            file_path
        )

        return True

    except (
        OSError,
        ValueError,
        TypeError
    ):

        return False

    finally:

        if temp_file is not None:

            try:
                if temp_file.exists():
                    temp_file.unlink()
            except OSError:
                pass


# --------------------------------------------------
# CHECK WHETHER FINAL EMAIL WAS SENT
# --------------------------------------------------

def was_final_email_sent(candidate_id, decision):

    if not validate_candidate_id(candidate_id):
        return False

    if not validate_decision(decision):
        return False

    email_log = load_email_log()

    if email_log.empty:
        return False

    candidate_records = email_log[
        email_log["Candidate ID"].astype(str).str.strip()
        == str(candidate_id).strip()
    ].copy()

    if candidate_records.empty:
        return False

    candidate_records["_Sort Date"] = pd.to_datetime(
        candidate_records["Sent At"],
        errors="coerce"
    )

    candidate_records = candidate_records.sort_values(
        by="_Sort Date",
        ascending=True
    )

    latest_record = candidate_records.iloc[-1]

    return (
        str(latest_record["Decision"]).strip()
        == decision.strip()
    )


# --------------------------------------------------
# RECORD FINAL EMAIL
# --------------------------------------------------

def record_final_email(
    candidate_id,
    candidate_email,
    decision
):

    if not validate_candidate_id(candidate_id):
        return False

    if not validate_email(candidate_email):
        return False

    if not validate_decision(decision):
        return False

    candidate_id = str(candidate_id).strip()
    candidate_email = str(candidate_email).strip()
    decision = decision.strip()

    email_log = load_email_log()

    # Prevent duplicate recording of the same
    # candidate, email address and decision.

    if not email_log.empty:

        duplicate = email_log[
            (
                email_log["Candidate ID"] == candidate_id
            )
            & (
                email_log["Email"].str.lower()
                == candidate_email.lower()
            )
            & (
                email_log["Decision"] == decision
            )
        ]

        if not duplicate.empty:
            return False

    new_record = pd.DataFrame([{
        "Candidate ID": candidate_id,
        "Email": candidate_email,
        "Decision": decision,
        "Sent At": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }])

    updated_records = pd.concat(
        [
            email_log,
            new_record
        ],
        ignore_index=True
    )

    return save_email_log(updated_records)
