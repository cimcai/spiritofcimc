-- World model schema for Spirit House
-- Single source of truth for transcripts, presence, spirits. Polled by Moltbot transcript channel.

-- Transcripts: room speech (human and spirit)
CREATE TABLE IF NOT EXISTS transcripts (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    room TEXT NOT NULL,
    speaker TEXT,  -- NULL initially; human name or spirit name after diarization
    utterance TEXT NOT NULL,
    audio_file TEXT,
    confidence REAL,
    is_spirit INTEGER DEFAULT 0  -- 1 if utterance is from a spirit (for spirit-to-spirit)
);

CREATE INDEX IF NOT EXISTS idx_transcripts_timestamp ON transcripts(timestamp);
CREATE INDEX IF NOT EXISTS idx_transcripts_room ON transcripts(room);
CREATE INDEX IF NOT EXISTS idx_transcripts_speaker ON transcripts(speaker);

-- Speaker enrollment (voice embeddings for diarization)
CREATE TABLE IF NOT EXISTS speakers (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    embedding BLOB NOT NULL,
    enrolled_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Presence: who is in which room
CREATE TABLE IF NOT EXISTS presence (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    room TEXT NOT NULL,
    speaker_id INTEGER REFERENCES speakers(id),
    event_type TEXT CHECK(event_type IN ('entered', 'exited', 'detected'))
);

CREATE INDEX IF NOT EXISTS idx_presence_room ON presence(room);
CREATE INDEX IF NOT EXISTS idx_presence_timestamp ON presence(timestamp);

-- Spirit position and cooldown (for transcript channel filter and turn-taking)
CREATE TABLE IF NOT EXISTS spirit_position (
    spirit_name TEXT PRIMARY KEY,
    current_room TEXT NOT NULL,
    last_move_at DATETIME,
    last_spoke_at DATETIME  -- cooldown: no other spirit responds for 5-10s after this
);
