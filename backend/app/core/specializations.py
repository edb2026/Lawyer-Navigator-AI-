"""Practice-area taxonomy (ТЗ 3.3) with keyword signals for the rule-based classifier.

The keyword classifier is the deterministic fallback; when an LLM is configured
it is used first and its output is validated against this taxonomy, so the
model can never invent a category.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Specialization:
    slug: str
    label: str
    parent: str | None = None
    keywords: tuple[str, ...] = field(default_factory=tuple)


SPECIALIZATIONS: dict[str, Specialization] = {s.slug: s for s in [
    Specialization("car-accident", "Car Accident Attorneys", "personal-injury",
                   ("car accident", "car crash", "auto accident", "collision", "rear-ended", "hit and run",
                    "truck accident", "motorcycle accident", "авари", "дтп", "машин")),
    Specialization("personal-injury", "Personal Injury", None,
                   ("injury", "injured", "slip and fall", "dog bite", "hurt", "wrongful death", "травм")),
    Specialization("immigration", "Immigration Law", None,
                   ("visa", "green card", "deport", "asylum", "uscis", "immigration", "citizenship",
                    "ice detain", "ice detention", "detained by ice", "removal", "h-1b", "иммиграц", "виза", "грин карт", "убежищ", "депорт")),
    Specialization("family", "Divorce & Family Law", None,
                   ("divorce", "custody", "child support", "alimony", "spousal", "separation", "adoption",
                    "parenting plan", "развод", "опек", "алимент")),
    Specialization("criminal-defense", "Criminal Defense", None,
                   ("arrested", "charged", "dui", "dwi", "criminal", "felony", "misdemeanor", "police",
                    "warrant", "probation", "арест", "уголовн", "полиц")),
    Specialization("employment", "Employment Law", None,
                   ("fired", "wrongful termination", "discrimination at work", "harassment at work",
                    "unpaid wages", "overtime", "employer", "workplace", "уволи", "работодател", "зарплат")),
    Specialization("business", "Business Law", None,
                   ("llc", "contract", "partnership", "business", "startup", "incorporate", "shareholder",
                    "бизнес", "контракт", "договор")),
    Specialization("real-estate", "Real Estate Law", None,
                   ("landlord", "tenant", "eviction", "lease", "property", "closing", "hoa", "real estate",
                    "аренд", "выселен", "недвижим")),
    Specialization("bankruptcy", "Bankruptcy", None,
                   ("bankruptcy", "chapter 7", "chapter 13", "debt", "creditor", "foreclosure",
                    "банкрот", "долг")),
    Specialization("medical-malpractice", "Medical Malpractice", "personal-injury",
                   ("malpractice", "misdiagnosis", "surgical error", "hospital negligence", "врачебн")),
    Specialization("estate-planning", "Estate Planning", None,
                   ("last will", "my will", "a will", "living trust", "trust fund", "probate", "estate", "inheritance", "power of attorney",
                    "завещан", "наследств")),
    Specialization("civil-litigation", "Civil Litigation", None,
                   ("lawsuit", "sue", "sued", "small claims", "litigation", "суд", "подать иск", "иском")),
    Specialization("consumer-protection", "Consumer Protection", None,
                   ("scam", "fraud", "debt collector", "lemon", "credit report", "warranty",
                    "мошенни", "потребител")),
]}


def related(slug: str) -> set[str]:
    """A specialization and its parent — a car-accident query also matches PI attorneys."""
    spec = SPECIALIZATIONS.get(slug)
    if not spec:
        return set()
    out = {slug}
    if spec.parent:
        out.add(spec.parent)
    return out
