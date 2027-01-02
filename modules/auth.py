
import os
import re
import hmac
import hashlib
import secrets
import tempfile
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
USERS_FILE = DATA_DIR / "users.csv"

PASSWORD_ITERATIONS = 310_000

# Original authentication settings
LEGACY_ITERATIONS = 200_000

MIN_PASSWORD_LENGTH = 8

USER_COLUMNS = [
    "Username",
    "Password Hash",
    "Salt",
    "Role",
    "Active",
    "Created At"
]


# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

def validate_password(password):

    if not isinstance(password, str):
        return False, "Password must be text."

    if len(password) < MIN_PASSWORD_LENGTH:
        return False, "Password must contain at least 8 characters."

    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain an uppercase letter."

    if not re.search(r"[a-z]", password):
        return False, "Password must contain a lowercase letter."

    if not re.search(r"\d", password):
        return False, "Password must contain a number."

    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must contain a special character."

    return True, "Password is valid."


# --------------------------------------------------
# CURRENT PASSWORD HASHING
# --------------------------------------------------

def hash_password(password, salt=None):

    if not isinstance(password, str):
        raise ValueError("Invalid password.")

    if salt is None:
        salt = secrets.token_hex(16)

    salt_bytes = bytes.fromhex(salt)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        PASSWORD_ITERATIONS
    )

    return password_hash.hex(), salt


# --------------------------------------------------
# PASSWORD VERIFICATION
# --------------------------------------------------

def _verify_password_version(password, stored_hash, salt):

    if not all(
        isinstance(value, str)
        for value in [password, stored_hash, salt]
    ):
        return None

    # Check the current password format
    try:

        current_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            PASSWORD_ITERATIONS
        ).hex()

        if hmac.compare_digest(current_hash, stored_hash):
            return "current"

    except (ValueError, TypeError):
        pass

    # Check the original password format
    try:

        legacy_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            LEGACY_ITERATIONS
        ).hex()

        if hmac.compare_digest(legacy_hash, stored_hash):
            return "legacy"

    except (ValueError, TypeError):
        pass

    return None


def verify_password(password, stored_hash, salt):

    return (
        _verify_password_version(
            password,
            stored_hash,
            salt
        ) is not None
    )


# --------------------------------------------------
# USER DATAFRAME
# --------------------------------------------------

def empty_users():

    return pd.DataFrame(columns=USER_COLUMNS)


def load_users():

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not USERS_FILE.exists():
        return empty_users()

    try:

        if USERS_FILE.stat().st_size > 5 * 1024 * 1024:
            return empty_users()

        users = pd.read_csv(
            USERS_FILE,
            dtype=str,
            keep_default_na=False
        )

        for column in USER_COLUMNS:

            if column not in users.columns:
                users[column] = ""

        users = users[USER_COLUMNS].copy()

        users["Username"] = users["Username"].str.strip()
        users["Role"] = users["Role"].str.strip()

        users["Active"] = (
            users["Active"]
            .astype(str)
            .str.strip()
            .str.lower()
        )

        users = users[
            users["Username"].str.len().between(1, 50)
        ]

        users = users[
            users["Role"].isin(["Admin", "Recruiter"])
        ]

        users = users[
            ~users["Username"].str.casefold().duplicated(
                keep="first"
            )
        ]

        return users.reset_index(drop=True)

    except (
        OSError,
        pd.errors.ParserError,
        UnicodeDecodeError,
        ValueError
    ):
        return empty_users()


# --------------------------------------------------
# SAVE USERS SAFELY
# --------------------------------------------------

def save_users(users):

    if not isinstance(users, pd.DataFrame):
        return False

    temp_path = None

    try:

        DATA_DIR.mkdir(parents=True, exist_ok=True)

        users = users.copy()

        for column in USER_COLUMNS:

            if column not in users.columns:
                users[column] = ""

        users = users[USER_COLUMNS].copy()

        if users["Username"].duplicated().any():
            return False

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            suffix=".tmp",
            prefix="users_",
            dir=DATA_DIR,
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)

            users.to_csv(
                temp_file,
                index=False
            )

        os.replace(temp_path, USERS_FILE)

        return True

    except (OSError, ValueError, TypeError):

        if temp_path is not None and temp_path.exists():

            try:
                temp_path.unlink()
            except OSError:
                pass

        return False


# --------------------------------------------------
# INITIALIZE ADMIN ACCOUNT
# --------------------------------------------------

def initialize_users():

    users = load_users()

    if not users.empty:
        return True

    username = str(
        st.secrets.get("INITIAL_ADMIN_USERNAME", "")
    ).strip()

    password = str(
        st.secrets.get("INITIAL_ADMIN_PASSWORD", "")
    )

    if not username or not password:
        return False

    valid, _ = validate_password(password)

    if not valid:
        return False

    password_hash, salt = hash_password(password)

    admin = pd.DataFrame([{
        "Username": username,
        "Password Hash": password_hash,
        "Salt": salt,
        "Role": "Admin",
        "Active": "true",
        "Created At": datetime.now(
            timezone.utc
        ).isoformat()
    }])

    return save_users(admin)


# --------------------------------------------------
# ADMIN CHECK
# --------------------------------------------------

def is_admin():

    return (
        st.session_state.get("logged_in", False)
        and st.session_state.get("role") == "Admin"
    )


# --------------------------------------------------
# LOGIN WITH AUTOMATIC HASH UPGRADE
# --------------------------------------------------

def login_user(username, password):

    if not isinstance(username, str):
        return False

    if not isinstance(password, str):
        return False

    username = username.strip()

    if not username or not password:
        return False

    users = load_users()

    matching_users = users[
        users["Username"].str.casefold()
        == username.casefold()
    ]

    if matching_users.empty:
        return False

    index = matching_users.index[0]
    user = users.loc[index]

    if user["Active"] != "true":
        return False

    version = _verify_password_version(
        password,
        user["Password Hash"],
        user["Salt"]
    )

    if version is None:
        return False

    # Automatically upgrade an old password hash
    if version == "legacy":

        try:

            new_hash, new_salt = hash_password(password)

            users.loc[index, "Password Hash"] = new_hash
            users.loc[index, "Salt"] = new_salt

            # Login remains available even if saving the upgrade fails.
            save_users(users)

        except (ValueError, TypeError):
            pass

    st.session_state["logged_in"] = True
    st.session_state["username"] = user["Username"]
    st.session_state["role"] = user["Role"]

    return True


# --------------------------------------------------
# ADD USER
# --------------------------------------------------

def add_user(username, password, role):

    if not is_admin():
        return False, "Only administrators can add users."

    if not isinstance(username, str):
        return False, "Invalid username."

    username = username.strip()

    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        return False, (
            "Username must be 3–50 characters and contain "
            "only letters, numbers, underscores, dots or hyphens."
        )

    if role not in ["Admin", "Recruiter"]:
        return False, "Invalid user role."

    valid, message = validate_password(password)

    if not valid:
        return False, message

    users = load_users()

    if (
        users["Username"].str.casefold()
        == username.casefold()
    ).any():

        return False, "Username already exists."

    password_hash, salt = hash_password(password)

    new_user = {
        "Username": username,
        "Password Hash": password_hash,
        "Salt": salt,
        "Role": role,
        "Active": "true",
        "Created At": datetime.now(
            timezone.utc
        ).isoformat()
    }

    updated_users = pd.concat(
        [
            users,
            pd.DataFrame([new_user])
        ],
        ignore_index=True
    )

    if not save_users(updated_users):
        return False, "Unable to save the new user."

    return True, "User created successfully."


# --------------------------------------------------
# CHANGE PASSWORD
# --------------------------------------------------

def change_password(username, current_password, new_password):

    if not st.session_state.get("logged_in", False):
        return False, "Please log in first."

    if username != st.session_state.get("username"):
        return False, "Unauthorized password change."

    valid, message = validate_password(new_password)

    if not valid:
        return False, message

    if current_password == new_password:
        return False, "New password must be different."

    users = load_users()

    matching_users = users[
        users["Username"] == username
    ]

    if matching_users.empty:
        return False, "User account not found."

    index = matching_users.index[0]
    user = users.loc[index]

    if not verify_password(
        current_password,
        user["Password Hash"],
        user["Salt"]
    ):
        return False, "Current password is incorrect."

    new_hash, new_salt = hash_password(new_password)

    users.loc[index, "Password Hash"] = new_hash
    users.loc[index, "Salt"] = new_salt

    if not save_users(users):
        return False, "Unable to update password."

    return True, "Password changed successfully."


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def logout_user():

    keys_to_clear = [
        "logged_in",
        "username",
        "role",
        "login_attempts",
        "login_lock_until"
    ]

    for key in keys_to_clear:

        if key in st.session_state:
            del st.session_state[key]
