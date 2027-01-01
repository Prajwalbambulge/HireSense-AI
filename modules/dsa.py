
import random


# DSA Question Bank
DSA_QUESTIONS = [

    {
        "question": "What is the time complexity of accessing an element in an array using its index?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Arrays",
        "difficulty": "Easy"
    },

    {
        "question": "Which data structure follows the LIFO principle?",
        "options": ["Queue", "Stack", "Linked List", "Tree"],
        "correct_answer": "Stack",
        "category": "Stack",
        "difficulty": "Easy"
    },

    {
        "question": "Which data structure follows the FIFO principle?",
        "options": ["Stack", "Tree", "Queue", "Graph"],
        "correct_answer": "Queue",
        "category": "Queue",
        "difficulty": "Easy"
    },

    {
        "question": "What is the worst-case time complexity of linear search?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Searching",
        "difficulty": "Easy"
    },

    {
        "question": "What is the time complexity of binary search on a sorted array?",
        "options": ["O(n)", "O(log n)", "O(n²)", "O(1)"],
        "correct_answer": "O(log n)",
        "category": "Searching",
        "difficulty": "Easy"
    },

    {
        "question": "Which sorting algorithm uses the divide-and-conquer technique?",
        "options": ["Bubble Sort", "Selection Sort", "Merge Sort", "Insertion Sort"],
        "correct_answer": "Merge Sort",
        "category": "Sorting",
        "difficulty": "Medium"
    },

    {
        "question": "In a singly linked list, each node contains:",
        "options": [
            "Data and a pointer to the next node",
            "Only data",
            "Data and two pointers",
            "Only an address"
        ],
        "correct_answer": "Data and a pointer to the next node",
        "category": "Linked List",
        "difficulty": "Easy"
    },

    {
        "question": "Which data structure is commonly used to implement recursion?",
        "options": ["Queue", "Stack", "Graph", "Array"],
        "correct_answer": "Stack",
        "category": "Recursion",
        "difficulty": "Medium"
    },

    {
        "question": "What is the worst-case time complexity of Bubble Sort?",
        "options": ["O(n)", "O(log n)", "O(n²)", "O(1)"],
        "correct_answer": "O(n²)",
        "category": "Sorting",
        "difficulty": "Medium"
    },

    {
        "question": "Which traversal of a Binary Search Tree gives elements in sorted order?",
        "options": ["Preorder", "Postorder", "Inorder", "Level Order"],
        "correct_answer": "Inorder",
        "category": "Trees",
        "difficulty": "Medium"
    },

    {
        "question": "Which data structure is used in Breadth-First Search (BFS)?",
        "options": ["Stack", "Queue", "Heap", "Linked List"],
        "correct_answer": "Queue",
        "category": "Graphs",
        "difficulty": "Medium"
    },

    {
        "question": "What is the time complexity of inserting an element at the beginning of a linked list?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Linked List",
        "difficulty": "Medium"
    },

    {
        "question": "Which data structure is generally used to implement a priority queue efficiently?",
        "options": ["Stack", "Heap", "Array only", "Linked List only"],
        "correct_answer": "Heap",
        "category": "Queue",
        "difficulty": "Medium"
    },

    {
        "question": "What is the time complexity of accessing the middle element of an unsorted singly linked list?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Linked List",
        "difficulty": "Hard"
    },

    {
        "question": "What is the space complexity of an iterative depth-first search using an explicit stack in the worst case?",
        "options": ["O(1)", "O(log n)", "O(V)", "O(V²)"],
        "correct_answer": "O(V)",
        "category": "Graphs",
        "difficulty": "Hard"
    }
]


# Generate a random DSA assessment
def generate_dsa_test(number_of_questions=10):

    selected_questions = random.sample(
        DSA_QUESTIONS,
        min(number_of_questions, len(DSA_QUESTIONS))
    )

    test = []

    for question in selected_questions:

        shuffled_options = question["options"].copy()
        random.shuffle(shuffled_options)

        test.append({
            "question": question["question"],
            "options": shuffled_options,
            "correct_answer": question["correct_answer"],
            "category": question["category"],
            "difficulty": question["difficulty"]
        })

    return test


# Evaluate candidate's DSA answers
def evaluate_dsa_test(test, candidate_answers):

    total_questions = len(test)
    correct_answers = 0
    incorrect_answers = 0
    unanswered = 0

    difficulty_scores = {
        "Easy": {"total": 0, "correct": 0},
        "Medium": {"total": 0, "correct": 0},
        "Hard": {"total": 0, "correct": 0}
    }

    for index, question in enumerate(test):

        difficulty = question["difficulty"]
        difficulty_scores[difficulty]["total"] += 1

        selected_answer = candidate_answers.get(index)

        if selected_answer is None:
            unanswered += 1

        elif selected_answer == question["correct_answer"]:
            correct_answers += 1
            difficulty_scores[difficulty]["correct"] += 1

        else:
            incorrect_answers += 1

    percentage = (
        correct_answers / total_questions * 100
        if total_questions > 0 else 0
    )

    return {
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "incorrect_answers": incorrect_answers,
        "unanswered": unanswered,
        "percentage": round(percentage, 2),
        "difficulty_scores": difficulty_scores
    }