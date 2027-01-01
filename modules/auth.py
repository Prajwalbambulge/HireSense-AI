
import streamlit as st
import pandas as pd
import hashlib
import secrets
import hmac
from pathlib import Path

USERS_FILE = Path("data/users.csv")
ITERATIONS = 200000


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        str(salt).encode("utf-8"),
        ITERATIONS
    ).hex()


def initialize_users():
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not USERS_FILE.exists():
        default_users = []

        for username, password, role in [
            ("admin", "Admin@123", "Admin"),
            ("recruiter", "Recruiter@123", "Recruiter")
        ]:
            salt = secrets.token_hex(16)

            default_users.append({
                "Username": username,
                "Salt": salt,
                "Password Hash": hash_password(password, salt),
                "Role": role,
                "Active": True
            })

        pd.DataFrame(default_users).to_csv(
            USERS_FILE,
            index=False
        )


def load_users():
    initialize_users()

    return pd.read_csv(
        USERS_FILE,
        dtype=str,
        keep_default_na=False
    )


def login_user(username, password):
    try:
        users = load_users()

        username = str(username).strip()

        matching = users[
            (users["Username"] == username)
            & (users["Active"].str.lower() == "true")
        ]

        if matching.empty:
            return False

        user = matching.iloc[0]

        entered_hash = hash_password(
            password,
            user["Salt"]
        )

        if hmac.compare_digest(
            entered_hash,
            user["Password Hash"]
        ):
            st.session_state.logged_in = True
            st.session_state.username = username
            st.session_state.role = user["Role"]

            return True

        return False

    except Exception:
        return False


def add_user(username, password, role):
    try:
        username = str(username).strip()

        if not username:
            return False, "Username cannot be empty."

        if len(password) < 8:
            return False, "Password must contain at least 8 characters."

        if role not in ["Admin", "Recruiter"]:
            return False, "Invalid role."

        users = load_users()

        if username.lower() in users["Username"].str.lower().values:
            return False, "Username already exists."

        salt = secrets.token_hex(16)

        new_user = pd.DataFrame([{
            "Username": username,
            "Salt": salt,
            "Password Hash": hash_password(password, salt),
            "Role": role,
            "Active": True
        }])

        updated_users = pd.concat(
            [users, new_user],
            ignore_index=True
        )

        updated_users.to_csv(
            USERS_FILE,
            index=False
        )

        return True, "User created successfully."

    except Exception as error:
        return False, f"Unable to create user: {error}"


def logout_user():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None

def change_password(username, current_password, new_password):

    try:
        users = load_users()

        matching = users[
            users["Username"] == username
        ]

        if matching.empty:
            return False, "User not found."

        index = matching.index[0]
        user = users.loc[index]

        current_hash = hash_password(
            current_password,
            user["Salt"]
        )

        if not hmac.compare_digest(
            current_hash,
            user["Password Hash"]
        ):
            return False, "Current password is incorrect."

        if len(new_password) < 8:
            return False, "New password must contain at least 8 characters."

        new_salt = secrets.token_hex(16)

        users.loc[index, "Salt"] = new_salt
        users.loc[index, "Password Hash"] = hash_password(
            new_password,
            new_salt
        )

        users.to_csv(USERS_FILE, index=False)

        return True, "Password changed successfully."

    except Exception as error:
        return False, f"Password change failed: {error}"
