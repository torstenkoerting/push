-- ============================================================
-- Regie-Alert: Supabase Datenbank-Schema
-- ============================================================

CREATE TABLE IF NOT EXISTS regie_alerts (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    message     TEXT NOT NULL,
    sender_name TEXT NOT NULL DEFAULT 'Sales',
    priority    TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('normal', 'urgent')),
    read        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_regie_alerts_unread
    ON regie_alerts (read, created_at DESC)
    WHERE read = FALSE;

ALTER TABLE regie_alerts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Sender können Alerts erstellen"
    ON regie_alerts FOR INSERT WITH CHECK (true);

CREATE POLICY "Client kann Alerts lesen"
    ON regie_alerts FOR SELECT USING (true);

CREATE POLICY "Client kann Alerts als gelesen markieren"
    ON regie_alerts FOR UPDATE USING (true) WITH CHECK (true);
