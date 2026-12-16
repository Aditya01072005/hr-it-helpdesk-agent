import re

from app.guardrails.input_guard import EMPLOYEE_ID

PII = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
    r"\b[a-z]{5}\d{4}[a-z]\b|"
    r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)|"
    r"(?<!\d)(?:(?:\+?91|\+1)[ .-]?)?(?:\d{5}[ .-]?\d{5}|\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4})(?!\d)|"
    r"\bemployee (?:id|number)\s*[:#-]?\s*\d+\b",
    re.I,
)
SENSITIVE = re.compile(
    r"traceback|file .+?, line \d+|postgres(?:ql)?://|://[^/\s]+:[^/\s]+@|"
    r"(?:password|secret|token|api[_ -]?key|database_url)\s*[:=]",
    re.I,
)


def sanitize(answer: str) -> str:
    if not isinstance(answer, str) or not answer.strip() or SENSITIVE.search(answer):
        raise ValueError("Unsafe response")

    cleaned = PII.sub("[REDACTED]", answer)

    def redact_employee_id(match):
        prefix = cleaned[:match.start()]

        if (
            re.search(r"\bThinkPad\s+$", prefix, re.I)
            and match.group().upper() == "E14"
        ):
            return match.group()

        return "[REDACTED]"

    return EMPLOYEE_ID.sub(redact_employee_id, cleaned)
