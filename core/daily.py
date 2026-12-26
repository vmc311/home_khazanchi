"""The evening line: one fact about today. No model, no advice, no cost."""
from datetime import date

import pandas as pd

from core.ledger import rupees
from core.speech import count, tamil_number

EVENING = 18                   # the hour when the line appears


def line(expenses: pd.DataFrame, quiet: set[str], today: date) -> tuple[str, str]:
    """Text for the screen, and Tamil for the voice."""
    rows = expenses[expenses.spent_on == today.isoformat()]
    if rows.empty:
        if today.isoformat() in quiet:
            return "No spend today.", "இன்று செலவு எதுவும் இல்லை."
        return ("Nothing logged today. One sentence is enough.",
                "இன்று எதுவும் பதிவு ஆகவில்லை. ஒரு வரி சொன்னால் போதும்.")
    total, n = rows.amount.sum(), len(rows)
    text = f"Today: {rupees(total)} in {n} {'expense' if n == 1 else 'expenses'}."
    tamil = f"இன்று {count(n)} செலவு. மொத்தம் {tamil_number(round(total))} ரூபாய்."
    if n > 1:
        top = rows.sort_values("amount").iloc[-1]
        text += f" The largest was {top.merchant or top.category}, {rupees(top.amount)}."
    return text, tamil
