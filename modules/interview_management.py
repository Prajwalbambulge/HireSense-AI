
import pandas as pd

from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
import uuid
import os


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()

INTERVIEW_FILE = DATA_DIR / "interviews.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_TEXT_LENGTH = 500

ALLOWED_STATUSES = [
    "Scheduled",
    "Completed",
    "Cancelled",
    "Rescheduled",
    "No Show"
]

INTERVIEW_COLUMNS = [
    "Interview ID",
    "Candidate ID",
    "Candidate Name",
    "Position",
    "Interview Date",
    "Interview Time",
    "Interviewer",
    "Interview Type",
    "Meeting Link",
    "Status",
    "Notes",
    "Created At"
]


# --------------------------------------------------
# EMPTY DATAFRAME
# --------------------------------------------------

def empty_interviews():

    return pd.DataFrame(
        columns=INTERVIEW_COLUMNS
    )


# --------------------------------------------------
# INPUT VALIDATION
# --------------------------------------------------

def validate_text(value, max_length=MAX_TEXT_LENGTH):

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    if len(value) > max_length:
        return None

    return value


# --------------------------------------------------
# VALIDATE INTERVIEW ID
# --------------------------------------------------

def validate_interview_id(interview_id):

    if interview_id is None:
        return False

    interview_id = str(interview_id).strip()

    return bool(
        interview_id
        and len(interview_id) == 12
        and all(
            character in "0123456789ABCDEF"
            for character in interview_id.upper()
        )
    )


# --------------------------------------------------
# SAFE FILE PATH
# --------------------------------------------------

def validate_file_path():

    try:

        resolved_path = INTERVIEW_FILE.resolve()

        return resolved_path.is_relative_to(DATA_DIR)

    except (OSError, ValueError, TypeError):

        return False


# --------------------------------------------------
# VALIDATE MEETING LINK
# --------------------------------------------------

def validate_meeting_link(meeting_link):

    meeting_link = str(
        meeting_link or ""
    ).strip()

    if not meeting_link:
        return True

    if len(meeting_link) > 2048:
        return False

    try:

        parsed_url = urlparse(meeting_link)

        return (
            parsed_url.scheme in ["https", "http"]
            and bool(parsed_url.netloc)
            and not any(
                character.isspace()
                for character in meeting_link
            )
        )

    except (ValueError, TypeError):

        return False


# --------------------------------------------------
# SAFE CSV WRITE
# --------------------------------------------------

def save_interviews(interviews):

    if not validate_file_path():
        return False

    if not isinstance(interviews, pd.DataFrame):
        return False

    if not all(
        column in interviews.columns
        for column in INTERVIEW_COLUMNS
    ):
        return False

    temp_file = None

    try:

        INTERVIEW_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_file = INTERVIEW_FILE.with_name(
            INTERVIEW_FILE.stem
            + "."
            + uuid.uuid4().hex
            + ".tmp"
        )

        output = interviews[
            INTERVIEW_COLUMNS
        ].copy()

        output.to_csv(
            temp_file,
            index=False,
            encoding="utf-8"
        )

        if temp_file.stat().st_size > MAX_FILE_SIZE:
            return False

        os.replace(
            temp_file,
            INTERVIEW_FILE
        )

        return True

    except (
        OSError,
        ValueError,
        TypeError,
        pd.errors.ParserError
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
# CREATE INTERVIEW FILE
# --------------------------------------------------

def create_interview_file():

    try:

        if not validate_file_path():
            return False

        INTERVIEW_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        if not INTERVIEW_FILE.exists():

            return save_interviews(
                empty_interviews()
            )

        return True

    except OSError:

        return False


# --------------------------------------------------
# GET ALL INTERVIEWS
# --------------------------------------------------

def get_all_interviews():

    if not create_interview_file():
        return empty_interviews()

    try:

        if not INTERVIEW_FILE.is_file():
            return empty_interviews()

        if INTERVIEW_FILE.stat().st_size > MAX_FILE_SIZE:
            return empty_interviews()

        interviews = pd.read_csv(
            INTERVIEW_FILE,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8"
        )

        if not all(
            column in interviews.columns
            for column in INTERVIEW_COLUMNS
        ):
            return empty_interviews()

        interviews = interviews[
            INTERVIEW_COLUMNS
        ].copy()

        # Remove records without interview IDs.
        interviews["Interview ID"] = (
            interviews["Interview ID"]
            .astype(str)
            .str.strip()
        )

        interviews = interviews[
            interviews["Interview ID"] != ""
        ].copy()

        # Keep the first occurrence of each interview ID.
        interviews = interviews.drop_duplicates(
            subset=["Interview ID"],
            keep="first"
        )

        return interviews.reset_index(drop=True)

    except (
        OSError,
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError
    ):

        return empty_interviews()


# --------------------------------------------------
# SCHEDULE INTERVIEW
# --------------------------------------------------

def schedule_interview(
    candidate_id,
    candidate_name,
    position,
    interview_date,
    interview_time,
    interviewer,
    interview_type,
    meeting_link="",
    notes=""
):

    if not create_interview_file():
        return None

    # --------------------------------------------------
    # VALIDATE TEXT FIELDS
    # --------------------------------------------------

    candidate_id = validate_text(
        candidate_id,
        100
    )

    candidate_name = validate_text(
        candidate_name
    )

    position = validate_text(
        position
    )

    interviewer = validate_text(
        interviewer
    )

    interview_type = validate_text(
        interview_type,
        100
    )

    if not all([
        candidate_id,
        candidate_name,
        position,
        interviewer,
        interview_type
    ]):
        return None

    # --------------------------------------------------
    # VALIDATE DATE
    # --------------------------------------------------

    try:

        if isinstance(interview_date, (datetime,)):
            parsed_date = interview_date
        else:
            parsed_date = datetime.strptime(
                str(interview_date),
                "%Y-%m-%d"
            )

        formatted_date = parsed_date.strftime(
            "%Y-%m-%d"
        )

    except (ValueError, TypeError):

        return None

    # --------------------------------------------------
    # VALIDATE TIME
    # --------------------------------------------------

    try:

        if isinstance(interview_time, datetime):
            parsed_time = interview_time
        else:
            parsed_time = datetime.strptime(
                str(interview_time),
                "%H:%M"
            )

        formatted_time = parsed_time.strftime(
            "%H:%M"
        )

    except (ValueError, TypeError):

        return None

    # --------------------------------------------------
    # VALIDATE MEETING LINK
    # --------------------------------------------------

    meeting_link = str(
        meeting_link or ""
    ).strip()

    if not validate_meeting_link(meeting_link):
        return None

    # --------------------------------------------------
    # VALIDATE NOTES
    # --------------------------------------------------

    notes = str(
        notes or ""
    ).strip()

    if len(notes) > 2000:
        return None

    # --------------------------------------------------
    # LOAD EXISTING INTERVIEWS
    # --------------------------------------------------

    interviews = get_all_interviews()

    # --------------------------------------------------
    # PREVENT DUPLICATE ACTIVE SCHEDULES
    # --------------------------------------------------

    if not interviews.empty:

        duplicate = interviews[
            (
                interviews["Candidate ID"].str.strip()
                == candidate_id
            )
            &
            (
                interviews["Interview Date"].str.strip()
                == formatted_date
            )
            &
            (
                interviews["Interview Time"].str.strip()
                == formatted_time
            )
            &
            (
                interviews["Status"].isin([
                    "Scheduled",
                    "Rescheduled"
                ])
            )
        ]

        if not duplicate.empty:
            return None

    # --------------------------------------------------
    # GENERATE INTERVIEW ID
    # --------------------------------------------------

    interview_id = uuid.uuid4().hex[:12].upper()

    # --------------------------------------------------
    # CREATE INTERVIEW RECORD
    # --------------------------------------------------

    new_interview = {
        "Interview ID": interview_id,
        "Candidate ID": candidate_id,
        "Candidate Name": candidate_name,
        "Position": position,
        "Interview Date": formatted_date,
        "Interview Time": formatted_time,
        "Interviewer": interviewer,
        "Interview Type": interview_type,
        "Meeting Link": meeting_link,
        "Status": "Scheduled",
        "Notes": notes,
        "Created At": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    updated_interviews = pd.concat(
        [
            interviews,
            pd.DataFrame([new_interview])
        ],
        ignore_index=True
    )

    if save_interviews(updated_interviews):
        return interview_id

    return None


# --------------------------------------------------
# UPDATE INTERVIEW STATUS
# --------------------------------------------------

def update_interview_status(
    interview_id,
    new_status
):

    if not validate_interview_id(interview_id):
        return False

    interview_id = str(interview_id).strip().upper()

    new_status = validate_text(
        new_status,
        50
    )

    if new_status not in ALLOWED_STATUSES:
        return False

    interviews = get_all_interviews()

    if interviews.empty:
        return False

    matching_interview = (
        interviews["Interview ID"]
        .astype(str)
        .str.strip()
        .str.upper()
        == interview_id
    )

    if not matching_interview.any():
        return False

    interviews.loc[
        matching_interview,
        "Status"
    ] = new_status

    return save_interviews(interviews)


# --------------------------------------------------
# DELETE INTERVIEW
# --------------------------------------------------

def delete_interview(interview_id):

    if not validate_interview_id(interview_id):
        return False

    interview_id = str(interview_id).strip().upper()

    interviews = get_all_interviews()

    if interviews.empty:
        return False

    updated_interviews = interviews[
        interviews["Interview ID"]
        .astype(str)
        .str.strip()
        .str.upper()
        != interview_id
    ].copy()

    if len(updated_interviews) == len(interviews):
        return False

    return save_interviews(
        updated_interviews.reset_index(drop=True)
    )
