import pandas as pd
from pathlib import Path


EMAIL_LOG_FILE = Path("data/final_selection_email_log.csv")


def get_email_history():

    if not EMAIL_LOG_FILE.exists():
        return pd.DataFrame(
            columns=[
                "Candidate ID",
                "Email",
                "Decision",
                "Sent At"
            ]
        )

    try:

        history = pd.read_csv(EMAIL_LOG_FILE)

        if history.empty:
            return history

        return history.sort_values(
            by="Sent At",
            ascending=False
        ).reset_index(drop=True)

    except Exception:
        return pd.DataFrame()


def get_email_history_summary():

    history = get_email_history()

    return {
        "Total Emails": len(history),
        "Selected": (
            history["Decision"].eq("Select").sum()
            if not history.empty else 0
        ),
        "On Hold": (
            history["Decision"].eq("Hold").sum()
            if not history.empty else 0
        ),
        "Rejected": (
            history["Decision"].eq("Reject").sum()
            if not history.empty else 0
        )
    }