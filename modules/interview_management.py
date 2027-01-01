
import pandas as pd
from pathlib import Path
from datetime import datetime
import uuid


INTERVIEW_FILE = Path("data/interviews.csv")


def create_interview_file():

    INTERVIEW_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not INTERVIEW_FILE.exists():

        columns = [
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

        pd.DataFrame(
            columns=columns
        ).to_csv(
            INTERVIEW_FILE,
            index=False
        )


def get_all_interviews():

    create_interview_file()

    interviews = pd.read_csv(
        INTERVIEW_FILE
    )

    return interviews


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

    create_interview_file()

    interviews = get_all_interviews()

    interview_id = str(uuid.uuid4())[:8].upper()

    new_interview = {
        "Interview ID": interview_id,
        "Candidate ID": candidate_id,
        "Candidate Name": candidate_name,
        "Position": position,
        "Interview Date": str(interview_date),
        "Interview Time": str(interview_time),
        "Interviewer": interviewer,
        "Interview Type": interview_type,
        "Meeting Link": meeting_link,
        "Status": "Scheduled",
        "Notes": notes,
        "Created At": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    interviews = pd.concat(
        [
            interviews,
            pd.DataFrame([new_interview])
        ],
        ignore_index=True
    )

    interviews.to_csv(
        INTERVIEW_FILE,
        index=False
    )

    return interview_id


def update_interview_status(
    interview_id,
    new_status
):

    create_interview_file()

    interviews = get_all_interviews()

    if interviews.empty:
        return False

    matching_interview = (
        interviews["Interview ID"].astype(str)
        == str(interview_id)
    )

    if not matching_interview.any():
        return False

    allowed_statuses = [
        "Scheduled",
        "Completed",
        "Cancelled",
        "Rescheduled",
        "No Show"
    ]

    if new_status not in allowed_statuses:
        return False

    interviews.loc[
        matching_interview,
        "Status"
    ] = new_status

    interviews.to_csv(
        INTERVIEW_FILE,
        index=False
    )

    return True


def delete_interview(interview_id):

    create_interview_file()

    interviews = get_all_interviews()

    if interviews.empty:
        return False

    updated_interviews = interviews[
        interviews["Interview ID"].astype(str)
        != str(interview_id)
    ]

    if len(updated_interviews) == len(interviews):
        return False

    updated_interviews.to_csv(
        INTERVIEW_FILE,
        index=False
    )

    return True
