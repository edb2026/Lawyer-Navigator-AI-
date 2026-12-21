"""Domain models.

Plain dataclasses so the core logic has no third-party dependencies and can be
unit-tested anywhere. FastAPI serialises dataclasses natively.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class LicenseStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    RESTRICTED = "restricted"          # active, but conditions on practice
    REGISTRATION_DUE = "registration_overdue"  # licensed, but periodic registration is overdue (NY "Delinquent")
    SUSPENDED = "suspended"
    DISBARRED = "disbarred"
    RESIGNED_IN_LIEU = "resigned_in_lieu_of_discipline"
    UNVERIFIED = "unverified"          # we could not confirm with the official registry

    @property
    def eligible_to_practice(self) -> bool:
        return self in (LicenseStatus.ACTIVE, LicenseStatus.RESTRICTED, LicenseStatus.REGISTRATION_DUE)


class DisciplineKind(str, Enum):
    """The spec requires these to be kept strictly apart (ТЗ 5.3)."""
    CONFIRMED_SANCTION = "confirmed_sanction"   # final official decision
    PENDING_PROCEEDING = "pending_proceeding"   # public, not decided
    COMPLAINT = "complaint"                     # allegation only, never a violation
    # "none found" is represented by an empty list + a completed check record


@dataclass
class SourceRef:
    """Provenance for every material fact (ТЗ 5.2, 13, 18)."""
    id: str
    name: str                 # e.g. "WSBA Legal Directory"
    url: str
    retrieved_at: str         # ISO date the data was fetched
    last_verified_at: str     # ISO date the data was last re-checked
    official: bool = False    # official registry vs third party


@dataclass
class DisciplineRecord:
    kind: DisciplineKind
    date: str
    summary: str
    sanction: Optional[str]
    source_id: str


@dataclass
class ReviewSummary:
    platform: str             # "Google", "Avvo", ...
    average: Optional[float]  # 1..5
    count: int
    latest_review_date: Optional[str]
    url: str
    positive_themes: list[str] = field(default_factory=list)
    negative_themes: list[str] = field(default_factory=list)
    source_id: str = ""


@dataclass
class Publication:
    title: str
    kind: str                 # article, interview, award, membership, talk
    date: Optional[str]
    url: str
    source_id: str


@dataclass
class CaseRecord:
    caption: str
    court: str
    year: int
    role: str                 # "counsel for plaintiff", "counsel for defendant", "party" ...
    url: str
    source_id: str


@dataclass
class Attorney:
    id: str
    first_name: str
    last_name: str
    firm: Optional[str]
    address: Optional[str]
    city: str
    county: Optional[str]
    state: str
    zip_code: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    website: Optional[str]
    bar_number: Optional[str]
    admitted_on: Optional[str]
    license_status: LicenseStatus
    license_source_id: Optional[str]
    practice_areas: list[str]            # verified specialization slugs
    languages: list[str]
    education: list[str] = field(default_factory=list)
    photo_url: Optional[str] = None
    bio: Optional[str] = None
    discipline: list[DisciplineRecord] = field(default_factory=list)
    discipline_checked_source_id: Optional[str] = None  # None => discipline never checked
    reviews: list[ReviewSummary] = field(default_factory=list)
    publications: list[Publication] = field(default_factory=list)
    cases: list[CaseRecord] = field(default_factory=list)
    sources: list[SourceRef] = field(default_factory=list)
    official_lookup_url: Optional[str] = None  # "Check with the state bar" link for this person
    extra: dict = field(default_factory=dict)  # source-specific fields kept for display/audit
    is_demo: bool = False    # synthetic record — must be labelled in the UI
    sponsored: bool = False  # paid placement; MUST NOT affect scoring (ТЗ 9)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def years_licensed(self) -> Optional[int]:
        if not self.admitted_on:
            return None
        from datetime import date
        y = int(self.admitted_on[:4])
        return max(0, date.today().year - y)

    def source(self, source_id: Optional[str]) -> Optional[SourceRef]:
        return next((s for s in self.sources if s.id == source_id), None)
