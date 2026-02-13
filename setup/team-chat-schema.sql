-- ============================================================
-- Team-Chat: Supabase Tabelle
-- ============================================================

CREATE TABLE IF NOT EXISTS team_chat (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    message     TEXT NOT NULL,
    sender_name TEXT NOT NULL,
    sender_role TEXT NOT NULL DEFAULT 'team' CHECK (sender_role IN ('team', 'host')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_team_chat_recent
    ON team_chat (created_at DESC);

ALTER TABLE team_chat ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Jeder kann Chat-Nachrichten erstellen"
    ON team_chat FOR INSERT WITH CHECK (true);

CREATE POLICY "Jeder kann Chat-Nachrichten lesen"
    ON team_chat FOR SELECT USING (true);
