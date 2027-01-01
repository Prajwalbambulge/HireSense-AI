import re
import fitz

SKILLS = [
    "Python",
    "Java",
    "C++",
    "SQL",
    "Machine Learning",
    "Deep Learning",
    "Pandas",
    "NumPy",
    "Statistics",
    "HTML",
    "CSS",
    "JavaScript",
    "React",
    "Django",
    "Flask",
    "Data Analysis",
    "Excel",
    "Power BI",
    "Communication",
    "Problem Solving"
]


def extract_resume_text(pdf_path):

    document = fitz.open(pdf_path)

    text = ""

    for page in document:
        text += page.get_text() + "\n"

    document.close()

    return text


def extract_skills(resume_text):

    found_skills = []

    text = resume_text.lower()

    for skill in SKILLS:

        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, text):
            found_skills.append(skill)

    return found_skills


def calculate_matching_score(candidate_skills, required_skills):

    if not required_skills:
        return 0

    matched = [
        skill for skill in required_skills
        if skill.lower() in [s.lower() for s in candidate_skills]
    ]

    score = (len(matched) / len(required_skills)) * 100

    missing = [
        skill for skill in required_skills
        if skill.lower() not in [s.lower() for s in candidate_skills]
    ]

    return round(score, 2), matched, missing