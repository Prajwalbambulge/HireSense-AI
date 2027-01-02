
import os
import uuid
import math
import pandas as pd

from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data").resolve()
FEEDBACK_FILE = DATA_DIR / "interview_feedback.csv"

MAX_FILE_SIZE = 20 * 1024 * 1024

FEEDBACK_COLUMNS = [
    "Feedback ID",
    "Interview ID",
    "Candidate ID",
    "Candidate Name",
    "Technical Knowledge",
    "Communication Skills",
    "Problem Solving",
    "Confidence",
    "Overall Score",
    "Recommendation",
    "Interviewer Remarks",
    "Submitted At"
]

ALLOWED_RECOMMENDATIONS = [
    "Select",
    "Reject",
    "Hold"
]


# --------------------------------------------------
# EMPTY DATAFRAME
# --------------------------------------------------

def empty_feedback():
    return pd.DataFrame(columns=FEEDBACK_COLUMNS)


# --------------------------------------------------
# VALIDATE FILE PATH
# --------------------------------------------------

def get_safe_feedback_path():

    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        file_path = FEEDBACK_FILE.resolve()

        if not file_path.is_relative_to(DATA_DIR):
            return None

        return file_path

    except (OSError, ValueError):
        return None


# --------------------------------------------------
# SAFE CSV READER
# --------------------------------------------------

def get_all_feedback():

    file_path = get_safe_feedback_path()

    if file_path is None:
        return empty_feedback()

    try:

        if not file_path.exists():
            empty_feedback().to_csv(file_path, index=False)
            return empty_feedback()

        if not file_path.is_file():
            return empty_feedback()

        if file_path.stat().st_size > MAX_FILE_SIZE:
            return empty_feedback()

        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False
        )

        if not all(
            column in df.columns
            for column in FEEDBACK_COLUMNS
        ):
            return empty_feedback()

        df = df[FEEDBACK_COLUMNS].copy()

        df = df.drop_duplicates(
            subset=["Feedback ID"],
            keep="last"
        )

        return df.reset_index(drop=True)

    except (
        OSError,
        ValueError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError
    ):
        return empty_feedback()


# --------------------------------------------------
# SAFE CSV WRITER
# --------------------------------------------------

def save_feedback_file(df):

    file_path = get_safe_feedback_path()

    if file_path is None:
        return False

    temp_file = None

    try:

        if not isinstance(df, pd.DataFrame):
            return False

        if not all(
            column in df.columns
            for column in FEEDBACK_COLUMNS
        ):
            return False

        df = df[FEEDBACK_COLUMNS].copy()

        temp_file = file_path.with_name(
            f".{file_path.stem}_{uuid.uuid4().hex}.tmp"
        )

        df.to_csv(
            temp_file,
            index=False,
            encoding="utf-8"
        )

        if temp_file.stat().st_size > MAX_FILE_SIZE:
            return False

        os.replace(temp_file, file_path)

        return True

    except (OSError, ValueError, TypeError):

        return False

    finally:

        if temp_file is not None:

            try:
                if temp_file.exists():
                    temp_file.unlink()
            except OSError:
                pass


# --------------------------------------------------
# CREATE FEEDBACK FILE
# --------------------------------------------------

def create_feedback_file():

    file_path = get_safe_feedback_path()

    if file_path is None:
        return False

    try:

        if not file_path.exists():
            return save_feedback_file(empty_feedback())

        return file_path.is_file()

    except OSError:
        return False


# --------------------------------------------------
# VALIDATE IDENTIFIER
# --------------------------------------------------

def validate_identifier(value, max_length=100):

    if value is None:
        return None

    value = str(value).strip()

    if not value or len(value) > max_length:
        return None

    if any(ord(char) < 32 for char in value):
        return None

    return value


# --------------------------------------------------
# VALIDATE SCORE
# --------------------------------------------------

def validate_score(score):

    try:

        if isinstance(score, bool):
            return None

        score = float(score)

        if not math.isfinite(score):
            return None

        if not 0 <= score <= 10:
            return None

        return round(score, 2)

    except (ValueError, TypeError, OverflowError):
        return None


# --------------------------------------------------
# SAVE INTERVIEW FEEDBACK
# --------------------------------------------------

def save_interview_feedback(
    interview_id,
    candidate_id,
    candidate_name,
    technical_knowledge,
    communication_skills,
    problem_solving,
    confidence,
    recommendation,
    interviewer_remarks
):

    if not create_feedback_file():
        return None

    # Validate identifiers

    interview_id = validate_identifier(interview_id)

    candidate_id = validate_identifier(candidate_id)

    candidate_name = validate_identifier(
        candidate_name,
        max_length=200
    )

    if not interview_id:
        return None

    if not candidate_id:
        return None

    if not candidate_name:
        return None

    # Validate scores

    scores = [
        validate_score(technical_knowledge),
        validate_score(communication_skills),
        validate_score(problem_solving),
        validate_score(confidence)
    ]

    if any(score is None for score in scores):
        return None

    (
        technical_knowledge,
        communication_skills,
        problem_solving,
        confidence
    ) = scores

    # Validate recommendation

    recommendation = str(
        recommendation or ""
    ).strip()

    if recommendation not in ALLOWED_RECOMMENDATIONS:
        return None

    # Validate interviewer remarks

    interviewer_remarks = str(
        interviewer_remarks or ""
    ).strip()

    if len(interviewer_remarks) > 2000:
        return None

    if any(
        ord(char) < 32 and char not in "\n\t\r"
        for char in interviewer_remarks
    ):
        return None

    # Load existing feedback

    df = get_all_feedback()

    if not df.empty:

        existing_interviews = (
            df["Interview ID"]
            .astype(str)
            .str.strip()
        )

        if interview_id in existing_interviews.values:
            return None

    # Calculate overall score

    overall_score = round(
        sum(scores) / len(scores),
        2
    )

    # Generate unique feedback ID

    feedback_id = uuid.uuid4().hex[:12].upper()

    # Create feedback record

    feedback = {
        "Feedback ID": feedback_id,
        "Interview ID": interview_id,
        "Candidate ID": candidate_id,
        "Candidate Name": candidate_name,
        "Technical Knowledge": technical_knowledge,
        "Communication Skills": communication_skills,
        "Problem Solving": problem_solving,
        "Confidence": confidence,
        "Overall Score": overall_score,
        "Recommendation": recommendation,
        "Interviewer Remarks": interviewer_remarks,
        "Submitted At": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    updated_df = pd.concat(
        [
            df,
            pd.DataFrame([feedback])
        ],
        ignore_index=True
    )

    if save_feedback_file(updated_df):
        return feedback_id

    return None


# --------------------------------------------------
# GET FEEDBACK BY CANDIDATE ID
# --------------------------------------------------

def get_candidate_feedback(candidate_id):

    candidate_id = validate_identifier(candidate_id)

    if not candidate_id:
        return empty_feedback()

    df = get_all_feedback()

    if df.empty:
        return empty_feedback()

    result = df[
        df["Candidate ID"].astype(str).str.strip()
        == candidate_id
    ].copy()

    return result.reset_index(drop=True)
