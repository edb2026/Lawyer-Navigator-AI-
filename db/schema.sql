-- Lawyer Navigator AI — PostgreSQL schema (target for production; MVP runs in-memory).
-- Principle: every fact row points to a source row with retrieved_at / last_verified_at (ТЗ 13).
-- User data lives in its own schema, separate from public attorney data (ТЗ 15).

CREATE SCHEMA IF NOT EXISTS public_data;
CREATE SCHEMA IF NOT EXISTS app_user;
CREATE SCHEMA IF NOT EXISTS admin;

CREATE TABLE public_data.source (
    id               BIGSERIAL PRIMARY KEY,
    connector        TEXT NOT NULL,              -- wsba, wa_courts, pacer, google_places, ...
    name             TEXT NOT NULL,
    url              TEXT NOT NULL,
    official         BOOLEAN NOT NULL DEFAULT FALSE,
    retrieved_at     TIMESTAMPTZ NOT NULL,
    last_verified_at TIMESTAMPTZ NOT NULL,
    raw_hash         TEXT                         -- detect upstream changes
);

CREATE TABLE public_data.attorney (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    state              CHAR(2) NOT NULL,
    bar_number         TEXT,
    first_name         TEXT NOT NULL,
    last_name          TEXT NOT NULL,
    firm               TEXT,
    address            TEXT,
    city               TEXT,
    county             TEXT,
    zip_code           TEXT,
    phone              TEXT,
    email              TEXT,
    website            TEXT,
    photo_url          TEXT,
    bio                TEXT,
    admitted_on        DATE,
    license_status     TEXT NOT NULL CHECK (license_status IN
                         ('active','inactive','restricted','suspended','disbarred',
                          'resigned_in_lieu_of_discipline','unverified')),
    license_source_id  BIGINT REFERENCES public_data.source(id),
    discipline_checked_source_id BIGINT REFERENCES public_data.source(id),
    google_place_id    TEXT,                     -- only Google field we may store
    sponsored          BOOLEAN NOT NULL DEFAULT FALSE,  -- never read by ranking code
    is_demo            BOOLEAN NOT NULL DEFAULT FALSE,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (state, bar_number)
);
CREATE INDEX ON public_data.attorney (state, city);

CREATE TABLE public_data.practice_area (
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    slug         TEXT NOT NULL,
    source_id    BIGINT REFERENCES public_data.source(id),
    PRIMARY KEY (attorney_id, slug)
);
CREATE INDEX ON public_data.practice_area (slug);

CREATE TABLE public_data.language (
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    language     TEXT NOT NULL,
    source_id    BIGINT REFERENCES public_data.source(id),
    PRIMARY KEY (attorney_id, language)
);

CREATE TABLE public_data.education (
    id           BIGSERIAL PRIMARY KEY,
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    text         TEXT NOT NULL,
    source_id    BIGINT REFERENCES public_data.source(id)
);

CREATE TABLE public_data.discipline (
    id           BIGSERIAL PRIMARY KEY,
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    kind         TEXT NOT NULL CHECK (kind IN ('confirmed_sanction','pending_proceeding','complaint')),
    decided_on   DATE,
    summary      TEXT NOT NULL,
    sanction     TEXT,
    source_id    BIGINT NOT NULL REFERENCES public_data.source(id)
);

CREATE TABLE public_data.review_summary (   -- only for sources whose terms allow storage
    id                 BIGSERIAL PRIMARY KEY,
    attorney_id        UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    platform           TEXT NOT NULL,
    average            NUMERIC(2,1),
    count              INT NOT NULL DEFAULT 0,
    latest_review_date DATE,
    url                TEXT,
    positive_themes    TEXT[],
    negative_themes    TEXT[],
    source_id          BIGINT NOT NULL REFERENCES public_data.source(id)
);

CREATE TABLE public_data.publication (
    id           BIGSERIAL PRIMARY KEY,
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    kind         TEXT NOT NULL,
    published_on DATE,
    url          TEXT NOT NULL,
    source_id    BIGINT NOT NULL REFERENCES public_data.source(id)
);

CREATE TABLE public_data.case_record (
    id           BIGSERIAL PRIMARY KEY,
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    caption      TEXT NOT NULL,
    court        TEXT NOT NULL,
    year         INT,
    role         TEXT NOT NULL,                 -- counsel for plaintiff / defendant / party ...
    url          TEXT,
    source_id    BIGINT NOT NULL REFERENCES public_data.source(id)
);

-- ------------------------------------------------------------ users (separate schema)

CREATE TABLE app_user.account (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email        CITEXT UNIQUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    plan         TEXT NOT NULL DEFAULT 'free'
);

CREATE TABLE app_user.saved_attorney (
    user_id      UUID REFERENCES app_user.account(id) ON DELETE CASCADE,
    attorney_id  UUID REFERENCES public_data.attorney(id) ON DELETE CASCADE,
    note         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, attorney_id)
);

-- Chat transcripts can contain sensitive facts: encrypt at the app layer, short retention.
CREATE TABLE app_user.chat_session (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES app_user.account(id) ON DELETE CASCADE,
    specialization  TEXT,
    transcript_enc  BYTEA,
    expires_at      TIMESTAMPTZ NOT NULL DEFAULT now() + INTERVAL '90 days',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE app_user.contact_request (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID REFERENCES app_user.account(id) ON DELETE SET NULL,
    attorney_id  UUID REFERENCES public_data.attorney(id),
    consent_at   TIMESTAMPTZ NOT NULL,          -- explicit consent before sharing anything
    message_enc  BYTEA,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------ admin

CREATE TABLE admin.error_report (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attorney_id    UUID REFERENCES public_data.attorney(id),
    field          TEXT NOT NULL,
    description    TEXT NOT NULL,
    reporter_role  TEXT NOT NULL CHECK (reporter_role IN ('attorney','user','other')),
    contact        TEXT,
    status         TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','verifying','fixed','rejected')),
    resolution     TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at    TIMESTAMPTZ
);

CREATE TABLE admin.change_log (               -- append-only data audit trail (ТЗ 12)
    id           BIGSERIAL PRIMARY KEY,
    table_name   TEXT NOT NULL,
    row_id       TEXT NOT NULL,
    field        TEXT,
    old_value    TEXT,
    new_value    TEXT,
    actor        TEXT NOT NULL,                -- 'ingest:wsba', 'admin:<id>' ...
    reason       TEXT,
    at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
