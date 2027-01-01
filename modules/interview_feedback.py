
import pandas as pd
from pathlib import Path
from datetime import datetime
import uuid


FEEDBACK_FILE = Path("data/interview_feedback.csv")


# --------------------------------------------------
# CREATE FEEDBACK FILE
# --------------------------------------------------

def create_feedback_file():

    FEEDBACK_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    columns = [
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

    if not FEEDBACK_FILE.exists():

        pd.DataFrame(
            columns=columns
        ).to_csv(
            FEEDBACK_FILE,
            index=False
        )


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

    create_feedback_file()

    overall_score = round(
        (
            technical_knowledge
            + communication_skills
            + problem_solving
            + confidence
        ) / 4,
        2
    )

    feedback_id = str(uuid.uuid4())[:8].upper()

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

    df = pd.read_csv(FEEDBACK_FILE)

    df = pd.concat(
        [
            df,
            pd.DataFrame([feedback])
        ],
        ignore_index=True
    )

    df.to_csv(
        FEEDBACK_FILE,
        index=False
    )

    return feedback_id


# --------------------------------------------------
# GET ALL INTERVIEW FEEDBACK
# --------------------------------------------------

def get_all_feedback():

    create_feedback_file()

    return pd.read_csv(FEEDBACK_FILE)


# --------------------------------------------------
# GET FEEDBACK BY CANDIDATE ID
# --------------------------------------------------

def get_candidate_feedback(candidate_id):

    df = get_all_feedback()

    return df[
        df["Candidate ID"].astype(str)
        == str(candidate_id)
    ]
