-- D1 schema for the paid-plans Worker. Apply: npx wrangler d1 execute ln-pay --remote --file=schema.sql
CREATE TABLE IF NOT EXISTS users (
  email TEXT PRIMARY KEY,
  tier TEXT NOT NULL DEFAULT 'free',      -- free | l1 | l2 | l3
  stripe_customer TEXT,
  sub_status TEXT,                         -- Stripe subscription status
  period_end INTEGER,                      -- unix time the paid period ends
  tier_checked INTEGER,                    -- last time the plan was read from Stripe
  ml_tier TEXT,                            -- plan group last set in MailerLite
  created INTEGER
);
CREATE INDEX IF NOT EXISTS users_customer ON users (stripe_customer);
CREATE TABLE IF NOT EXISTS codes (email TEXT PRIMARY KEY, code_hash TEXT NOT NULL, expires INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS letter_usage (email TEXT NOT NULL, month TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (email, month));
CREATE TABLE IF NOT EXISTS rate_limits (k TEXT NOT NULL, win INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (k, win));
CREATE TABLE IF NOT EXISTS stripe_events (id TEXT PRIMARY KEY, created INTEGER);
