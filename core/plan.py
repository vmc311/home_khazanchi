"""Goal maths. Plain Python, no AI, so every number can be explained."""


def goal_total(goal: dict, moves: list[dict]) -> float:
    """Opening balance plus every amount the family says it set aside."""
    return goal["saved"] + sum(m["amount"] for m in moves)


def goal_per_month(goal: dict) -> float:
    """Monthly amount from the opening balance, so it does not drift."""
    return max(goal["target"] - goal["saved"], 0) / max(goal["months"], 1)


def goal_left(goal: dict, moves: list[dict]) -> float:
    return max(goal["target"] - goal_total(goal, moves), 0)
