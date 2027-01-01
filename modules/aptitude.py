# HireSense AI - Aptitude Assessment Module

import random

aptitude_questions = [
    {
        "category": "Quantitative",
        "question": "A number is increased by 20%. If the original number is 100, what is the new number?",
        "options": ["110", "120", "130", "140"],
        "answer": "120",
        "difficulty": "Easy"
    },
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
        "question": "If A = 1, B = 2, C = 3, what is the value of D?",
        "options": ["3", "4", "5", "6"],
        "answer": "4",
        "difficulty": "Easy"
    },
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
    }
]


def generate_aptitude_test():

    selected_questions = random.sample(
        aptitude_questions,
        9
    )

    random.shuffle(selected_questions)

    test = []

    for question in selected_questions:

        options = question["options"].copy()
        random.shuffle(options)

        test.append({
            "category": question["category"],
            "question": question["question"],
            "options": options,
            "answer": question["answer"],
            "difficulty": question["difficulty"]
        })

    return test