"""
Interactive DSA Coding Sandbox Module.
Provides curated algorithmic challenges with automated test-case evaluation.
"""
import sys
import io
import time
import traceback

CODING_PROBLEMS = [
    {
        "id": "two_sum",
        "title": "Two Sum (Array Hash Map)",
        "difficulty": "Easy",
        "badge": "success",
        "category": "Arrays & Hashing",
        "description": "Given a list of integers `nums` and an integer `target`, return the indices of the two numbers such that they add up to `target`. Each input has exactly one solution.",
        "starter_code": """def two_sum(nums, target):
    # Complete this function
    seen = {}
    for i, num in enumerate(nums):
        diff = target - num
        if diff in seen:
            return [seen[diff], i]
        seen[num] = i
    return []
""",
        "test_cases": [
            {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
            {"args": [[3, 2, 4], 6], "expected": [1, 2]},
            {"args": [[3, 3], 6], "expected": [0, 1]}
        ]
    },
    {
        "id": "binary_search",
        "title": "Binary Search (Divide & Conquer)",
        "difficulty": "Easy",
        "badge": "success",
        "category": "Searching Algorithms",
        "description": "Given a sorted ascending integer array `nums` and a `target`, write a function to search `target` in `nums`. If `target` exists, return its index, otherwise return -1. Time complexity must be O(log n).",
        "starter_code": """def binary_search(nums, target):
    # Complete this function
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1
""",
        "test_cases": [
            {"args": [[-1, 0, 3, 5, 9, 12], 9], "expected": 4},
            {"args": [[-1, 0, 3, 5, 9, 12], 2], "expected": -1},
            {"args": [[5], 5], "expected": 0}
        ]
    },
    {
        "id": "valid_parentheses",
        "title": "Valid Parentheses (Stack Mechanics)",
        "difficulty": "Medium",
        "badge": "warning",
        "category": "Data Structures - Stack",
        "description": "Given a string `s` containing '(', ')', '{', '}', '[' and ']', determine if the input string is valid. Brackets must close in the correct order.",
        "starter_code": """def is_valid_parentheses(s):
    # Complete this function
    stack = []
    mapping = {')': '(', '}': '{', ']': '['}
    for char in s:
        if char in mapping:
            top = stack.pop() if stack else '#'
            if mapping[char] != top:
                return False
        else:
            stack.append(char)
    return not stack
""",
        "test_cases": [
            {"args": ["()"], "expected": True},
            {"args": ["()[]{}"], "expected": True},
            {"args": ["(]"], "expected": False},
            {"args": ["([)]"], "expected": False}
        ]
    },
    {
        "id": "max_subarray",
        "title": "Maximum Subarray (Kadane's Algorithm)",
        "difficulty": "Medium",
        "badge": "warning",
        "category": "Dynamic Programming",
        "description": "Given an integer array `nums`, find the subarray with the largest sum, and return its sum.",
        "starter_code": """def max_sub_array(nums):
    # Complete this function
    max_sum = current_sum = nums[0]
    for x in nums[1:]:
        current_sum = max(x, current_sum + x)
        max_sum = max(max_sum, current_sum)
    return max_sum
""",
        "test_cases": [
            {"args": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6},
            {"args": [[1]], "expected": 1},
            {"args": [[5, 4, -1, 7, 8]], "expected": 23}
        ]
    }
]

def get_coding_problems():
    return [
        {
            "id": p["id"],
            "title": p["title"],
            "difficulty": p["difficulty"],
            "badge": p["badge"],
            "category": p["category"],
            "description": p["description"],
            "starter_code": p["starter_code"],
            "test_case_count": len(p["test_cases"])
        }
        for p in CODING_PROBLEMS
    ]

def run_code_against_tests(problem_id, user_code):
    problem = next((p for p in CODING_PROBLEMS if p["id"] == problem_id), None)
    if not problem:
        return {"status": "error", "message": f"Problem '{problem_id}' not found."}
        
    # Execute code in safe scope
    local_scope = {}
    stdout_buf = io.StringIO()
    old_stdout = sys.stdout
    
    t0 = time.time()
    try:
        sys.stdout = stdout_buf
        exec(user_code, {}, local_scope)
    except Exception as e:
        sys.stdout = old_stdout
        return {
            "status": "syntax_error",
            "message": f"Compilation Error: {str(e)}",
            "traceback": traceback.format_exc()
        }
    finally:
        sys.stdout = old_stdout

    # Locate target function
    target_fn = None
    for name, val in local_scope.items():
        if callable(val) and not name.startswith("__"):
            target_fn = val
            break
            
    if not target_fn:
        return {
            "status": "error",
            "message": "No callable function found. Please define your function properly."
        }

    # Evaluate test cases
    results = []
    all_passed = True
    for idx, tc in enumerate(problem["test_cases"]):
        try:
            actual = target_fn(*tc["args"])
            passed = (actual == tc["expected"])
            if not passed:
                all_passed = False
            results.append({
                "test_num": idx + 1,
                "input": str(tc["args"]),
                "expected": str(tc["expected"]),
                "actual": str(actual),
                "passed": passed
            })
        except Exception as e:
            all_passed = False
            results.append({
                "test_num": idx + 1,
                "input": str(tc["args"]),
                "expected": str(tc["expected"]),
                "actual": f"Runtime Exception: {str(e)}",
                "passed": False
            })

    exec_time = round((time.time() - t0) * 1000, 2)
    return {
        "status": "success",
        "all_passed": all_passed,
        "passed_count": sum(1 for r in results if r["passed"]),
        "total_count": len(results),
        "execution_time_ms": exec_time,
        "stdout": stdout_buf.getvalue(),
        "test_results": results
    }
