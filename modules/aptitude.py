
import random


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

TOTAL_QUESTIONS = 15

ALLOWED_CATEGORIES = [
    "Quantitative",
    "Logical",
    "Verbal"
]

ALLOWED_DIFFICULTIES = [
    "Easy",
    "Medium",
    "Hard"
]


# --------------------------------------------------
# QUESTION BANK
# --------------------------------------------------

aptitude_questions = [

    # QUANTITATIVE - EASY

    {
        "category": "Quantitative",
        "question": "What is 25% of 400?",
        "options": ["50", "75", "100", "125"],
        "answer": "100",
        "difficulty": "Easy"
    },
    {
        "category": "Quantitative",
        "question": "A train travels 120 km in 2 hours. What is its speed?",
        "options": ["40 km/h", "50 km/h", "60 km/h", "80 km/h"],
        "answer": "60 km/h",
        "difficulty": "Easy"
    },
    {
        "category": "Quantitative",
        "question": "A number is increased by 20%. If the original number is 100, what is the new number?",
        "options": ["110", "120", "130", "140"],
        "answer": "120",
        "difficulty": "Easy"
    },
    {
        "category": "Quantitative",
        "question": "What is the average of 10, 20 and 30?",
        "options": ["15", "20", "25", "30"],
        "answer": "20",
        "difficulty": "Easy"
    },
    {
        "category": "Quantitative",
        "question": "What is the simple interest on ₹1000 at 10% per annum for 2 years?",
        "options": ["₹100", "₹150", "₹200", "₹250"],
        "answer": "₹200",
        "difficulty": "Easy"
    },

    # QUANTITATIVE - MEDIUM

    {
        "category": "Quantitative",
        "question": "If 5 workers complete a task in 10 days, how many days will 10 workers take at the same rate?",
        "options": ["2", "5", "10", "20"],
        "answer": "5",
        "difficulty": "Medium"
    },
    {
        "category": "Quantitative",
        "question": "A product costs ₹800 and is sold at a 15% profit. What is its selling price?",
        "options": ["₹880", "₹900", "₹920", "₹950"],
        "answer": "₹920",
        "difficulty": "Medium"
    },
    {
        "category": "Quantitative",
        "question": "If the ratio of two numbers is 3:5 and their sum is 64, what is the smaller number?",
        "options": ["18", "24", "30", "40"],
        "answer": "24",
        "difficulty": "Medium"
    },
    {
        "category": "Quantitative",
        "question": "A car covers 150 km in 3 hours. How far will it travel in 5 hours at the same speed?",
        "options": ["200 km", "225 km", "250 km", "300 km"],
        "answer": "250 km",
        "difficulty": "Medium"
    },
    {
        "category": "Quantitative",
        "question": "What is the compound amount on ₹1000 at 10% per annum for 2 years, compounded annually?",
        "options": ["₹1100", "₹1200", "₹1210", "₹1220"],
        "answer": "₹1210",
        "difficulty": "Medium"
    },

    # LOGICAL - EASY

    {
        "category": "Logical",
        "question": "Find the next number: 2, 4, 8, 16, ?",
        "options": ["20", "24", "32", "36"],
        "answer": "32",
        "difficulty": "Easy"
    },
    {
        "category": "Logical",
        "question": "Find the odd one out.",
        "options": ["Apple", "Mango", "Carrot", "Banana"],
        "answer": "Carrot",
        "difficulty": "Easy"
    },
    {
        "category": "Logical",
        "question": "If A = 1, B = 2 and C = 3, what is the value of D?",
        "options": ["3", "4", "5", "6"],
        "answer": "4",
        "difficulty": "Easy"
    },
    {
        "category": "Logical",
        "question": "Find the next number: 5, 10, 15, 20, ?",
        "options": ["22", "25", "30", "35"],
        "answer": "25",
        "difficulty": "Easy"
    },
    {
        "category": "Logical",
        "question": "Which direction is opposite to North?",
        "options": ["East", "West", "South", "North-East"],
        "answer": "South",
        "difficulty": "Easy"
    },

    # LOGICAL - MEDIUM

    {
        "category": "Logical",
        "question": "Find the next number: 3, 6, 11, 18, 27, ?",
        "options": ["36", "38", "40", "42"],
        "answer": "38",
        "difficulty": "Medium"
    },
    {
        "category": "Logical",
        "question": "If CAT is coded as DBU, how is DOG coded?",
        "options": ["EPH", "EOG", "FPH", "DPH"],
        "answer": "EPH",
        "difficulty": "Medium"
    },
    {
        "category": "Logical",
        "question": "A is taller than B. B is taller than C. Who is the shortest?",
        "options": ["A", "B", "C", "Cannot determine"],
        "answer": "C",
        "difficulty": "Medium"
    },
    {
        "category": "Logical",
        "question": "Find the missing number: 1, 4, 9, 16, 25, ?",
        "options": ["30", "36", "40", "49"],
        "answer": "36",
        "difficulty": "Medium"
    },
    {
        "category": "Logical",
        "question": "If yesterday was Monday, what day will it be tomorrow?",
        "options": ["Tuesday", "Wednesday", "Thursday", "Friday"],
        "answer": "Wednesday",
        "difficulty": "Medium"
    },

    # VERBAL - EASY

    {
        "category": "Verbal",
        "question": "Choose the synonym of 'Abundant'.",
        "options": ["Rare", "Plentiful", "Little", "Empty"],
        "answer": "Plentiful",
        "difficulty": "Easy"
    },
    {
        "category": "Verbal",
        "question": "Choose the correct spelling.",
        "options": ["Recieve", "Receive", "Receeve", "Receve"],
        "answer": "Receive",
        "difficulty": "Easy"
    },
    {
        "category": "Verbal",
        "question": "Choose the antonym of 'Expand'.",
        "options": ["Increase", "Grow", "Contract", "Extend"],
        "answer": "Contract",
        "difficulty": "Easy"
    },
    {
        "category": "Verbal",
        "question": "Choose the synonym of 'Rapid'.",
        "options": ["Slow", "Quick", "Weak", "Late"],
        "answer": "Quick",
        "difficulty": "Easy"
    },
    {
        "category": "Verbal",
        "question": "Choose the antonym of 'Ancient'.",
        "options": ["Old", "Historic", "Modern", "Traditional"],
        "answer": "Modern",
        "difficulty": "Easy"
    },

    # VERBAL - MEDIUM

    {
        "category": "Verbal",
        "question": "Choose the correct word: She has been working here _____ 2022.",
        "options": ["for", "since", "from", "during"],
        "answer": "since",
        "difficulty": "Medium"
    },
    {
        "category": "Verbal",
        "question": "Choose the synonym of 'Meticulous'.",
        "options": ["Careless", "Precise", "Lazy", "Impatient"],
        "answer": "Precise",
        "difficulty": "Medium"
    },
    {
        "category": "Verbal",
        "question": "Choose the antonym of 'Optimistic'.",
        "options": ["Hopeful", "Positive", "Pessimistic", "Confident"],
        "answer": "Pessimistic",
        "difficulty": "Medium"
    },
    {
        "category": "Verbal",
        "question": "Choose the grammatically correct sentence.",
        "options": [
            "He do not like coffee.",
            "He does not likes coffee.",
            "He does not like coffee.",
            "He not like coffee."
        ],
        "answer": "He does not like coffee.",
        "difficulty": "Medium"
    },
    {
        "category": "Verbal",
        "question": "What does the phrase 'Break the ice' mean?",
        "options": [
            "To start a conversation",
            "To destroy something",
            "To become angry",
            "To stop working"
        ],
        "answer": "To start a conversation",
        "difficulty": "Medium"
    },

    # HARD QUESTIONS

    {
        "category": "Quantitative",
        "question": "A sum doubles in 8 years at simple interest. What is the annual rate?",
        "options": ["10%", "12.5%", "15%", "20%"],
        "answer": "12.5%",
        "difficulty": "Hard"
    },
    {
        "category": "Logical",
        "question": "Find the next number: 1, 2, 6, 24, 120, ?",
        "options": ["240", "360", "600", "720"],
        "answer": "720",
        "difficulty": "Hard"
    },
    {
        "category": "Verbal",
        "question": "Choose the word closest in meaning to 'Ephemeral'.",
        "options": ["Permanent", "Temporary", "Eternal", "Constant"],
        "answer": "Temporary",
        "difficulty": "Hard"
    },
    {
        "category": "Quantitative",
        "question": "If x + 1/x = 5, what is x² + 1/x²?",
        "options": ["21", "23", "25", "27"],
        "answer": "23",
        "difficulty": "Hard"
    },
    {
        "category": "Logical",
        "question": "A clock shows 3:15. What is the smaller angle between the hour and minute hands?",
        "options": ["0°", "7.5°", "15°", "30°"],
        "answer": "7.5°",
        "difficulty": "Hard"
    }
]


# --------------------------------------------------
# VALIDATE QUESTION
# --------------------------------------------------

def validate_question(question):

    if not isinstance(question, dict):
        return False

    required_fields = [
        "category",
        "question",
        "options",
        "answer",
        "difficulty"
    ]

    if not all(
        field in question
        for field in required_fields
    ):
        return False

    category = question["category"]
    question_text = question["question"]
    options = question["options"]
    answer = question["answer"]
    difficulty = question["difficulty"]

    if not isinstance(category, str):
        return False

    if category not in ALLOWED_CATEGORIES:
        return False

    if not isinstance(question_text, str):
        return False

    if not question_text.strip() or len(question_text) > 1000:
        return False

    if not isinstance(options, list):
        return False

    if len(options) < 2 or len(options) > 6:
        return False

    if not all(
        isinstance(option, str)
        and option.strip()
        and len(option) <= 300
        for option in options
    ):
        return False

    normalized_options = [
        option.strip().casefold()
        for option in options
    ]

    if len(set(normalized_options)) != len(options):
        return False

    if not isinstance(answer, str):
        return False

    if answer.strip() not in [
        option.strip()
        for option in options
    ]:
        return False

    if difficulty not in ALLOWED_DIFFICULTIES:
        return False

    return True


# --------------------------------------------------
# GET VALID QUESTIONS
# --------------------------------------------------

def get_valid_questions():

    valid_questions = []

    for question in aptitude_questions:

        if validate_question(question):

            valid_questions.append({
                "category": question["category"],
                "question": question["question"],
                "options": list(question["options"]),
                "answer": question["answer"],
                "difficulty": question["difficulty"]
            })

    return valid_questions


# --------------------------------------------------
# GENERATE RANDOM APTITUDE TEST
# --------------------------------------------------

def generate_aptitude_test():

    valid_questions = get_valid_questions()

    if len(valid_questions) < TOTAL_QUESTIONS:
        raise ValueError(
            f"At least {TOTAL_QUESTIONS} valid questions are required."
        )

    # Balance the assessment across categories.

    category_groups = {
        category: [
            question
            for question in valid_questions
            if question["category"] == category
        ]
        for category in ALLOWED_CATEGORIES
    }

    selected_questions = []

    # Select 5 questions from each category.

    for category in ALLOWED_CATEGORIES:

        available = category_groups[category]

        if len(available) < 5:
            raise ValueError(
                f"At least 5 valid {category} questions are required."
            )

        selected_questions.extend(
            random.sample(available, 5)
        )

    # Randomize question order.

    random.shuffle(selected_questions)

    test = []

    for question in selected_questions:

        options = list(question["options"])

        random.shuffle(options)

        test.append({
            "category": question["category"],
            "question": question["question"],
            "options": options,
            "answer": question["answer"],
            "difficulty": question["difficulty"]
        })

    return test
