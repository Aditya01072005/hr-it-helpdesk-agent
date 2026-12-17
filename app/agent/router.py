import re

from app.guardrails.input_guard import EMPLOYEE_ID

# Personal requests must match a complete self-service question.
PREFIX = (
    r"(?:(?:can|could|would) you )?(?:please )?"
    r"(?:(?:what|which|when)(?: is|'s| are| was)|show me|tell me|"
    r"give me|check|list|show|tell me about)? ?"
)
LEAVE = r"(?:(?:annual|sick|casual|paid) )?leaves?(?: days?)?"
DEVICE = r"(?:it )?(?:assets?|devices?|laptops?|equipment|hardware|monitors?|phones?)"
PERSONAL_RULES = {
    "designation": r"my (?:designation|job title|position|role|job role)",
    "department": (
        r"my department|(?:what|which) department "
        r"(?:am i (?:in|part of)|do i (?:work in|belong to))"
    ),
    "joining_date": (
        r"my (?:joining date|date of joining|start date|hire date)|"
        r"when did i (?:join|start)(?: (?:at )?(?:the company|novatech(?: solutions)?|work))?"
    ),
    "leave": (
        rf"my (?:remaining |available |current )?{LEAVE}(?: balance| left| remaining| available)|"
        rf"my (?:remaining|available) {LEAVE}|"
        rf"how (?:many|much) (?:remaining )?(?:{LEAVE}|days of {LEAVE}) "
        rf"(?:do i (?:still )?have|does self have)"
        rf"(?: left| remaining| available)?|"
        rf"how (?:many|much) {LEAVE} (?:are|is) (?:left|remaining|available) (?:for me|in my account)|"
        rf"(?:the )?{LEAVE} balance (?:for me|of self)|"
        rf"how (?:many|much) {LEAVE} (?:are|is) (?:left|remaining|available)"
    ),
    "assets": (
        rf"my (?:assigned |company )?{DEVICE}(?: model)?|"
        rf"(?:(?:what|which) )?{DEVICE} (?:(?:is|are|was|were|has been|have been) )?"
        rf"(?:assigned|issued) to me|(?:what|which) {DEVICE} "
        rf"(?:do i have|am i assigned|have i been assigned)"
    ),
}
POLICY_TOPIC = (
    r"annual leaves?|sick leaves?|casual leaves?|maternity leaves?|paternity leaves?|"
    r"paid leaves?|leave days?|attendance|benefits|travel|reimbursements?|"
    r"work from home|wfh|remote work|vpn|passwords?|software|hardware|"
    r"security incidents?|phishing|laptop replacement"
)
POLICY_RULES = (
    # Extended HR and IT policy routing
    r"(?:work from home|wfh|remote work)(?: policy)?"
    r"(?:,? (?:including|and|with|covering) "
    r"(?:the )?(?:core )?working hours)?",

    r"(?:core )?working hours(?: for remote employees)?",

    r"how many days (?:can|may) (?:i|we) work from home"
    r"(?: per week)?",

    r"(?:internet|travel|medical|course|training) "
    r"reimbursement(?: policy| amount| limit)?",

    r"how much (?:internet|travel|medical|course|training) "
    r"reimbursement (?:can|may) (?:i|we|employees) claim"
    r"(?: per month| per year)?",

    r"how (?:do|can) (?:i|we) claim "
    r"(?:internet|travel|medical|course|training) reimbursement",

    r"(?:health insurance|medical insurance|learning allowance)"
    r"(?: coverage| policy| amount| limit)?",

    r"(?:annual|sick|casual) leave "
    r"(?:carry forward|approval|eligibility|notice period)",

    r"(?:password reset|account lockout|vpn access|"
    r"software installation|hardware replacement|"
    r"incident reporting)(?: policy| process| procedure| requirements)?",

    rf"(?:{POLICY_TOPIC})",
    rf"(?:{POLICY_TOPIC}|leaves?|laptops?|hr|it) "
    r"(?:policy|policies|rules|entitlement|approval|allowance|requirements|procedure)",
    rf"(?:policy|rules|requirements) (?:for|on) (?:{POLICY_TOPIC}|leave)",
    rf"how (?:many|much) (?:{LEAVE}|days of {LEAVE}) "
    r"(?:(?:are|is) allowed|do (?:i|employees|we) get|am i (?:allowed|entitled to)|"
    r"can (?:i|employees|we) take)(?: per year| annually| each year)?",
    rf"(?:(?:how|when|where|how often) )?(?:can|do|should|must|may) (?:i|we|employees) "
    rf"(?:(?:apply for|request|take|carry forward) {LEAVE}|"
    r"(?:replace|upgrade|return) (?:my |a |my company )?laptop|"
    r"(?:reset|change|recover) (?:my |a )?(?:forgotten )?password|"
    r"work from home|work remotely|(?:connect to|use|access) (?:the )?vpn|"
    r"install software|report (?:a )?(?:security incident|phishing))",
)


CREATE = re.compile(
    r"(?:(?:can|could|would) you )?(?:please )?(?:create|open|raise|file|submit) "
    r"(?:(?:a|an) )?(?:(HR|IT) )?(?:support )?ticket"
    r"(?:\s*[:\-]\s*| (?:for|about|regarding) )(.+)", re.I
)
STATUS = re.compile(
    r"(?:please )?(?:(?:what is|what's|check|show|track) )?"
    r"(?:(?:the |my )?status (?:of |for )?)?(?:my )?ticket "
    r"(?:(?:status|id|number) )?#?([1-9][0-9]{0,9})(?: status)?[?!.]*", re.I
)


def ticket_details(question: str) -> tuple[str, str] | None:
    match = CREATE.fullmatch(question)
    if not match:
        return None
    category, details = match.groups()
    if not category:
        hr = re.search(r"\b(hr|payroll|salary|leave|benefits|payslip)\b", details, re.I)
        it = re.search(r"\b(vpn|laptop|wifi|wi-fi|printer|software|email|monitor)\b", details, re.I)
        if bool(hr) == bool(it):
            return None
        category = "HR" if hr else "IT"
    return category.upper(), details


def route_question(question: str) -> tuple[str, str]:
    status = STATUS.fullmatch(question)
    if status and int(status[1]) <= 2147483647:
        return "ticket", status[1]
    if ticket_details(question):
        return "ticket", "create"
    text = question.lower().strip().rstrip("?.!")
    text = re.sub(r"^\d+[.)]\s+", "", text)
    personal = EMPLOYEE_ID.sub("self", text).replace("self's", "my")
    personal = personal.replace("for self", "for me").replace("to self", "to me")
    for field, pattern in PERSONAL_RULES.items():
        if re.fullmatch(PREFIX + rf"(?:{pattern})", personal):
            return "mcp", field

    # Never forward identifiers or unresolved record lookups to RAG.
    if EMPLOYEE_ID.search(text):
        return "refusal", ""
    topic = re.sub(
        r"^(?:(?:what is|what are|what's|explain|tell me about|describe) )?"
        r"(?:(?:the|our) )?(?:company )?", "", text
    )
    if any(re.fullmatch(rule, topic) for rule in POLICY_RULES):
        return "rag", ""
    return "refusal", ""
