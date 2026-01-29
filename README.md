# spiritofcimc

CIMC Spirit House: AI spirits that perceive the house via audio transcripts, run on Moltbot Gateway, and express through TTS and lights.

**Architecture:** Moltbot-first. Perception pipeline (Python) writes transcripts to SQLite; Moltbot transcript channel plugin and skills implement the spirit layer. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Repo structure

| Path | Purpose |
|------|---------|
| [docs/](docs/) | ARCHITECTURE.md, ISSUES.md; specs at repo root |
| [perception/](perception/) | Audio capture, Whisper, SQLite transcripts (Phase 1) |
| [worldmodel/](worldmodel/) | SQLite schema, migrations, floor plan |
| [moltbot-plugins/](moltbot-plugins/) | Transcript channel plugin |
| [moltbot-skills/](moltbot-skills/) | TTS, World Model, Light, Move |
| [spirits/](spirits/) | Per-spirit YAML and HEARTBEAT.md |
| [hardware/](hardware/) | Ultimarc USB Button: LED when spirit wants to talk, press to play TTS |

## Specs

- [SPIRIT-SPEC.md](SPIRIT-SPEC.md) — Moltbot mapping, channel plugin, skills
- [CIMC_Spirit_House_Implementation_Plan 2.md](CIMC_Spirit_House_Implementation_Plan%202.md) — Phased implementation plan

## Quick start (Phase 1)

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r perception/requirements.txt
# Configure worldmodel and run perception pipeline
```
