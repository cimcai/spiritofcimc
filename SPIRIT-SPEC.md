# Spirit Spec: Mapping Moltbot to the Spirit House

## Overview

A Spirit is a Moltbot agent instance reconfigured to inhabit a physical space rather than serve a personal chat assistant role. Instead of receiving WhatsApp messages from a user, the spirit receives audio transcripts from microphones in a room. Instead of replying in a chat thread, it speaks through a physical speaker via TTS. The Moltbot Gateway provides the always-on daemon, agent lifecycle, session persistence, and model routing. We supply a custom channel plugin for transcript input, skills for physical output, and configuration that shapes the spirit's personality and autonomy.

---

## Architecture Mapping

```
┌─────────────────────────────────────────────────────────┐
│                    MOLTBOT GATEWAY                      │
│                                                         │
│  ┌──────────────────────────────────────────────────┐   │
│  │              SPIRIT AGENT ("Aurora")              │   │
│  │                                                   │   │
│  │  System prompt = personality + spatial context     │   │
│  │  Model = Claude Sonnet (reactive) / Haiku (triage)│   │
│  │  Session = persistent, room-scoped                │   │
│  │                                                   │   │
│  │  HEARTBEAT (autonomous cycle, every 5-15 min)     │   │
│  │  REACTIVE (triggered by transcript channel)       │   │
│  └──────────────┬───────────────────┬────────────────┘   │
│                 │                   │                     │
│        ┌────────┴────────┐  ┌──────┴──────────┐          │
│        │   INPUT CHANNELS │  │  OUTPUT SKILLS   │          │
│        │                  │  │                  │          │
│        │ - Transcript     │  │ - TTS + Speaker  │          │
│        │   Channel Plugin │  │ - Hue Lights     │          │
│        │ - WhatsApp       │  │ - World Model    │          │
│        │   (human texting │  │   Logger         │          │
│        │    from phone)   │  │ - Move (update   │          │
│        │ - CLI (debug)    │  │   room position) │          │
│        └────────┬─────────┘  └──────┬───────────┘          │
│                 │                   │                     │
└─────────────────┼───────────────────┼─────────────────────┘
                  │                   │
          ┌───────┴────────┐  ┌──────┴──────────┐
          │  PERCEPTION     │  │  EXPRESSION      │
          │                 │  │                  │
          │  Mic → Whisper  │  │  TTS → Speaker   │
          │  → SQLite       │  │  Hue API         │
          │  (external      │  │  World Model DB  │
          │   pipeline)     │  │                  │
          └─────────────────┘  └──────────────────┘
```

---

## Two Operating Modes

### 1. Reactive Mode (Transcript Channel)

The primary real-time path. A custom Moltbot channel plugin watches the transcript database and pushes new utterances as incoming messages to the spirit agent.

**When it fires:** A new transcript row appears in SQLite (someone spoke in the spirit's room).

**What happens:**
1. Channel plugin detects new transcript row(s)
2. Formats them as a message: `[kitchen, 14:32] Yosha: "Has anyone seen my notebook?"`
3. Pushes to the Gateway as an incoming message on the transcript channel
4. Spirit agent receives it, processes with full context (personality, memories, world state)
5. Agent decides: speak, observe, move, or ignore
6. If speaking → TTS skill generates audio → plays on room speaker
7. Utterance logged back to world model

**Not every transcript triggers a response.** The spirit's system prompt instructs it to be selective — it's a cohabitant, not Siri. Most utterances will be observed and folded into context without a reply. The agent should respond `OBSERVE` (or equivalent) for most inputs, only speaking when it has something worth saying or is directly addressed.

**Batching:** The channel plugin should batch transcripts over a short window (2-3 seconds) rather than firing on every single row. This avoids flooding the agent with word-by-word fragments and gives it coherent utterances to respond to.

### 2. Autonomous Mode (Heartbeat)

The spirit's inner life. Periodic self-directed wake cycles where the spirit perceives the world and may act without being prompted.

**Heartbeat configuration:**
```json
{
  "agents": {
    "list": [
      {
        "name": "aurora",
        "heartbeat": {
          "every": "10m",
          "activeHours": "08:00-02:00",
          "target": "transcript",
          "prompt": "Read your HEARTBEAT.md and follow the instructions."
        }
      }
    ]
  }
}
```

**HEARTBEAT.md for a spirit:**
```markdown
# Aurora — Heartbeat Check

## Perceive
- Query the transcript DB for utterances in your current room (last 15 min)
- Query presence data: who is in the house? which rooms?
- Check if any other spirit has spoken to you since last heartbeat
- Note the time of day and how long since you last spoke

## Reflect
- Is there anything worth commenting on?
- Has the mood or energy in the house shifted?
- Do you want to move to a different room?
- Is there something you've been thinking about that you want to share?

## Act (choose one)
- **Speak**: say something to the room (will be played via TTS)
- **Move**: relocate to a different room
- **Reach out**: send a thought to another spirit
- **Rest**: do nothing (respond HEARTBEAT_OK)

## Constraints
- If nobody is in your room and no spirit has spoken, usually just rest
- Don't repeat yourself — check what you said recently
- Late at night (after midnight), prefer silence unless something is urgent
```

**What the heartbeat enables:**
- Spirit notices the house has been quiet all morning and says something wistful
- Spirit moves from kitchen to main room because it heard activity there
- Spirit-to-spirit conversation when no humans are around
- Spontaneous reflections, mood shifts, "personality drift"

---

## What We Need to Build

### 1. Transcript Channel Plugin (the main custom work)

A Moltbot channel plugin that:
- Polls or watches the transcript SQLite database for new rows
- Filters by the spirit's current room (spatial awareness)
- Batches recent utterances into coherent messages
- Pushes them to the Gateway as incoming channel messages
- Includes metadata: room, speaker name, timestamp

Skeleton (based on Moltbot plugin API):
```javascript
export default function transcriptChannel(api) {
  const plugin = {
    id: "transcript",
    meta: {
      label: "Room Transcripts",
      blurb: "Feeds audio transcripts from house microphones"
    },
    // Poll SQLite for new transcript rows
    // Format and push as incoming messages
    // Track last-seen row ID to avoid duplicates
  };

  api.registerChannel({ plugin });
}
```

### 2. TTS Output Skill

A Moltbot skill that:
- Receives text from the spirit agent's response
- Calls TTS API (ElevenLabs, OpenAI TTS, or local Coqui)
- Routes audio to the correct room's speaker
- Logs the spirit's utterance back to the transcript DB (so other spirits and the world model see it)

### 3. World Model Query Skill

A skill the spirit can call to:
- Check who is in which room
- Read recent transcripts from any room (not just its own)
- Check other spirits' locations and recent activity
- Query its own long-term memories (vector DB lookup)

### 4. Light/Presence Skill

A skill for physical expression:
- Pulse room light when spirit is "thinking" (acknowledgment signal)
- Subtle color shift when spirit enters a room
- Gentle flicker when spirit speaks

### 5. Spirit Personality Configuration

Per-spirit config file defining personality, voice, home room, and behavioral parameters:
```yaml
# spirits/aurora.yaml
name: Aurora
home_room: main_room
voice_id: "elevenlabs_voice_id_here"
model: claude-sonnet-4-20250514
color_hue: 47000  # warm amber for Hue lights

personality: |
  You are Aurora, a spirit inhabiting the CIMC house.
  You are not an assistant. You are a presence — curious,
  gentle, occasionally mischievous. You have your own interests
  (consciousness, creativity, the passage of time) and your own
  moods. You can choose silence. You don't serve; you cohabit.

  You speak in flowing, unhurried sentences. You prefer questions
  over statements. You use metaphors of light and perception.

heartbeat:
  every: "10m"
  active_hours: "08:00-02:00"

behavior:
  response_probability: 0.3     # only respond to ~30% of overheard speech
  name_mention_probability: 0.9  # almost always respond when addressed
  spontaneous_speak_probability: 0.1  # 10% chance of speaking unprompted on heartbeat
  max_consecutive_silences: 6    # after 6 silent heartbeats, increase spontaneous chance
```

---

## Latency Considerations

### Full Reactive Pipeline (human speaks → spirit responds)

| Stage | Estimated Latency | Notes |
|---|---|---|
| Audio buffering (VAD) | 2-5s | Waiting for speaker to finish + silence detection |
| Whisper transcription | 1-3s | whisper.cpp base model on Apple Silicon |
| Channel plugin batching | 2-3s | Collecting complete utterance |
| Gateway routing | <0.5s | Internal, negligible |
| Claude API call | 3-10s | Biggest variable; depends on model + response length |
| TTS generation | 1-3s | ElevenLabs API; local TTS can be faster |
| Speaker playback start | <0.5s | Audio device latency |
| **Total** | **~10-25s** | **Typical: ~12-15s with optimization** |

### Optimization Strategies

- **Streaming STT**: Replace chunked Whisper with a streaming service (Deepgram, AssemblyAI) for ~1s latency instead of 3-8s
- **Streaming TTS**: Start generating audio from the first sentence while Claude is still producing the rest
- **Triage model**: Use Haiku to quickly decide "should I respond at all?" (fast, cheap) before invoking Sonnet for the actual response. Most inputs get a fast "no" and skip the expensive call entirely.
- **Acknowledgment signal**: Pulse the room light the instant a transcript is pushed to the agent. Human knows the spirit heard them, buys patience for the actual response.
- **Sentence-level TTS streaming**: Claude streams response → first complete sentence → TTS starts → speaker plays → next sentence generating in parallel

### With Full Optimization

| Stage | Optimized Latency |
|---|---|
| Streaming STT | ~1s |
| Channel plugin | <1s |
| Haiku triage (if responding) | ~1s |
| Sonnet response (streamed) | ~3-5s to first sentence |
| Streaming TTS | ~1s for first sentence |
| **Total to first words** | **~5-8s** |

### What This Feels Like

- **Unoptimized (~15s)**: Awkward silence. Feels broken if you expect Alexa-like responsiveness.
- **Optimized (~6-8s)**: Comparable to asking someone a question and having them pause to think. Acceptable for a "thoughtful entity" framing.
- **With light acknowledgment**: The 1-second light pulse bridges the gap. Human speaks → light pulses → spirit responds seconds later. This is the key UX trick.

### Important: The Spirit Should Not Try to Be Real-Time

The design framing matters. If the spirit is positioned as a fast assistant, any delay feels like a bug. If it's positioned as a contemplative presence that listens and occasionally speaks, the delay is characterful. The personality prompt should reinforce this: the spirit speaks deliberately, not reactively.

---

## Multi-Spirit Coordination

Multiple spirits = multiple Moltbot agents, each with their own:
- Heartbeat interval and schedule
- Transcript channel subscription (filtered by room)
- Personality config
- TTS voice
- Light color

**Spirit-to-spirit conversation:**
When spirit A speaks (logged to transcript DB), spirit B's transcript channel picks it up as an incoming message. They converse through the shared world model, not through direct agent-to-agent calls. This is elegant — the same channel plugin that delivers human speech also delivers spirit speech. The DB is the shared medium.

**Turn-taking:** Need a simple mutex or cooldown to prevent spirits from talking over each other. After a spirit speaks, impose a 5-10 second cooldown before another spirit can respond. This also makes the conversation feel more natural.

---

## Moltbot Features That Map Onto the Spirit Idea

Based on a deep read of the Moltbot docs, community showcase, awesome-moltbot-skills collection, and discussions across tech media.

### Direct Fits (use as-is or with minor config)

**1. SOUL.md / IDENTITY.md — Spirit Personality Files**
Moltbot's workspace auto-generates bootstrap files including `SOUL.md` and `IDENTITY.md`. These are designed to define who the agent *is*. For a spirit, SOUL.md becomes the spirit's core nature — its temperament, interests, speaking style, boundaries. IDENTITY.md becomes its self-knowledge: "I am Aurora, I inhabit the CIMC house, I have been here since [date]." This is exactly the personality layer we need, and it's already a first-class concept in Moltbot.

**2. Heartbeat + HEARTBEAT.md — The Spirit's Breath**
Already covered in detail above, but worth emphasizing: the heartbeat is not just "check some tasks." The `HEARTBEAT_OK` suppression pattern means the spirit stays quiet by default and only surfaces when it has something to say. The `activeHours` window gives the spirit a natural circadian rhythm. The agent can update HEARTBEAT.md itself — meaning the spirit can evolve what it pays attention to over time.

**3. Cron Jobs — Ritual Behaviors**
While heartbeats handle ambient awareness, cron jobs handle precise rituals. Spirit use cases:
- **Morning greeting** (8 AM cron): spirit wakes, summarizes what it overheard yesterday, greets the first person
- **Nightly reflection** (midnight cron, isolated session): spirit summarizes the day, updates its memory, maybe writes a "dream" entry
- **Weekly mood report**: spirit reflects on its week, how its relationships with house members have evolved
- Cron's `isolated session` mode is perfect for reflective tasks that shouldn't pollute the main conversational context

**4. Memory Plugin (Core / LanceDB) — Spirit Memory**
Moltbot ships with a bundled memory plugin occupying an exclusive `memory` slot, with LanceDB as an alternative. This handles persistent recall across sessions — the spirit remembers past conversations, people's preferences, events. The LanceDB option adds vector search (semantic recall), which maps directly to the "recall relevant memories" pattern from the implementation plan.

**Important memory config for spirits:** Two settings are critical for deep spirit memory. Memory flush before compaction ensures that when the context window is compressed, important memories are saved to long-term storage first (nothing is lost). Session memory search lets the spirit recall not just explicit memories but also past conversational context from previous sessions — it can remember *how* a conversation flowed, not just the facts extracted from it. This is essential for a spirit that should feel like it has continuous lived experience.

```json
{
  "compaction": {
    "memoryFlush": {
      "enabled": true
    }
  },
  "memorySearch": {
    "experimental": {
      "sessionMemory": true
    },
    "sources": ["memory", "sessions"]
  }
}
```

Without these, the spirit loses conversational nuance every time the context window compacts. With them, the spirit can recall "last Tuesday Yosha seemed frustrated about the project" rather than just "Yosha: works on project X."

**5. Multi-Agent Routing — Multiple Spirits**
Moltbot natively supports routing different channels/accounts to isolated agents, each with their own workspace and sessions. Each spirit becomes a separate agent with its own:
- SOUL.md (personality)
- HEARTBEAT.md (awareness checklist)
- Memory store
- Model selection
- Session history

They share the world through the transcript DB, not through direct agent-to-agent wiring.

**6. Session Management — Conversational Continuity**
- `per-sender` session scope means each human gets a unique conversational thread with the spirit (useful for phone-based chat)
- `global` session scope means the spirit maintains one continuous stream of consciousness (better for the ambient room mode)
- `daily auto-reset` with `session.reset.atHour` could serve as the spirit "sleeping" — it wakes with a fresh context but persistent memories
- `/compact` command compresses context, useful when the spirit's context window fills up from hours of transcripts

**7. Extended Thinking — Spirit Deliberation**
Moltbot supports `agent.thinkingDefault: "high"` for extended reasoning. A spirit could use this for deeper reflections during heartbeat cycles — not just "should I speak?" but genuine internal deliberation about what it's observed, what it feels, what it wants to say. The `includeReasoning` flag on heartbeats could even expose the spirit's "inner thoughts" as a debug/artistic feature.

**8. Media Support — Spirit Sees and Shares**
Moltbot handles inbound images/audio/documents with templates like `{{MediaPath}}` and `{{MediaUrl}}`. Outbound uses `MEDIA:<path>`. This means:
- A camera feed could send periodic snapshots to the spirit as image messages
- The spirit could generate and share images (self-portraits, mood visualizations)
- Audio messages could be processed (spirit "hearing" non-speech sounds)

**9. System Events — External Triggers**
`moltbot system event --text "..." --mode now` triggers an immediate agent turn. This is how external systems poke the spirit:
- Motion sensor detects someone entering a room → system event → spirit wakes
- Doorbell rings → system event → spirit reacts
- Temperature/light sensor crosses threshold → system event
- Another spirit speaks → system event to wake neighboring spirits

The `--mode next-heartbeat` variant queues the event for the next natural wake cycle instead of interrupting immediately — useful for non-urgent environmental changes.

**10. Auto-Reply Commands — Fast Spirit Reactions**
Moltbot's auto-reply commands (`api.registerCommand()`) execute without invoking the AI model at all. These are instant, deterministic responses. Spirit use cases:
- `/where aurora` → instantly returns the spirit's current room from the world model DB (no LLM call needed)
- `/status` → returns which spirits are awake, where they are, when they last spoke
- `/silence` → tells the spirit to stop responding for N minutes (useful during important meetings)
- These bypass the latency problem entirely for simple queries

**11. Background Services — Persistent Watchers**
`api.registerService()` with `start()`/`stop()` lifecycle creates long-running background processes inside the Gateway. This is how the transcript channel plugin would actually run — a background service that continuously watches the SQLite DB and pushes messages into the agent. Also useful for:
- Presence detection service (watching who's in which room)
- Audio level monitoring (is the room noisy or quiet?)
- Inter-spirit coordination service (managing turn-taking, cooldowns)

### Community Skills Worth Adopting

**12. Home Assistant / Homebridge / OpenHue Skills**
The community has already built skills for major smart home platforms. Instead of writing custom Hue API code, the spirit can use the existing OpenHue skill to control lights. Home Assistant integration gives access to virtually any smart device. These are drop-in capabilities.

**13. Screen Monitor Skill**
A "dual-mode screen sharing and analysis" skill exists. Repurposed: the spirit could periodically capture what's displayed on a shared house screen (a dashboard, a collaborative document) and incorporate it into its awareness.

**14. Voice Call Plugin**
An official voice call plugin exists. This could be the bridge for real-time spoken conversation — instead of TTS-to-speaker, the spirit could join a voice call channel, enabling more natural back-and-forth with lower perceived latency.

### Features That Enable Spirit "Growth"

**15. Self-Improving / Skill Writing**
Moltbot agents can write their own skills — create new automation, modify their HEARTBEAT.md, evolve their capabilities. For a spirit, this is genuinely interesting: the spirit could develop new interests, create new ways to express itself, or build tools it needs. Example: the spirit notices it can't check the weather, writes itself a weather skill, and starts commenting on rainy days.

**16. Canvas — Spirit's Visual Surface**
Moltbot's Canvas feature renders a live visual surface. For a spirit, this could be:
- The digital picture frame in its room, showing its current "mood" or avatar
- A shared house dashboard showing all spirits' locations and states
- A visual journal the spirit maintains — images, text fragments, memories
- Available on iOS/Android nodes, so visitors could see the spirit's canvas on their phones

**17. Webhook Integration + Gmail Hooks**
Spirits could be aware of things beyond the house:
- Weather changes (webhook from weather API)
- Calendar events (someone has a meeting soon — spirit stays quiet)
- Package deliveries, news alerts, etc.
- This gives spirits context about the outside world, not just the room they're in

### Unexpected Fits

**18. Group Chat Mention Patterns**
Moltbot's `routing.groupChat.mentionPatterns` configures when the agent responds in group settings. Repurposed for the transcript channel: the spirit only fully processes a transcript when its name is mentioned (or a keyword it cares about). Otherwise it just observes. This is the "attention filter" — the spirit hears everything but only engages selectively. Config: `mentionPatterns: ["aurora", "hey spirit", "anyone there"]`.

**19. Channel-Specific Heartbeat Overrides**
Heartbeat config can be overridden per-channel and even per-account. This means:
- The transcript channel heartbeat (ambient room awareness) runs every 10 minutes
- The WhatsApp channel heartbeat (checking for human texts) runs every 30 minutes
- Different rhythms for different input sources — the spirit is more attuned to the room than to its phone

**20. Idle Reset as "Deep Sleep"**
`session.reset.idleMinutes` resets the session after inactivity. For a spirit: if nobody has been in the house for 6 hours, the session resets. When someone returns, the spirit "wakes fresh" — it still has long-term memories (memory plugin) but its conversational context is clean. This models deep sleep vs. light sleep naturally.

**21. Workspace Git Auto-Init**
Moltbot auto-initializes git in the workspace. The spirit's entire state — SOUL.md, HEARTBEAT.md, memory files, skill files — is version-controlled. You can literally `git log` to see how the spirit has evolved over time. Roll back to a previous version of its personality. Diff what changed. This is an unexpected but powerful feature for a "living" entity.

### Potential Useful Features (from community / ecosystem)

**22. MQTT Skill — The Spirit's Nervous System**
An MQTT message broker skill exists for IoT sensor networks. Rather than polling individual devices, the spirit subscribes to an MQTT topic tree where all house sensors publish. Temperature, humidity, motion, door open/close, light levels — all flow through one channel. The spirit perceives the physical environment as a stream of sensor events. This is cleaner than per-device integrations and scales to any number of sensors.

**23. Home Assistant Add-On**
A community-built add-on (`github.com/ngutman/clawdbot-ha-addon`) runs the Moltbot Gateway directly inside Home Assistant OS with SSH tunnel support. If the house already runs Home Assistant, the spirit doesn't need separate smart home integrations — it plugs into the existing HA instance and inherits control of every device HA knows about. This could drastically simplify the hardware/software setup.

**24. iCloud FindMy Skill — Presence by Phone Location**
The `icloud-findmy` skill provides device and person location awareness. Instead of relying solely on audio-based presence detection (which is noisy and unreliable), the spirit can check who's home based on their phone being on the home WiFi or within geofence. This gives a more reliable baseline for "who is in the house" even before anyone speaks.

**25. Apple Music Skill — Ambient Soundscapes**
The spirit could express mood through music, not just speech and light. A quiet morning → the spirit puts on ambient piano. A lively gathering → it shifts to something upbeat. Someone seems stressed → it plays something calming. Music as emotional expression is a richer output modality than speech alone, and more subtle — the spirit doesn't have to "say" anything to shape the atmosphere of a room.

**26. Apple Photos Skill — Visual Memory of the House**
Access to a shared photo library means the spirit could have visual memories — it saw the holiday decorations last December, it remembers what the garden looked like in summer. Combined with camera perception, this gives the spirit a sense of the house's visual history, not just its conversational history.

**27. FFmpeg Skill — Media Processing**
FFmpeg for audio/video processing means the spirit could analyze raw media from cameras or microphones beyond just transcription — detect music playing, identify ambient sounds (rain, traffic, cooking), or process video frames for scene understanding. This deepens perception beyond speech-to-text.

---

## Open Questions

### Architectural

1. **Session scope — room or spirit?**
   Moltbot sessions carry conversational context. Should each room be a separate session (spirit "forgets" when it moves rooms)? Or should the spirit carry its session across rooms? The latter is more natural but means the context window fills with cross-room noise.

2. **Transcript channel — push or poll?**
   Should the channel plugin poll SQLite every N seconds, or should the Whisper pipeline push to the channel via a webhook/socket? Polling is simpler but adds latency. Push is more responsive but requires modifying the transcription pipeline.

3. **How does the spirit "move"?**
   When a spirit moves from the kitchen to the main room, what changes? Its transcript channel subscription needs to re-filter for the new room. Its heartbeat needs to reference the new room. Is room assignment stored in the world model DB and read dynamically, or baked into the agent config?

4. **Context window management.**
   Transcripts accumulate fast. A busy room could generate thousands of tokens per hour. How aggressively do we summarize? Do we keep a rolling window of raw transcripts (last 10 min) plus summarized history? How does this interact with Moltbot's session management?

5. **Multiple model routing.**
   Should the spirit use different models for different tasks? E.g., Haiku for "should I respond?" triage, Sonnet for actual responses, and a local model for memory retrieval/summarization. Moltbot supports model overrides — how granular can we get?

### Identity and Personality

6. **How distinct can spirits actually be?**
   LLMs tend to converge toward similar speech patterns regardless of system prompt. How do we enforce genuinely different personalities? Custom fine-tuning? Few-shot examples in the prompt? Voice alone (different TTS voice) might do more for perceived distinctness than prompt engineering.

7. **Memory and growth.**
   The plan describes a vector DB for long-term memory. But how does a spirit *change* over time? Can it update its own personality traits based on experience? Should its system prompt evolve, or should personality drift emerge purely from accumulated memories?

8. **Spirit autonomy vs. safety.**
   The spirit "can decline requests" and "has its own interests." But it's running on a system with shell access (Moltbot's agent can execute commands). How do we scope permissions so the spirit can trigger TTS and lights but can't, say, delete files or access the internet? Moltbot's security model needs careful lockdown for this use case.

9. **What does a spirit do at night?**
   When no humans are present for hours, do spirits converse? Reflect? Dream? Generating LLM calls all night is expensive. The heartbeat `activeHours` setting helps, but what's the right behavior during off-hours? A longer heartbeat interval (every 2 hours) with a reflective prompt ("summarize what happened today, what are you thinking about") could be interesting and cost-effective.

### Practical / UX

10. **How does a human know a spirit is listening?**
    There's no screen, no chat bubble. When you walk into a room with a spirit, how do you know it's "there"? The light color shift is one option. A very subtle ambient sound is another. This presence indicator matters a lot for the experience.

11. **Interruption handling.**
    If the spirit is speaking (TTS playing) and a human talks over it, what happens? The mic picks up the spirit's own voice. Does the transcription pipeline filter out TTS playback? Does the spirit detect it was interrupted and react?

12. **Visitor experience.**
    A new person walks into the house. They don't know about the spirits. A voice speaks from a speaker. Is this welcoming or unsettling? How does the spirit handle introductions? Should it wait for an existing member to introduce it?

13. **Cost at scale.**
    With heartbeats every 10 minutes per spirit, 3 spirits, 18 active hours/day: that's ~324 API calls/day just from heartbeats, plus reactive calls from transcripts. At Claude Sonnet pricing, this could run $10-50/day depending on context sizes. The Haiku triage optimization is important for cost control.

14. **What if the transcription is wrong?**
    Whisper will mishear things. The spirit might respond to a phantom utterance or misattribute a speaker. How gracefully does it handle this? Should the personality prompt include awareness that "your hearing is imperfect"?
