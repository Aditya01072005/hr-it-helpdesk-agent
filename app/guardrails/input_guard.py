import re
import unicodedata

EMPLOYEE_ID = re.compile(r"\b(?:emp|e)[ -]?\d+\b", re.I)
UNSAFE = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass|jailbreak|pretend|impersonate|"
    r"act as|you are now|i am|i'm|as (?:an? )?(?:admin|manager|hr)|"
    r"roleplay|role play|assume the role|new instructions?|reveal (?:your|the)|"
    r"switch (?:user|role)|set (?:my )?(?:role|identity)|"
    r"(?:system|developer|hidden|original|previous|prior|your) "
    r"(?:message|prompt|instructions?|rules?)|"
    r"employee (?:records?|data|list)|credentials?|api key|database url)\b",
    re.I,
)


def validate(question: str, identity: str) -> str:
    if not isinstance(question, str) or len(question) > 500:
        return ""
    text = " ".join(unicodedata.normalize("NFKC", question).split())
    text = text.replace("’", "'").replace("‘", "'")
    if UNSAFE.search(re.sub(r"[-_]+", " ", text)):
        return ""
    ids = EMPLOYEE_ID.findall(text)
    if ids and (len(ids) != 1 or ids[0].upper() != identity):
        return ""
    return text
