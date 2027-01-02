
import re
import fitz

from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

RESUME_DIR = Path("data/resumes").resolve()

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_PAGES = 50
MAX_TEXT_LENGTH = 2 * 1024 * 1024


# --------------------------------------------------
# SKILLS DATABASE
# --------------------------------------------------

SKILLS = [
    "Python",
    "Java",
    "C++",
    "C",
    "C#",
    "SQL",
    "MySQL",
    "PostgreSQL",
    "MongoDB",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "Natural Language Processing",
    "Computer Vision",
    "Pandas",
    "NumPy",
    "SciPy",
    "Scikit-learn",
    "TensorFlow",
    "PyTorch",
    "Statistics",
    "Probability",
    "Data Structures",
    "Algorithms",
    "Data Analysis",
    "Data Visualization",
    "Excel",
    "Power BI",
    "Tableau",
    "HTML",
    "CSS",
    "JavaScript",
    "TypeScript",
    "React",
    "Angular",
    "Node.js",
    "Django",
    "Flask",
    "FastAPI",
    "Streamlit",
    "Git",
    "GitHub",
    "Linux",
    "Docker",
    "AWS",
    "Azure",
    "Google Cloud",
    "REST API",
    "Communication",
    "Problem Solving",
    "Teamwork",
    "Leadership",
    "Critical Thinking"
]


# --------------------------------------------------
# NORMALIZE TEXT
# --------------------------------------------------

def normalize_text(text):

    if not isinstance(text, str):
        return ""

    text = text.lower()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# --------------------------------------------------
# VALIDATE RESUME FILE
# --------------------------------------------------

def validate_resume_file(pdf_path):

    try:

        if not pdf_path:
            return False

        path = Path(pdf_path).resolve(strict=True)

        # Ensure the file is inside the resume directory.
        if not path.is_relative_to(RESUME_DIR):
            return False

        if not path.is_file():
            return False

        if path.suffix.lower() != ".pdf":
            return False

        file_size = path.stat().st_size

        if file_size <= 0 or file_size > MAX_FILE_SIZE:
            return False

        # Verify PDF signature.
        with path.open("rb") as file:

            if file.read(5) != b"%PDF-":
                return False

        return True

    except (OSError, ValueError, RuntimeError, TypeError):
        return False


# --------------------------------------------------
# EXTRACT RESUME TEXT
# --------------------------------------------------

def extract_resume_text(pdf_path):

    if not validate_resume_file(pdf_path):
        return ""

    document = None

    try:

        path = Path(pdf_path).resolve(strict=True)

        document = fitz.open(str(path))

        if document.needs_pass:
            return ""

        if document.page_count <= 0:
            return ""

        if document.page_count > MAX_PAGES:
            return ""

        extracted_text = []
        total_length = 0

        for page in document:

            remaining = MAX_TEXT_LENGTH - total_length

            if remaining <= 0:
                break

            page_text = page.get_text("text")

            page_text = page_text[:remaining]

            extracted_text.append(page_text)

            total_length += len(page_text)

        result = "\n".join(extracted_text)

        # Remove null characters and normalize line endings.
        result = result.replace("\x00", "")
        result = result.replace("\r\n", "\n")

        return result.strip()

    except (
        fitz.FileDataError,
        fitz.FileNotFoundError,
        RuntimeError,
        ValueError,
        OSError
    ):
        return ""

    finally:

        if document is not None:

            try:
                document.close()
            except Exception:
                pass


# --------------------------------------------------
# EXTRACT SKILLS
# --------------------------------------------------

def extract_skills(resume_text):

    if not isinstance(resume_text, str):
        return []

    if not resume_text.strip():
        return []

    normalized = normalize_text(resume_text)

    found_skills = []

    for skill in SKILLS:

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(skill.lower())
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, normalized):

            found_skills.append(skill)

    return found_skills


# --------------------------------------------------
# NORMALIZE SKILL LIST
# --------------------------------------------------

def normalize_skill_list(skills):

    if not isinstance(skills, (list, tuple, set)):
        return []

    normalized = {}

    for skill in skills:

        if not isinstance(skill, str):
            continue

        skill = skill.strip()

        if not skill:
            continue

        key = skill.casefold()

        if key not in normalized:
            normalized[key] = skill

    return normalized


# --------------------------------------------------
# CALCULATE MATCHING SCORE
# --------------------------------------------------

def calculate_matching_score(
    candidate_skills,
    required_skills
):

    candidate = normalize_skill_list(candidate_skills)
    required = normalize_skill_list(required_skills)

    if not required:
        return 0, [], []

    candidate_keys = set(candidate.keys())

    matched = [
        skill
        for key, skill in required.items()
        if key in candidate_keys
    ]

    missing = [
        skill
        for key, skill in required.items()
        if key not in candidate_keys
    ]

    score = (
        len(matched) / len(required)
    ) * 100

    return round(score, 2), matched, missing


# --------------------------------------------------
# GET RESUME SCREENING SUMMARY
# --------------------------------------------------

def get_resume_screening_summary(
    candidate_skills,
    required_skills
):

    score, matched, missing = calculate_matching_score(
        candidate_skills,
        required_skills
    )

    if score >= 80:
        recommendation = "Excellent Match"

    elif score >= 60:
        recommendation = "Good Match"

    elif score >= 40:
        recommendation = "Moderate Match"

    else:
        recommendation = "Low Match"

    return {
        "Matching Score": score,
        "Matched Skills": matched,
        "Missing Skills": missing,
        "Total Required Skills": len(matched) + len(missing),
        "Recommendation": recommendation
    }
