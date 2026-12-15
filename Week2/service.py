def determine_approval(expense):
    if not expense.get("employee"):
        return "INVALID"

    amount = float(expense["amount"])
    if amount <= 5000:
        return "AUTO_APPROVE"
    if amount <= 50000:
        return "MANAGER_REVIEW"
    return "FINANCE_REVIEW"


def with_approval(expense):
    approved = expense.copy()
    approved["approval"] = determine_approval(expense)
    return approved


def summarize(expenses):
    by_approval = {
        "AUTO_APPROVE": 0,
        "MANAGER_REVIEW": 0,
        "FINANCE_REVIEW": 0,
        "INVALID": 0,
    }
    by_category = {}
    total_amount = 0.0

    for expense in expenses:
        approval = determine_approval(expense)
        by_approval[approval] += 1

        amount = float(expense["amount"])
        total_amount += amount
        category = expense["category"]
        by_category[category] = by_category.get(category, 0.0) + amount

    return {
        "total_claims": len(expenses),
        "total_amount": round(total_amount, 2),
        "by_approval": by_approval,
        "by_category": by_category,
    }