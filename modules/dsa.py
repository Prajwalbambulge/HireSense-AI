
import random


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ALLOWED_DIFFICULTIES = [
    "Easy",
    "Medium",
    "Hard"
]

TOTAL_QUESTIONS = 10


# --------------------------------------------------
# DSA QUESTION BANK
# --------------------------------------------------

DSA_QUESTIONS = [

    # ARRAYS

    {
        "question": "What is the time complexity of accessing an element in an array using its index?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Arrays",
        "difficulty": "Easy"
    },
    {
        "question": "Which operation inserts an element at the beginning of an array in the worst case?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Arrays",
        "difficulty": "Medium"
    },
    {
        "question": "What is the space complexity of an array containing n integers?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Arrays",
        "difficulty": "Easy"
    },
    {
        "question": "Which technique is commonly used to find a subarray with a given sum when all numbers are positive?",
        "options": ["Sliding Window", "DFS", "Binary Tree", "Heap Sort"],
        "correct_answer": "Sliding Window",
        "category": "Arrays",
        "difficulty": "Medium"
    },

    # STACKS

    {
        "question": "Which data structure follows the LIFO principle?",
        "options": ["Queue", "Stack", "Linked List", "Tree"],
        "correct_answer": "Stack",
        "category": "Stack",
        "difficulty": "Easy"
    },
    {
        "question": "Which operation removes the top element from a stack?",
        "options": ["Push", "Pop", "Peek", "Enqueue"],
        "correct_answer": "Pop",
        "category": "Stack",
        "difficulty": "Easy"
    },
    {
        "question": "Which data structure is commonly used to check balanced parentheses?",
        "options": ["Queue", "Stack", "Heap", "Graph"],
        "correct_answer": "Stack",
        "category": "Stack",
        "difficulty": "Medium"
    },
    {
        "question": "What is the time complexity of push and pop operations in a typical stack implementation?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Stack",
        "difficulty": "Medium"
    },

    # QUEUES

    {
        "question": "Which data structure follows the FIFO principle?",
        "options": ["Stack", "Tree", "Queue", "Graph"],
        "correct_answer": "Queue",
        "category": "Queue",
        "difficulty": "Easy"
    },
    {
        "question": "Which operation adds an element to a queue?",
        "options": ["Push", "Pop", "Enqueue", "Peek"],
        "correct_answer": "Enqueue",
        "category": "Queue",
        "difficulty": "Easy"
    },
    {
        "question": "Which data structure is generally used to implement a priority queue efficiently?",
        "options": ["Stack", "Heap", "Array only", "Linked List only"],
        "correct_answer": "Heap",
        "category": "Queue",
        "difficulty": "Medium"
    },

    # LINKED LISTS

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
        "question": "What is the time complexity of inserting an element at the beginning of a linked list?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Linked List",
        "difficulty": "Medium"
    },
    {
        "question": "Which pointer is used to detect a cycle in a linked list using Floyd's algorithm?",
        "options": [
            "Two pointers moving at different speeds",
            "Only one pointer",
            "Three pointers",
            "A queue"
        ],
        "correct_answer": "Two pointers moving at different speeds",
        "category": "Linked List",
        "difficulty": "Hard"
    },
    {
        "question": "What is the time complexity of searching for a value in an unsorted singly linked list?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Linked List",
        "difficulty": "Easy"
    },

    # SEARCHING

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
        "question": "What is the main requirement for standard binary search?",
        "options": [
            "The data must be sorted",
            "The data must contain unique values",
            "The data must be reversed",
            "The data must be stored in a linked list"
        ],
        "correct_answer": "The data must be sorted",
        "category": "Searching",
        "difficulty": "Medium"
    },

    # SORTING

    {
        "question": "Which sorting algorithm uses the divide-and-conquer technique?",
        "options": ["Bubble Sort", "Selection Sort", "Merge Sort", "Insertion Sort"],
        "correct_answer": "Merge Sort",
        "category": "Sorting",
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
        "question": "What is the average-case time complexity of Quick Sort?",
        "options": ["O(n)", "O(n log n)", "O(n²)", "O(log n)"],
        "correct_answer": "O(n log n)",
        "category": "Sorting",
        "difficulty": "Medium"
    },
    {
        "question": "Which sorting algorithm has O(n log n) worst-case time complexity?",
        "options": ["Bubble Sort", "Selection Sort", "Merge Sort", "Insertion Sort"],
        "correct_answer": "Merge Sort",
        "category": "Sorting",
        "difficulty": "Hard"
    },

    # RECURSION

    {
        "question": "Which data structure is commonly used to implement recursion?",
        "options": ["Queue", "Stack", "Graph", "Array"],
        "correct_answer": "Stack",
        "category": "Recursion",
        "difficulty": "Medium"
    },
    {
        "question": "What is a base case in recursion?",
        "options": [
            "The condition that stops recursive calls",
            "The first recursive call",
            "The largest input",
            "A sorting operation"
        ],
        "correct_answer": "The condition that stops recursive calls",
        "category": "Recursion",
        "difficulty": "Easy"
    },
    {
        "question": "What is the time complexity of calculating factorial using a simple recursive function?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"],
        "correct_answer": "O(n)",
        "category": "Recursion",
        "difficulty": "Medium"
    },

    # TREES

    {
        "question": "Which traversal of a Binary Search Tree gives elements in sorted order?",
        "options": ["Preorder", "Postorder", "Inorder", "Level Order"],
        "correct_answer": "Inorder",
        "category": "Trees",
        "difficulty": "Medium"
    },
    {
        "question": "Which data structure is commonly used for level-order traversal of a tree?",
        "options": ["Stack", "Queue", "Heap", "Hash Table"],
        "correct_answer": "Queue",
        "category": "Trees",
        "difficulty": "Medium"
    },
    {
        "question": "What is the maximum number of children a node can have in a binary tree?",
        "options": ["1", "2", "3", "Unlimited"],
        "correct_answer": "2",
        "category": "Trees",
        "difficulty": "Easy"
    },

    # GRAPHS

    {
        "question": "Which data structure is used in Breadth-First Search (BFS)?",
        "options": ["Stack", "Queue", "Heap", "Linked List"],
        "correct_answer": "Queue",
        "category": "Graphs",
        "difficulty": "Medium"
    },
    {
        "question": "Which data structure is commonly used for iterative Depth-First Search?",
        "options": ["Queue", "Stack", "Priority Queue", "Array only"],
        "correct_answer": "Stack",
        "category": "Graphs",
        "difficulty": "Medium"
    },
    {
        "question": "What is the space complexity of storing an adjacency list representation of a graph?",
        "options": ["O(V)", "O(E)", "O(V + E)", "O(V²)"],
        "correct_answer": "O(V + E)",
        "category": "Graphs",
        "difficulty": "Hard"
    },

    # HASHING

    {
        "question": "What is the average-case lookup time of a hash table?",
        "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"],
        "correct_answer": "O(1)",
        "category": "Hashing",
        "difficulty": "Medium"
    },
    {
        "question": "What is a collision in hashing?",
        "options": [
            "Two keys map to the same hash location",
            "A key is deleted",
            "A table becomes empty",
            "A key is sorted"
        ],
        "correct_answer": "Two keys map to the same hash location",
        "category": "Hashing",
        "difficulty": "Easy"
    },

    # ALGORITHMS

    {
        "question": "Which algorithm finds the shortest paths from a source in a graph with non-negative edge weights?",
        "options": [
            "Dijkstra's Algorithm",
            "Bubble Sort",
            "Binary Search",
            "Depth-First Search"
        ],
        "correct_answer": "Dijkstra's Algorithm",
        "category": "Algorithms",
        "difficulty": "Hard"
    },
    {
        "question": "Which algorithmic technique solves a problem by dividing it into overlapping subproblems and storing their results?",
        "options": [
            "Greedy Method",
            "Dynamic Programming",
            "Linear Search",
            "Selection Sort"
        ],
        "correct_answer": "Dynamic Programming",
        "category": "Algorithms",
        "difficulty": "Hard"
    }
]


# --------------------------------------------------
# VALIDATE DSA QUESTION
# --------------------------------------------------

def validate_dsa_question(question):

    if not isinstance(question, dict):
        return False

    required_fields = [
        "question",
        "options",
        "correct_answer",
        "category",
        "difficulty"
    ]

    if not all(
        field in question
        for field in required_fields
    ):
        return False

    question_text = question["question"]
    options = question["options"]
    correct_answer = question["correct_answer"]
    category = question["category"]
    difficulty = question["difficulty"]

    if not isinstance(question_text, str):
        return False

    if not question_text.strip() or len(question_text) > 1000:
        return False

    if not isinstance(options, list):
        return False

    if not 2 <= len(options) <= 6:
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

    if not isinstance(correct_answer, str):
        return False

    if correct_answer not in options:
        return False

    if not isinstance(category, str) or not category.strip():
        return False

    if difficulty not in ALLOWED_DIFFICULTIES:
        return False

    return True


# --------------------------------------------------
# GET VALID QUESTIONS
# --------------------------------------------------

def get_valid_dsa_questions():

    valid_questions = []

    for question in DSA_QUESTIONS:

        if validate_dsa_question(question):

            valid_questions.append({
                "question": question["question"],
                "options": list(question["options"]),
                "correct_answer": question["correct_answer"],
                "category": question["category"],
                "difficulty": question["difficulty"]
            })

    return valid_questions


# --------------------------------------------------
# GENERATE RANDOM DSA ASSESSMENT
# --------------------------------------------------

def generate_dsa_test(number_of_questions=TOTAL_QUESTIONS):

    if (
        isinstance(number_of_questions, bool)
        or not isinstance(number_of_questions, int)
        or number_of_questions <= 0
        or number_of_questions > 100
    ):
        raise ValueError(
            "Number of questions must be between 1 and 100."
        )

    valid_questions = get_valid_dsa_questions()

    if len(valid_questions) < number_of_questions:
        raise ValueError(
            f"Only {len(valid_questions)} valid questions are available."
        )

    # Balanced difficulty distribution where possible.

    easy = [
        q for q in valid_questions
        if q["difficulty"] == "Easy"
    ]

    medium = [
        q for q in valid_questions
        if q["difficulty"] == "Medium"
    ]

    hard = [
        q for q in valid_questions
        if q["difficulty"] == "Hard"
    ]

    selected_questions = []

    easy_count = min(
        len(easy),
        number_of_questions // 3
    )

    hard_count = min(
        len(hard),
        number_of_questions // 3
    )

    medium_count = min(
        len(medium),
        number_of_questions - easy_count - hard_count
    )

    selected_questions.extend(
        random.sample(easy, easy_count)
    )

    selected_questions.extend(
        random.sample(medium, medium_count)
    )

    selected_questions.extend(
        random.sample(hard, hard_count)
    )

    # Fill remaining slots from unused questions.

    selected_ids = {
        id(question)
        for question in selected_questions
    }

    remaining = [
        question
        for question in valid_questions
        if id(question) not in selected_ids
    ]

    required = number_of_questions - len(selected_questions)

    if required > 0:

        selected_questions.extend(
            random.sample(remaining, required)
        )

    random.shuffle(selected_questions)

    test = []

    for question in selected_questions:

        options = list(question["options"])

        random.shuffle(options)

        test.append({
            "question": question["question"],
            "options": options,
            "correct_answer": question["correct_answer"],
            "category": question["category"],
            "difficulty": question["difficulty"]
        })

    return test


# --------------------------------------------------
# EVALUATE CANDIDATE'S DSA ANSWERS
# --------------------------------------------------

def evaluate_dsa_test(test, candidate_answers):

    if not isinstance(test, list):
        raise ValueError("Invalid assessment.")

    if not isinstance(candidate_answers, dict):
        raise ValueError("Invalid candidate answers.")

    if len(test) > 100:
        raise ValueError("Assessment contains too many questions.")

    if not test:
        raise ValueError("Assessment contains no questions.")

    if not all(
        validate_dsa_question(question)
        for question in test
    ):
        raise ValueError("Invalid question found in assessment.")

    if len(candidate_answers) > len(test):
        raise ValueError("Too many submitted answers.")

    total_questions = len(test)

    correct_answers = 0
    incorrect_answers = 0
    unanswered = 0

    difficulty_scores = {
        "Easy": {"total": 0, "correct": 0},
        "Medium": {"total": 0, "correct": 0},
        "Hard": {"total": 0, "correct": 0}
    }

    category_scores = {}

    for index, question in enumerate(test):

        difficulty = question["difficulty"]
        category = question["category"]

        difficulty_scores[difficulty]["total"] += 1

        if category not in category_scores:

            category_scores[category] = {
                "total": 0,
                "correct": 0
            }

        category_scores[category]["total"] += 1

        selected_answer = candidate_answers.get(index)

        if selected_answer is None or selected_answer == "":

            unanswered += 1

            continue

        if (
            not isinstance(selected_answer, str)
            or selected_answer not in question["options"]
        ):
            raise ValueError(
                f"Invalid answer submitted for question {index + 1}."
            )

        if selected_answer == question["correct_answer"]:

            correct_answers += 1

            difficulty_scores[difficulty]["correct"] += 1

            category_scores[category]["correct"] += 1

        else:

            incorrect_answers += 1

    percentage = round(
        correct_answers / total_questions * 100,
        2
    )

    return {
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "incorrect_answers": incorrect_answers,
        "unanswered": unanswered,
        "percentage": percentage,
        "difficulty_scores": difficulty_scores,
        "category_scores": category_scores
    }
