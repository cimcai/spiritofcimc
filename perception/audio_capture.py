#!/usr/bin/env python3
"""
Audio capture: record chunks, transcribe with Whisper, write to world model SQLite.
Phase 1: single room. Use config.yaml (see config.example.yaml) or env WORLDMODEL_DB, ROOM.
"""
import os
import sys
import time
import sqlite3
from pathlib import Path

import numpy as np
import sounddevice as sd

# Optional Whisper
try:
    from faster_whisper import WhisperModel
    WHISPER = "faster_whisper"
except ImportError:
    try:
        import whisper
        WHISPER = "openai_whisper"
    except ImportError:
        WHISPER = None

# Optional YAML config
try:
    import yaml
except ImportError:
    yaml = None


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.yaml"
    if config_path.exists() and yaml:
        with open(config_path) as f:
            cfg = yaml.safe_load(f) or {}
    else:
        cfg = {}
    return {
        "worldmodel_db": cfg.get("worldmodel_db") or os.environ.get("WORLDMODEL_DB", str(Path(__file__).parent.parent / "worldmodel" / "worldmodel.db")),
        "room": cfg.get("room") or os.environ.get("ROOM", "main_room"),
        "sample_rate": int(cfg.get("sample_rate", 16000)),
        "chunk_seconds": int(cfg.get("chunk_seconds", 30)),
        "device": cfg.get("device"),
    }


def get_db_path(config: dict) -> Path:
    p = config["worldmodel_db"]
    if not os.path.isabs(p):
        p = Path(__file__).parent / p
    return Path(p).resolve()


def ensure_schema(conn: sqlite3.Connection) -> None:
    schema_path = Path(__file__).parent.parent / "worldmodel" / "schema.sql"
    if schema_path.exists():
        with open(schema_path) as f:
            conn.executescript(f.read())
    conn.commit()


def transcribe_audio(model, audio_float: np.ndarray, sr: int) -> str:
    if WHISPER == "faster_whisper":
        segments, _ = model.transcribe(audio_float, language="en", vad_filter=True)
        return " ".join(s.text for s in segments).strip()
    if WHISPER == "openai_whisper":
        result = model.transcribe(audio_float, fp16=False, language="en")
        return (result.get("text") or "").strip()
    return ""


def main() -> None:
    config = load_config()
    db_path = get_db_path(config)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    ensure_schema(conn)

    if WHISPER is None:
        print("Install faster-whisper or openai-whisper to transcribe.", file=sys.stderr)
        sys.exit(1)

    if WHISPER == "faster_whisper":
        model = WhisperModel("base", device="cpu", compute_type="int8")
    else:
        model = whisper.load_model("base")

    sr = config["sample_rate"]
    chunk_seconds = config["chunk_seconds"]
    room = config["room"]
    device = config["device"]

    def callback(indata: np.ndarray, frames: int, time_info, status) -> None:
        if status:
            print(status, file=sys.stderr)
        # Non-blocking: just store; we process in main loop via a queue if needed.
        # Here we do simple blocking: record chunk, then transcribe and write.
        pass

    block_len = int(sr * chunk_seconds)
    print(f"Room={room} sr={sr} chunk={chunk_seconds}s. Recording... (Ctrl+C to stop)")

    try:
        while True:
            rec = sd.rec(block_len, samplerate=sr, channels=1, dtype="float32", device=device)
            sd.wait()
            text = transcribe_audio(model, rec.flatten(), sr)
            if not text or not text.strip():
                continue
            conn.execute(
                "INSERT INTO transcripts (room, speaker, utterance, confidence) VALUES (?, ?, ?, ?)",
                (room, None, text.strip(), None),
            )
            conn.commit()
            print(f"[{room}] {text[:80]}...")
    except KeyboardInterrupt:
        pass
    finally:
        conn.close()


if __name__ == "__main__":
    main()
