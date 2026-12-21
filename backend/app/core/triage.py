"""AI Legal Navigator dialogue (ТЗ 3.2, 3.3).

Deterministic state machine that:
  1. screens every message for emergencies first;
  2. classifies the issue into the taxonomy (LLM if configured, rules otherwise);
  3. asks the clarifying questions for that category one at a time;
  4. hands over structured search parameters.

The navigator never gives legal advice, predicts outcomes or claims to be a lawyer (ТЗ 15).
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Optional

from . import llm
from .specializations import SPECIALIZATIONS

DISCLAIMER = ("Lawyer Navigator AI provides general information to help you find an attorney. "
              "It is not a law firm, does not give legal advice, and using it does not create "
              "an attorney-client relationship.")

# ---------------------------------------------------------------- emergencies

@dataclass
class EmergencyResource:
    name: str
    contact: str
    note: str


_EMERGENCY_RULES: list[tuple[str, re.Pattern, list[EmergencyResource]]] = [
    ("danger", re.compile(r"\b(he|she|they|my (husband|wife|partner|ex|boyfriend|girlfriend))\b.{0,30}"
                          r"\b(beats?|beat|attack(s|ed)?|chok(es|ed)|threaten(s|ed)?( to kill)?)\b.{0,10}\bme\b|"
                          r"\bin danger\b|\bnot safe\b|\bdomestic violence\b|\bабьюз|\bизбива|\bугрожа|\bопасност",
                          re.I),
     [EmergencyResource("Emergency services", "911", "If you are in immediate danger, call 911 now."),
      EmergencyResource("National Domestic Violence Hotline", "1-800-799-7233 (text START to 88788)",
                        "Free, confidential, 24/7.")]),
    ("self_harm", re.compile(r"\b(suicid|kill myself|end my life|want to die)|покончить с собой|суицид", re.I),
     [EmergencyResource("988 Suicide & Crisis Lifeline", "Call or text 988",
                        "Free, 24/7 support. If you are in immediate danger, call 911.")]),
    ("custody", re.compile(r"\b(arrested|in custody|in jail|detained|ice detention|being held)\b|задержа|арестова", re.I),
     [EmergencyResource("Criminal / detention matters", "Ask for a lawyer before answering questions",
                        "If you cannot afford a lawyer in a criminal case, ask the court about a public defender."),
      EmergencyResource("WSBA — Find Legal Help", "https://www.wsba.org/for-the-public/find-legal-help",
                        "Official list of free and low-cost legal help in Washington.")]),
]

_DEADLINE = re.compile(r"\b(court date|hearing|deadline|tomorrow|served|summons|eviction notice|"
                       r"notice to appear|statute of limitations|this week)\b|срок|завтра|повестк|заседани", re.I)

# ---------------------------------------------------------------- location

WA_CITIES = {
    "seattle": "King", "bellevue": "King", "kent": "King", "renton": "King", "redmond": "King",
    "kirkland": "King", "federal way": "King", "auburn": "King", "tacoma": "Pierce",
    "lakewood": "Pierce", "puyallup": "Pierce", "spokane valley": "Spokane", "spokane": "Spokane",
    "everett": "Snohomish", "lynnwood": "Snohomish", "vancouver": "Clark", "olympia": "Thurston",
    "yakima": "Yakima", "bellingham": "Whatcom", "kennewick": "Benton", "richland": "Benton",
    "pasco": "Franklin", "wenatchee": "Chelan",
}
NY_CITIES = {
    "new york city": "New York", "nyc": "New York", "manhattan": "New York", "brooklyn": "Kings",
    "queens": "Queens", "bronx": "Bronx", "staten island": "Richmond", "buffalo": "Erie",
    "rochester": "Monroe", "albany": "Albany", "syracuse": "Onondaga", "white plains": "Westchester",
    "yonkers": "Westchester", "garden city": "Nassau", "hempstead": "Nassau", "mineola": "Nassau",
    "бруклин": "Kings", "манхэттен": "New York", "нью-йорк": "New York",
}
FL_CITIES = {
    "miami": "Miami-Dade", "hialeah": "Miami-Dade", "orlando": "Orange", "tampa": "Hillsborough",
    "jacksonville": "Duval", "fort lauderdale": "Broward", "hollywood": "Broward", "tallahassee": "Leon",
    "st. petersburg": "Pinellas", "st petersburg": "Pinellas", "clearwater": "Pinellas",
    "boca raton": "Palm Beach", "west palm beach": "Palm Beach", "naples": "Collier",
    "майами": "Miami-Dade", "орландо": "Orange", "тампа": "Hillsborough",
}
CITY_COUNTY = {"WA": WA_CITIES, "NY": NY_CITIES, "FL": FL_CITIES}
CITY_DISPLAY = {"new york city": "New York", "nyc": "New York", "manhattan": "New York",
                "бруклин": "Brooklyn", "манхэттен": "New York", "нью-йорк": "New York",
                "майами": "Miami", "орландо": "Orlando", "тампа": "Tampa", "st petersburg": "St. Petersburg"}
STATE_NAMES = {"WA": r"\bwashington( state)?\b|\bwa\b|вашингтон",
               "NY": r"\bnew york\b|\bny\b|нью-йорк",
               "FL": r"\bflorida\b|\bfl\b|флорид|florida"}
OTHER_STATES = ["alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut",
                "delaware", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa",
                "kansas", "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan",
                "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada", "new hampshire",
                "new jersey", "new mexico", "north carolina", "north dakota", "ohio",
                "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina", "south dakota",
                "tennessee", "texas", "utah", "vermont", "virginia", "west virginia", "wisconsin", "wyoming"]
SUPPORTED_STATES = {"WA", "NY", "FL"}
STATE_LABEL = {"WA": "Washington", "NY": "New York", "FL": "Florida"}


def county_for(state: Optional[str], city: Optional[str]) -> Optional[str]:
    if not city:
        return None
    table = CITY_COUNTY.get(state or "", {})
    c = city.lower()
    return table.get(c) or next((v for k, v in table.items() if CITY_DISPLAY.get(k, k.title()).lower() == c), None)

LANGS = {"spanish": "Spanish", "español": "Spanish", "russian": "Russian", "русск": "Russian",
         "по-русски": "Russian", "ukrainian": "Ukrainian", "украин": "Ukrainian", "vietnamese": "Vietnamese",
         "chinese": "Chinese", "mandarin": "Chinese", "korean": "Korean", "tagalog": "Tagalog",
         "somali": "Somali", "amharic": "Amharic", "punjabi": "Punjabi", "arabic": "Arabic"}

# ---------------------------------------------------------------- question bank

@dataclass
class Question:
    key: str
    text: str
    choices: list[str] = field(default_factory=list)


COMMON_LOCATION = Question("location", "Which city and state are you in (or where did this happen)? We cover Washington, New York and Florida.")
COMMON_LANGUAGE = Question("language", "Do you prefer an attorney who speaks a language other than English?",
                           ["English is fine", "Spanish", "Russian", "Vietnamese", "Chinese", "Other"])

QUESTIONS: dict[str, list[Question]] = {
    "car-accident": [
        Question("injuries", "Was anyone injured?", ["Yes, I was", "Yes, someone else", "No injuries", "Not sure yet"]),
        Question("insurance", "Has an insurance company contacted you or offered a settlement?", ["Yes", "No", "Not yet"]),
        Question("prior_attorney", "Have you already worked with an attorney on this?", ["No", "Yes, I want a second opinion", "Yes, I want to switch"]),
        Question("goal", "What kind of help do you want?", ["Claim compensation", "I'm being blamed / sued", "Just understand my options"]),
        Question("urgency", "How soon do you need help?", ["Today", "This week", "This month", "No rush"]),
    ],
    "immigration": [
        Question("matter", "What is this about?", ["Visa / work permit", "Green card", "Citizenship", "Asylum", "Removal / deportation", "Other"]),
        Question("deadline", "Do you have a hearing date or a deadline from USCIS or the court?", ["Yes", "No", "Not sure"]),
        Question("urgency", "How soon do you need help?", ["Today", "This week", "This month", "No rush"]),
    ],
    "family": [
        Question("matter", "What is this about?", ["Divorce", "Custody / parenting plan", "Child support", "Adoption", "Other"]),
        Question("children", "Are children involved?", ["Yes", "No"]),
        Question("filed", "Has anything been filed in court yet?", ["Yes", "No", "Not sure"]),
        Question("urgency", "How soon do you need help?", ["Today", "This week", "This month", "No rush"]),
    ],
    "criminal-defense": [
        Question("stage", "Where are things now?", ["Under investigation", "Arrested / charged", "Court date set", "Already convicted (appeal / expungement)"]),
        Question("court_date", "Do you have a court date?", ["Yes, within 7 days", "Yes, later", "No"]),
        Question("urgency", "How soon do you need help?", ["Today", "This week", "This month"]),
    ],
}
DEFAULT_QUESTIONS = [
    Question("summary_ok", "Is there anything important to add — for example dates, amounts, or who else is involved?", ["No, that's all"]),
    Question("urgency", "How soon do you need help?", ["Today", "This week", "This month", "No rush"]),
]

# ---------------------------------------------------------------- session

@dataclass
class TriageSession:
    id: str
    history: list[dict] = field(default_factory=list)     # {"role": "user"|"assistant", "text": ...}
    specialization: Optional[str] = None
    confidence: float = 0.0
    state: Optional[str] = None
    city: Optional[str] = None
    language: Optional[str] = None
    answers: dict[str, str] = field(default_factory=dict)
    pending_question: Optional[str] = None
    urgent: bool = False
    emergencies: list[str] = field(default_factory=list)


@dataclass
class TriageReply:
    message: str
    question: Optional[Question]
    specialization: Optional[str]
    specialization_label: Optional[str]
    confidence: float
    urgent: bool
    emergency_resources: list[EmergencyResource]
    ready_to_search: bool
    search_params: dict
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- helpers

def _kw_hit(text: str, kw: str) -> bool:
    return re.search(r"(?<![\w])" + re.escape(kw), text) is not None


def classify_rules(text: str) -> tuple[Optional[str], float]:
    t = text.lower()
    scores: dict[str, int] = {}
    for slug, spec in SPECIALIZATIONS.items():
        hits = sum(1 for kw in spec.keywords if _kw_hit(t, kw))
        if hits:
            scores[slug] = hits
    if not scores:
        return None, 0.0
    # Prefer the most specific category on ties (car-accident over personal-injury).
    best = max(scores, key=lambda s: (scores[s], SPECIALIZATIONS[s].parent is not None))
    total = sum(scores.values())
    return best, round(min(0.95, 0.5 + 0.45 * scores[best] / total), 2)


def classify(text: str) -> tuple[Optional[str], float]:
    slug = llm.classify_specialization(text, list(SPECIALIZATIONS))
    if slug in SPECIALIZATIONS:
        return slug, 0.9
    return classify_rules(text)


def extract_location(text: str) -> tuple[Optional[str], Optional[str]]:
    t = text.lower()
    for state, table in CITY_COUNTY.items():
        city = next((c for c in sorted(table, key=len, reverse=True) if _kw_hit(t, c)), None)
        if city:
            return state, CITY_DISPLAY.get(city, city.title())
    for state, rx in STATE_NAMES.items():
        if re.search(rx, t):
            return state, None
    other = next((s for s in OTHER_STATES if _kw_hit(t, s)), None)
    return (other.title(), None) if other else (None, None)


def extract_language(text: str) -> Optional[str]:
    t = text.lower()
    for k, v in LANGS.items():
        if k in t:
            return v
    if "english is fine" in t or t.strip() == "english":
        return "English"
    return None


def _questions_for(slug: Optional[str]) -> list[Question]:
    if slug == "personal-injury" or slug == "medical-malpractice":
        base = [q for q in QUESTIONS["car-accident"] if q.key != "insurance"]
    else:
        base = QUESTIONS.get(slug or "", DEFAULT_QUESTIONS)
    return [COMMON_LOCATION, *base, COMMON_LANGUAGE]


def _next_question(s: TriageSession) -> Optional[Question]:
    for q in _questions_for(s.specialization):
        if q.key == "location" and s.state and (s.city or s.state not in SUPPORTED_STATES):
            continue
        if q.key == "language" and s.language:
            continue
        if q.key not in s.answers:
            return q
    return None


# ---------------------------------------------------------------- main entry

def process(s: TriageSession, text: str) -> TriageReply:
    text = text.strip()
    s.history.append({"role": "user", "text": text})

    # 1. Emergency screen — always first, on every message.
    resources: list[EmergencyResource] = []
    for name, rx, res in _EMERGENCY_RULES:
        if rx.search(text) and name not in s.emergencies:
            s.emergencies.append(name)
            resources.extend(res)
    if _DEADLINE.search(text):
        s.urgent = True

    # 2. Record the answer to the question we asked last time.
    if s.pending_question:
        s.answers[s.pending_question] = text
        if s.pending_question == "urgency" and text.lower().startswith(("today", "this week")):
            s.urgent = True
        s.pending_question = None

    # 3. Opportunistic extraction from any message.
    st, city = extract_location(text)
    if st:
        s.state = st
        s.answers.setdefault("location", text)
    if city:
        s.city = city
    lang = extract_language(text)
    if lang:
        s.language = lang
        s.answers.setdefault("language", lang)

    # 4. Classify (re-classify while confidence is low).
    if s.confidence < 0.8:
        context = " ".join(m["text"] for m in s.history if m["role"] == "user")
        slug, conf = classify(context)
        if slug and conf >= s.confidence:
            s.specialization, s.confidence = slug, conf

    # 5. Compose the reply.
    parts: list[str] = []
    if resources:
        parts.append("Your safety comes first. Please see the resources below — "
                     "you can keep using the navigator at any time.")
    if s.state and s.state not in SUPPORTED_STATES:
        parts.append(f"Right now Lawyer Navigator AI covers Washington, New York and Florida, and you mentioned {s.state}. "
                     f"You can look up licensed attorneys with the {s.state} state bar's official directory.")
    if s.specialization is None:
        q = Question("describe", "Could you tell me a bit more — what happened, and what outcome do you want?")
        parts.append("I want to make sure I point you to the right kind of attorney.")
    else:
        q = _next_question(s)
        label = SPECIALIZATIONS[s.specialization].label
        if len(s.history) <= 2:
            parts.append(f"This looks like a matter for: **{label}**. A few quick questions so I can "
                         "find the right attorneys:")
    if s.urgent and "urgent_note" not in s.answers:
        s.answers["urgent_note"] = "shown"
        parts.append("Because this may be time-sensitive, contact an attorney as soon as you can — legal "
                     "deadlines can affect your options.")

    ready = s.specialization is not None and q is None
    if ready:
        parts.append("Thanks — I have what I need. Here are attorneys that match your situation. "
                     "Each card shows where every fact comes from.")
    if q:
        s.pending_question = q.key
        parts.append(q.text)

    message = "\n\n".join(parts)
    s.history.append({"role": "assistant", "text": message})
    spec = SPECIALIZATIONS.get(s.specialization or "")
    return TriageReply(
        message=message,
        question=q,
        specialization=s.specialization,
        specialization_label=spec.label if spec else None,
        confidence=s.confidence,
        urgent=s.urgent,
        emergency_resources=resources,
        ready_to_search=ready,
        search_params={"state": s.state or "WA", "city": s.city, "specialization": s.specialization,
                       "language": s.language if s.language not in (None, "English") else None,
                       "urgent": s.urgent},
    )
