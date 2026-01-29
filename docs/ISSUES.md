# Open Issues and Phase Mapping

Repository: [cimcai/spiritofcimc](https://github.com/cimcai/spiritofcimc)

## How to refresh this list

```bash
curl -s "https://api.github.com/repos/cimcai/spiritofcimc/issues?state=open&per_page=30"
# or
gh issue list --repo cimcai/spiritofcimc --state open
```

Or open https://github.com/cimcai/spiritofcimc/issues

## Open issues (from API 2026-01-29)

| Issue | Title | Phase / Open question |
|-------|--------|------------------------|
| [#1](https://github.com/cimcai/spiritofcimc/issues/1) | whisper / inbound live speech integration | Phase 1 |
| [#2](https://github.com/cimcai/spiritofcimc/issues/2) | setup inbound audio device that pipes to "whisper" | Phase 1 |
| [#3](https://github.com/cimcai/spiritofcimc/issues/3) | clawdbot experimentation — *Document what can be done via stream of voice, etc* | Phase 2 / Moltbot |
| [#4](https://github.com/cimcai/spiritofcimc/issues/4) | speaker identification through audio stream | Phase 1 (Week 2) |
| [#5](https://github.com/cimcai/spiritofcimc/issues/5) | take recommendations via model and display in ambient environment | Phase 3 (expression) |
| [#6](https://github.com/cimcai/spiritofcimc/issues/6) | Investigate Owl device SDK for extracting individual video feeds of participants | Phase 4 / Expanded perception |
| [#7](https://github.com/cimcai/spiritofcimc/issues/7) | Develop basic world model with location, time, speaker, and utterance data structure | Phase 1 (world model) |
| [#8](https://github.com/cimcai/spiritofcimc/issues/8) | Spatial audio investigation including equipment | Phase 3 / Phase 4 (expression, latency) |

## Phase mapping reference

- **Phase 1** — Listening House: audio capture, Whisper, SQLite transcripts, floor plan
- **Phase 2** — First spirit: transcript channel plugin, TTS skill, World Model skill, spirit config
- **Phase 3** — Multi-spirit: light/presence skill, move skill, turn-taking, spirit-to-spirit
- **Phase 4** — Latency/cost: acknowledgment light, triage model, streaming
- **Q1–Q6** — Open questions (session scope, poll vs push, spirit move, context window, model routing, safety)
