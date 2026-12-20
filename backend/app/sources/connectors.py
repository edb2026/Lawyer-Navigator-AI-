"""Data-source connectors (ТЗ 5, 13).

Each connector declares HOW it is allowed to get data, because the rules differ a lot
between sources. Connectors are disabled until the access basis is confirmed
(official API key, signed data licence, or written permission) — see docs/DATA_SOURCES.md.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


class SourceNotEnabled(RuntimeError):
    pass


@dataclass
class AccessPolicy:
    name: str
    official: bool
    access_basis: str          # what makes our access lawful
    may_store: str             # what we may persist
    refresh_days: int
    enabled_env: str           # env var that must be set to "approved"


POLICIES = {
    "wsba": AccessPolicy(
        "WSBA Legal Directory", True,
        "Public directory. Bulk/automated access only under written agreement with WSBA "
        "(public records request or data licence) — do not scrape.",
        "License status, admission date, bar number, practice areas, languages, public discipline notices.",
        7, "LN_WSBA_ACCESS"),
    "wa_courts": AccessPolicy(
        "Washington Courts (JIS / Odyssey portals)", True,
        "Public case indexes; bulk data via the Administrative Office of the Courts data dissemination process.",
        "Case caption, court, year, attorney of record and role. Never party PII beyond what the index shows.",
        30, "LN_WACOURTS_ACCESS"),
    "pacer": AccessPolicy(
        "PACER (federal courts)", True,
        "PACER account; per-page fees apply. CourtListener RECAP API as a free partial alternative.",
        "Docket metadata where the attorney appears as counsel.",
        30, "LN_PACER_ACCESS"),
    "google_places": AccessPolicy(
        "Google Places API", False,
        "Official API key under Google Maps Platform ToS.",
        "place_id ONLY. Rating, count and review snippets must be fetched live at display time and "
        "shown with Google attribution — not stored or mixed into our own aggregates.",
        0, "GOOGLE_PLACES_API_KEY"),
    "yelp": AccessPolicy(
        "Yelp Fusion API", False, "Official API key under Yelp API terms (display rules and caching limits apply).",
        "business id; display data per Yelp terms.", 0, "YELP_API_KEY"),
    "avvo": AccessPolicy("Avvo", False, "No public API — requires a commercial data agreement.", "Per agreement.", 30, "LN_AVVO_ACCESS"),
    "martindale": AccessPolicy("Martindale-Hubbell / Lawyers.com", False,
                               "No public API — requires a commercial data agreement.", "Per agreement.", 30, "LN_MARTINDALE_ACCESS"),
}


def require(source: str) -> AccessPolicy:
    p = POLICIES[source]
    val = os.getenv(p.enabled_env)
    if not val or (p.enabled_env.startswith("LN_") and val != "approved"):
        raise SourceNotEnabled(f"{p.name}: not enabled. Access basis required: {p.access_basis}")
    return p


class WSBAConnector:
    """Fetch license + discipline for one bar number from data supplied by WSBA under agreement.

    Implementation is intentionally left at the boundary: the format depends on what WSBA
    provides (CSV export, records-request file, or API). Map it to app.models.Attorney and
    attach a SourceRef with retrieved_at / last_verified_at for every field.
    """

    def __init__(self):
        self.policy = require("wsba")

    def fetch(self, bar_number: str) -> Optional[dict]:  # pragma: no cover - needs licensed data
        raise NotImplementedError("Plug in the WSBA-provided data feed here.")


class GooglePlacesLive:
    """Live (non-stored) rating lookup by place_id — compliant with the no-caching rule."""

    URL = "https://places.googleapis.com/v1/places/{place_id}"

    def __init__(self):
        require("google_places")
        self.key = os.environ["GOOGLE_PLACES_API_KEY"]

    def rating(self, place_id: str) -> Optional[dict]:  # pragma: no cover - network
        import json
        import urllib.request
        req = urllib.request.Request(self.URL.format(place_id=place_id), headers={
            "X-Goog-Api-Key": self.key, "X-Goog-FieldMask": "rating,userRatingCount,googleMapsUri"})
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.load(r)
        return {"platform": "Google", "average": d.get("rating"), "count": d.get("userRatingCount", 0),
                "url": d.get("googleMapsUri"), "attribution": "Google"}
