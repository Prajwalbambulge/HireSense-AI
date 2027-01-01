# HireSense AI

### AI-Powered Recruitment and Candidate Assessment Platform

HireSense AI is an intelligent recruitment platform built using Python and Streamlit. It helps recruiters manage candidate applications, screen resumes, conduct assessments, evaluate interviews, and make data-driven hiring decisions.

## Features

- **Resume Screening** – Screen candidate resumes.
- **Candidate Management** – Manage candidate profiles and applications.
- **Candidate Ranking** – Rank candidates based on assessment performance.
- **Aptitude Assessment** – Evaluate aptitude skills.
- **DSA Assessment** – Evaluate data structures and algorithms skills.
- **Candidate Shortlisting** – Support candidate selection.
- **Interview Management** – Manage interview processes.
- **Interview Feedback** – Record interview evaluations.
- **Final Selection** – Generate final hiring recommendations.
- **Hiring Analytics** – Analyze recruitment performance.
- **Email Notifications** – Send candidate notifications.
- **Email History** – Track final selection emails.
- **Role-Based Access** – Separate Admin and Recruiter access.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Streamlit | Web application |
| Pandas | Data processing |
| NumPy | Numerical operations |
| Scikit-learn | Machine learning |
| PyMuPDF | PDF processing |
| Plotly | Data visualization |

## Project Structure

```text
HireSense-AI/
│
├── app.py
├── requirements.txt
├── .gitignore
│
├── modules/
│   ├── aptitude.py
│   ├── auth.py
│   ├── candidate_profile.py
│   ├── candidate_ranking.py
│   ├── candidate_recommendation.py
│   ├── candidate_report.py
│   ├── candidate_timeline.py
│   ├── dsa.py
│   ├── email_history.py
│   ├── email_notification.py
│   ├── email_tracking.py
│   ├── final_selection.py
│   ├── hiring_analytics.py
│   ├── interview_feedback.py
│   ├── interview_management.py
│   └── resume_screening.py
│
├── data/                 # Local data (not tracked by Git)
└── .streamlit/           # Local secrets (not tracked by Git)
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Prajwalbambulge/HireSense-AI.git
```

### 2. Navigate to the project

```bash
cd HireSense-AI
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure email credentials

Create `.streamlit/secrets.toml` locally and configure:

```toml
EMAIL_ADDRESS = "your-email@example.com"
EMAIL_PASSWORD = "your-email-app-password"
```

Never upload real credentials to GitHub.

### 5. Run the application

```bash
streamlit run app.py
```

## Project Information

**Project Name:** HireSense AI  
**Developer:** Prajwal Bambulge  
**GitHub:** [Prajwalbambulge](https://github.com/Prajwalbambulge)  
**Repository:** [HireSense AI](https://github.com/Prajwalbambulge/HireSense-AI)

## Future Enhancements

- Advanced AI-based resume matching.
- Improved candidate recommendation algorithms.
- Enhanced recruitment analytics.
- Automated interview evaluation.
- Cloud deployment and scalability.

---

*HireSense AI – Making recruitment smarter through technology.*