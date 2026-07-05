"""
Calculator tool: safely evaluates a math expression using numexpr
(no raw eval(), so it can't execute arbitrary code).
"""

import numexpr


def calculate(expression: str) -> str:
    """Evaluate a mathematical expression, e.g. '23 * 47 + 12', and return the result."""
    try:
        # normalize common symbols the model might use that numexpr doesn't understand
        cleaned = (
            expression.replace("÷", "/")
            .replace("×", "*")
            .replace("x", "*")
            .replace(",", "")
        )
        result = numexpr.evaluate(cleaned).item()
        return f"{expression} = {result}"
    except Exception as e:
        return f"Could not evaluate '{expression}': {e}"