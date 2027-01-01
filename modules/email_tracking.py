import pandas as pd
from pathlib import Path
from datetime import datetime


EMAIL_LOG_FILE = Path("data/final_selection_email_log.csv")


def was_final_email_sent(candidate_id, decision):

    if not EMAIL_LOG_FILE.exists():
        return False

    try:

        email_log = pd.read_csv(EMAIL_LOG_FILE)

        if email_log.empty:
            return False

        candidate_records = email_log[
            email_log["Candidate ID"].astype(str)
            == str(candidate_id)
        ]

        if candidate_records.empty:
            return False

        latest_record = candidate_records.iloc[-1]

        return (
            str(latest_record["Decision"]).strip()
            == str(decision).strip()
        )

    except Exception:
        return False


def record_final_email(candidate_id, candidate_email, decision):

    EMAIL_LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    new_record = pd.DataFrame([{
        "Candidate ID": candidate_id,
        "Email": candidate_email,
        "Decision": decision,
        "Sent At": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }])

    if EMAIL_LOG_FILE.exists():

        existing_records = pd.read_csv(
            EMAIL_LOG_FILE
        )

        updated_records = pd.concat(
            [existing_records, new_record],
            ignore_index=True
        )

    else:

        updated_records = new_record

    updated_records.to_csv(
        EMAIL_LOG_FILE,
        index=False
    )

    return True