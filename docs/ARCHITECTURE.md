# Spirit House Architecture

**Decision: Moltbot-first.** The spirit layer runs on Moltbot Gateway (channel plugins + skills). The perception pipeline and world model are built per the Implementation Plan and feed the same SQLite DB that the transcript channel plugin polls.

## High-level data flow

```mermaid
flowchart LR
  subgraph perception [Perception]
    Mic[Mics]
    Whisper[Whisper STT]
    Mic --> Whisper
  end

  subgraph worldmodel [World Model]
    DB[(SQLite)]
  end

  subgraph moltbot [Moltbot Gateway]
    Channel[Transcript Channel Plugin]
    Agent[Spirit Agent]
    TTS[TTS Skill]
    WM[World Model Skill]
    Lights[Light Skill]
    Move[Move Skill]
    Channel --> Agent
    Agent --> TTS
    Agent --> WM
    Agent --> Lights
    Agent --> Move
  end

  subgraph expression [Expression]
    Speaker[Room Speaker]
    Hue[Hue Lights]
    Speaker
    Hue
  end

  Whisper --> DB
  DB --> Channel
  TTS --> Speaker
  TTS --> DB
  Lights --> Hue
  Move --> DB
  WM --> DB
```

## Component map

| Component | Location | Role |
|-----------|----------|------|
| Audio capture + Whisper | `perception/` | Record audio, transcribe, write rows to SQLite |
| Schema + floor plan | `worldmodel/` | SQLite schema, migrations, room/mic/speaker IDs |
| Transcript channel | `moltbot-plugins/` | Poll DB, filter by spirit room, batch, push messages |
| TTS / World Model / Light / Move | `moltbot-skills/` | Output and query skills used by spirit agent |
| Spirit configs | `spirits/` | Per-spirit YAML, HEARTBEAT.md templates |

## Specs (at repo root)

- [SPIRIT-SPEC.md](../SPIRIT-SPEC.md) — Moltbot mapping, channel plugin, skills, heartbeat
- [CIMC_Spirit_House_Implementation_Plan 2.md](../CIMC_Spirit_House_Implementation_Plan%202.md) — Phased plan, perception pipeline, world model schema
