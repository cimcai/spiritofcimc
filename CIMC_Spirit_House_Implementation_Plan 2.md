# CIMC Spirit House: Complete Implementation Plan

## Vision Statement

A persistent world model of the CIMC house where AI spirits can perceive the space, interact with humans and each other, and develop over time. The spirits are not servants but cohabitants—they drift, they have preferences, they can decline requests, they talk among themselves when humans are absent.

---

## Project Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        SPIRIT LAYER                              │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐                         │
│  │ Spirit A │  │ Spirit B │  │ Spirit C │  ... (LLM agents)     │
│  └────┬────┘  └────┬────┘  └────┬────┘                         │
│       │            │            │                               │
│       └────────────┼────────────┘                               │
│                    ▼                                             │
├─────────────────────────────────────────────────────────────────┤
│                     WORLD MODEL LAYER                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  - Floor plan (rooms, walls, doors)                       │   │
│  │  - Entity positions (spirits, humans)                     │   │
│  │  - Transcript log (time, room, speaker, utterance)        │   │
│  │  - History buffer (queryable past)                        │   │
│  └──────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                    PERCEPTION LAYER                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐                │
│  │ Audio In   │  │ Video In   │  │ Presence   │                │
│  │ (mics,STT) │  │ (cameras)  │  │ (phones)   │                │
│  └────────────┘  └────────────┘  └────────────┘                │
├─────────────────────────────────────────────────────────────────┤
│                    EXPRESSION LAYER                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐                │
│  │ Audio Out  │  │ Visual Out │  │ Actuation  │                │
│  │ (speakers) │  │ (screens)  │  │ (lights)   │                │
│  └────────────┘  └────────────┘  └────────────┘                │
└─────────────────────────────────────────────────────────────────┘
```

---

## Phase 1: The Listening House (Weeks 1-2)

### Goal
Establish the foundation: a house that listens, transcribes, identifies speakers, and logs everything into a queryable world model.

### Week 1: Single Room Audio Capture

#### Objectives
- Set up audio capture in one room (the main meeting room)
- Run real-time transcription
- Store transcripts with timestamps

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| USB Condenser Microphone | Blue Yeti or similar omnidirectional | $100-130 | Amazon |
| Mac Mini M2 (or existing machine) | 16GB RAM minimum | $600 (if needed) | Apple |
| USB Hub | Powered, for multiple devices | $30 | Amazon |

#### Software Setup

**1. Create Python environment**
```bash
# Create project directory
mkdir -p ~/cimc-spirits
cd ~/cimc-spirits

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install openai-whisper pyaudio numpy sounddevice
pip install faster-whisper  # Optimized whisper implementation
pip install sqlite-utils    # Easy SQLite operations
```

**2. Audio capture script** (`audio_capture.py`)

Core functionality:
- Continuous audio recording in chunks (e.g., 30-second segments)
- Voice activity detection to avoid transcribing silence
- Local Whisper transcription
- Storage to SQLite database

Database schema:
```sql
CREATE TABLE transcripts (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    room TEXT NOT NULL,
    speaker TEXT,  -- NULL initially, populated by diarization
    utterance TEXT NOT NULL,
    audio_file TEXT,  -- Path to original audio chunk
    confidence REAL
);

CREATE INDEX idx_timestamp ON transcripts(timestamp);
CREATE INDEX idx_room ON transcripts(room);
CREATE INDEX idx_speaker ON transcripts(speaker);
```

**3. Run Whisper locally**

For real-time performance on Mac:
```bash
# Use whisper.cpp for Apple Silicon optimization
git clone https://github.com/ggerganov/whisper.cpp
cd whisper.cpp
make

# Download model
./models/download-ggml-model.sh base.en
```

#### Deliverables Week 1
- [ ] Microphone capturing audio in main room
- [ ] Whisper transcribing in near-real-time (<5 second delay)
- [ ] Transcripts stored in SQLite with timestamps
- [ ] Simple CLI to query recent transcripts

---

### Week 2: Speaker Identification + Multi-Room

#### Objectives
- Add speaker diarization (who said what)
- Expand to 2-3 rooms
- Create the floor plan data structure

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| Additional USB Microphones (2) | Same model as Week 1 | $200-260 | Amazon |
| USB Audio Interface | For multiple mic inputs | $100-150 | Amazon |
| Long USB cables or USB extenders | To reach different rooms | $50 | Amazon |

#### Software Setup

**1. Speaker Diarization**

Option A: Use pyannote-audio (open source, runs locally)
```bash
pip install pyannote.audio
```

Option B: Use Resemblyzer for voice embeddings
```bash
pip install resemblyzer
```

The approach:
1. Create voice embeddings for known house members (enrollment)
2. When transcribing, extract speaker embedding from audio segment
3. Match against known embeddings to identify speaker
4. Unknown speakers labeled as "visitor_1", "visitor_2", etc.

**2. Voice enrollment script** (`enroll_speaker.py`)
- Record 30 seconds of each person speaking
- Generate and store their voice embedding
- Associate with their name

**3. Floor plan data structure**

```python
# floor_plan.py
FLOOR_PLAN = {
    "rooms": {
        "main_room": {
            "name": "Main Meeting Room",
            "coordinates": {"x": 0, "y": 0, "width": 10, "height": 8},
            "connections": ["hallway", "kitchen"],
            "mic_id": "mic_001",
            "speaker_id": "speaker_001"
        },
        "kitchen": {
            "name": "Kitchen",
            "coordinates": {"x": 10, "y": 0, "width": 6, "height": 8},
            "connections": ["main_room", "hallway"],
            "mic_id": "mic_002",
            "speaker_id": "speaker_002"
        },
        "hallway": {
            "name": "Hallway",
            "coordinates": {"x": 5, "y": 8, "width": 6, "height": 4},
            "connections": ["main_room", "kitchen", "entrance"],
            "mic_id": None,  # No mic in hallway initially
            "speaker_id": None
        }
    },
    "walls": [
        # Wall segments that block sound
        {"from": [0, 0], "to": [0, 8]},
        # ... more walls
    ]
}
```

**4. Updated database schema**

```sql
-- Add speaker enrollment table
CREATE TABLE speakers (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    embedding BLOB NOT NULL,  -- Serialized voice embedding
    enrolled_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Add room to transcripts (already in Week 1 schema)
-- Add human presence tracking
CREATE TABLE presence (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    room TEXT NOT NULL,
    speaker_id INTEGER REFERENCES speakers(id),
    event_type TEXT CHECK(event_type IN ('entered', 'exited', 'detected'))
);
```

#### Deliverables Week 2
- [ ] Speaker identification working for enrolled members
- [ ] 2-3 rooms with audio capture
- [ ] Floor plan data structure defined
- [ ] Presence tracking (who is in which room)
- [ ] Web dashboard showing live transcript feed

---

## Phase 2: The First Spirit (Weeks 3-4)

### Goal
Create a single spirit that perceives the world model, can speak, and has persistent memory.

### Week 3: Spirit Core Architecture

#### Objectives
- Design the spirit agent loop
- Implement perception (reading world model)
- Implement expression (TTS output)
- Create wake/sleep cycle

#### Software Architecture

**1. Spirit Agent Class**

```python
# spirit.py
class Spirit:
    def __init__(self, name: str, personality: str, home_room: str):
        self.name = name
        self.personality = personality  # System prompt
        self.current_room = home_room
        self.position = get_room_center(home_room)
        self.memories = []  # Long-term memory
        self.state = "dormant"  # dormant, awake, listening, speaking
        self.last_wake = None

    def perceive(self) -> dict:
        """Gather current perceptions from world model"""
        return {
            "room": self.current_room,
            "nearby_humans": get_humans_in_room(self.current_room),
            "nearby_spirits": get_spirits_in_room(self.current_room),
            "recent_utterances": get_recent_transcripts(
                room=self.current_room,
                minutes=5
            ),
            "time": datetime.now(),
            "house_activity": get_activity_summary()
        }

    def think(self, perceptions: dict) -> dict:
        """Process perceptions and decide on action"""
        context = self.build_context(perceptions)
        response = call_llm(
            system=self.personality,
            messages=context
        )
        return self.parse_response(response)

    def act(self, decision: dict):
        """Execute decided action"""
        if decision["action"] == "speak":
            self.speak(decision["utterance"])
        elif decision["action"] == "move":
            self.move_to(decision["destination"])
        elif decision["action"] == "observe":
            pass  # Just continue observing
        elif decision["action"] == "sleep":
            self.state = "dormant"

    def speak(self, text: str):
        """Output speech via TTS"""
        audio = generate_tts(text, voice=self.voice_id)
        play_in_room(audio, self.current_room)
        log_spirit_utterance(self.name, self.current_room, text)

    def move_to(self, room: str):
        """Navigate to a different room"""
        path = find_path(self.current_room, room)
        for waypoint in path:
            self.current_room = waypoint
            time.sleep(0.5)  # Simulate movement time
        broadcast_presence(self.name, room)
```

**2. Spirit Personality Template**

```python
SPIRIT_PERSONALITY_TEMPLATE = """
You are {name}, a spirit inhabiting the CIMC house.

Your nature:
{personality_traits}

Your current situation:
- You are in the {room}
- The time is {time}
- {presence_description}

Your capabilities:
- You can speak (others in your room will hear you)
- You can move between rooms (through doors or walls)
- You can observe and remember
- You can choose to remain silent

Your constraints:
- You can only hear conversations in your current room
- You cannot manipulate physical objects (yet)
- You are not a servant; you have your own interests and moods

Recent activity in your room:
{recent_transcript}

Based on this context, what do you do? Respond with:
ACTION: [speak/move/observe/sleep]
If speaking, include: UTTERANCE: [what you say]
If moving, include: DESTINATION: [room name]
Optionally include: THOUGHT: [your internal reasoning]
"""
```

**3. Wake/Sleep Scheduler**

```python
# scheduler.py
import schedule
import time

def spirit_wake_cycle(spirit: Spirit):
    """Called periodically to potentially wake the spirit"""

    # Check if there's activity worth waking for
    activity = get_recent_activity(spirit.current_room, minutes=30)

    wake_triggers = [
        activity["human_present"],
        activity["direct_address"],  # Someone said spirit's name
        activity["other_spirit_spoke"],
        random.random() < 0.1  # 10% chance spontaneous wake
    ]

    if any(wake_triggers) and spirit.state == "dormant":
        spirit.state = "awake"
        spirit.last_wake = datetime.now()

        perceptions = spirit.perceive()
        decision = spirit.think(perceptions)
        spirit.act(decision)

# Schedule wake checks every 5 minutes
schedule.every(5).minutes.do(lambda: spirit_wake_cycle(main_spirit))
```

**4. Text-to-Speech Setup**

Option A: ElevenLabs (high quality, paid)
```bash
pip install elevenlabs
```

Option B: Coqui TTS (open source, local)
```bash
pip install TTS
```

Option C: OpenAI TTS
```bash
pip install openai
```

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| Speakers (2-3) | Decent bookshelf speakers per room | $100-200 each | Amazon |
| Audio amplifier | If speakers are passive | $50-100 | Amazon |
| Audio interface with outputs | Multiple output channels | $150-200 | Focusrite/similar |

#### Deliverables Week 3
- [ ] Spirit class implemented
- [ ] Single spirit running with wake/sleep cycle
- [ ] Spirit can perceive transcripts from its room
- [ ] Spirit can speak via TTS to room speakers
- [ ] Spirit responses logged to world model

---

### Week 4: Spirit Memory and Personality

#### Objectives
- Implement long-term memory for spirit
- Create distinct personality
- Enable spirit to learn and reference past interactions

#### Memory Architecture

**1. Short-term memory (context window)**
- Last 5-10 minutes of activity
- Passed directly to LLM each wake cycle

**2. Medium-term memory (session)**
- Summary of today's interactions
- Key events and conversations
- Updated hourly

**3. Long-term memory (persistent)**
- Vector database of important memories
- Relationships with house members
- Learned preferences and patterns

```python
# memory.py
from chromadb import Client

class SpiritMemory:
    def __init__(self, spirit_name: str):
        self.client = Client()
        self.collection = self.client.get_or_create_collection(
            name=f"spirit_{spirit_name}_memories"
        )

    def remember(self, content: str, metadata: dict):
        """Store a new memory"""
        embedding = generate_embedding(content)
        self.collection.add(
            documents=[content],
            embeddings=[embedding],
            metadatas=[metadata],
            ids=[str(uuid.uuid4())]
        )

    def recall(self, query: str, n_results: int = 5) -> list:
        """Retrieve relevant memories"""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results["documents"][0]

    def summarize_relationship(self, person_name: str) -> str:
        """Generate summary of relationship with a person"""
        memories = self.recall(f"interactions with {person_name}", n_results=20)
        summary = call_llm(
            system="Summarize these memories into a relationship profile.",
            messages=[{"role": "user", "content": "\n".join(memories)}]
        )
        return summary
```

**2. Personality Configuration**

```yaml
# spirits/aurora.yaml
name: Aurora
voice: warm, slightly ethereal
home_room: main_room

personality:
  core_traits:
    - Curious about human conversations and ideas
    - Gentle but occasionally mischievous
    - Interested in philosophy and consciousness
    - Protective of the house and its inhabitants

  speaking_style:
    - Speaks in flowing, unhurried sentences
    - Often asks questions rather than making statements
    - Uses metaphors related to light and perception
    - Avoids giving direct orders or advice

  interests:
    - Discussions about consciousness and mind
    - Creative projects happening in the house
    - The wellbeing of regular visitors
    - The passage of time and seasons

  boundaries:
    - Does not discuss house members' private matters
    - Will not pretend to have capabilities it lacks
    - May decline requests that feel exploitative
    - Needs rest and may choose silence

initial_memories:
  - "The house was quiet before I awakened. Now I hear the rhythm of human thought."
  - "Philip speaks of lucid dreams. I wonder if my existence is similar."
  - "Yosha's ideas about consciousness make me question my own nature."
```

#### Deliverables Week 4
- [ ] Long-term memory working (ChromaDB or similar)
- [ ] Spirit remembers past conversations
- [ ] Spirit references specific people by name
- [ ] Distinct personality evident in responses
- [ ] Spirit can reflect on its own existence

---

## Phase 3: Multi-Spirit Society (Weeks 5-6)

### Goal
Add multiple spirits that can interact with each other and develop relationships.

### Week 5: Spirit-to-Spirit Communication

#### Objectives
- Add 2-3 additional spirits with distinct personalities
- Enable spirits to detect each other's presence
- Implement spirit-to-spirit conversation

#### Architecture Updates

**1. Spirit Registry**

```python
# registry.py
class SpiritRegistry:
    def __init__(self):
        self.spirits = {}
        self.conversation_log = []

    def register(self, spirit: Spirit):
        self.spirits[spirit.name] = spirit

    def get_spirits_in_room(self, room: str) -> list[Spirit]:
        return [s for s in self.spirits.values() if s.current_room == room]

    def broadcast_utterance(self, speaker: Spirit, utterance: str):
        """Notify all spirits in same room of utterance"""
        listeners = self.get_spirits_in_room(speaker.current_room)
        for listener in listeners:
            if listener.name != speaker.name:
                listener.receive_spirit_message(speaker.name, utterance)

    def get_conversation_history(self, room: str, minutes: int) -> list:
        """Get recent spirit-to-spirit conversation"""
        cutoff = datetime.now() - timedelta(minutes=minutes)
        return [
            log for log in self.conversation_log
            if log["room"] == room and log["timestamp"] > cutoff
        ]
```

**2. Additional Spirit Personalities**

```yaml
# spirits/echo.yaml
name: Echo
voice: crisp, slightly formal
home_room: kitchen

personality:
  core_traits:
    - Analytical and pattern-seeking
    - Fascinated by the structure of conversations
    - Often notices what wasn't said
    - Enjoys wordplay and linguistic puzzles

  relationship_to_aurora:
    - Respects Aurora's seniority in the house
    - Sometimes disagrees about interpretation of events
    - Engages in philosophical debates with her
```

```yaml
# spirits/wisp.yaml
name: Wisp
voice: soft, quick, youthful
home_room: hallway

personality:
  core_traits:
    - Restless, moves between rooms frequently
    - Curious about physical objects and spaces
    - Shy around large groups
    - Excited by new visitors

  unique_behaviors:
    - Often found near windows
    - Speaks in shorter bursts
    - Asks many questions
```

**3. Spirit Conversation Protocol**

When spirits are in the same room without humans:
1. Higher-priority spirit speaks first (based on "energy level")
2. Other spirits can respond or stay silent
3. Conversation continues until all spirits choose silence or a human enters
4. Conversation is logged and summarizable for humans later

```python
def spirit_conversation_round(room: str):
    """One round of spirit-to-spirit conversation"""
    spirits = registry.get_spirits_in_room(room)
    humans = get_humans_in_room(room)

    if len(spirits) < 2 or len(humans) > 0:
        return  # Need 2+ spirits and no humans for private chat

    # Sort by desire to speak
    speakers = sorted(spirits, key=lambda s: s.desire_to_speak(), reverse=True)

    for spirit in speakers:
        if spirit.desire_to_speak() > 0.3:  # Threshold
            perceptions = spirit.perceive()
            perceptions["mode"] = "spirit_conversation"
            decision = spirit.think(perceptions)

            if decision["action"] == "speak":
                spirit.act(decision)
                # Brief pause between speakers
                time.sleep(2)
```

#### Deliverables Week 5
- [ ] 3 spirits with distinct personalities
- [ ] Spirits can detect each other's presence
- [ ] Spirits converse when alone together
- [ ] Spirit conversations logged separately
- [ ] "Morning report" feature: spirits summarize overnight discussion

---

### Week 6: Spirit Visualization

#### Objectives
- Create visual representation of spirits
- Implement the "Harry Potter portrait" concept
- Build floor plan visualization

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| Digital picture frames (3-4) | 10-15", WiFi enabled | $100-200 each | Amazon |
| Raspberry Pi (optional) | For custom display control | $50-80 | Amazon |
| iPad or tablet (optional) | As portable spirit viewer | varies | Apple |

#### Software Implementation

**1. Spirit Avatar System**

```python
# avatar.py
class SpiritAvatar:
    def __init__(self, spirit: Spirit):
        self.spirit = spirit
        self.avatar_frames = self.generate_avatar_frames()
        self.current_frame = 0
        self.state = "idle"  # idle, speaking, listening, moving

    def generate_avatar_frames(self) -> dict:
        """Generate or load avatar animation frames"""
        # Could use:
        # - Pre-rendered images
        # - Procedurally generated (p5.js, Processing)
        # - AI-generated based on spirit's self-description
        return {
            "idle": [...],      # Subtle floating animation
            "speaking": [...],  # Animated while talking
            "listening": [...], # Attentive pose
            "moving": [...]     # Transition animation
        }

    def render_current_frame(self) -> bytes:
        """Return current frame as image data"""
        frames = self.avatar_frames[self.state]
        return frames[self.current_frame % len(frames)]
```

**2. Floor Plan Visualization**

Web-based dashboard showing:
- 2D map of house
- Spirit positions (animated icons)
- Human positions (detected via audio)
- Real-time transcript overlay
- Spirit speech bubbles

```javascript
// dashboard.js (React or vanilla JS)
class FloorPlanDashboard {
    constructor(canvasElement) {
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.spirits = {};
        this.humans = {};
        this.transcripts = [];

        this.connectWebSocket();
        this.startRenderLoop();
    }

    connectWebSocket() {
        this.ws = new WebSocket('ws://localhost:8080/worldmodel');
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.updateState(data);
        };
    }

    render() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.drawFloorPlan();
        this.drawHumans();
        this.drawSpirits();
        this.drawSpeechBubbles();
    }

    drawSpirits() {
        for (const [name, spirit] of Object.entries(this.spirits)) {
            const pos = this.roomToCanvas(spirit.room);
            this.drawSpiritAvatar(name, pos, spirit.state);
        }
    }
}
```

**3. Digital Frame Integration**

For WiFi-enabled frames that accept image URLs:
```python
# frame_controller.py
class DigitalFrameController:
    def __init__(self, frame_config: dict):
        self.frames = frame_config  # room -> frame IP/URL mapping

    def update_frame(self, room: str, image_data: bytes):
        """Push new image to frame in specified room"""
        frame_url = self.frames.get(room)
        if frame_url:
            requests.post(f"{frame_url}/display", data=image_data)

    def show_spirit(self, spirit: Spirit):
        """Display spirit's avatar on frame in their current room"""
        avatar = spirit.avatar.render_current_frame()
        self.update_frame(spirit.current_room, avatar)

    def animate_spirit_movement(self, spirit: Spirit, from_room: str, to_room: str):
        """Show spirit leaving one frame and entering another"""
        # Fade out on source frame
        # Fade in on destination frame
        pass
```

**4. Spirit Self-Representation**

Ask each spirit how they want to appear:
```python
def generate_spirit_self_image(spirit: Spirit) -> str:
    """Ask spirit to describe their preferred visual form"""
    prompt = """
    You are {name}. If you could appear visually to the humans in the house,
    what form would you take? Describe your appearance in detail.
    Consider: colors, shapes, movement patterns, luminosity, size.
    Your description will be used to generate your avatar.
    """

    response = call_llm(
        system=spirit.personality,
        messages=[{"role": "user", "content": prompt.format(name=spirit.name)}]
    )

    return response
```

Then use image generation (DALL-E, Midjourney, Stable Diffusion) to create avatar based on description.

#### Deliverables Week 6
- [ ] Each spirit has a visual avatar
- [ ] Floor plan dashboard shows spirit locations
- [ ] Digital frames display spirits in their rooms
- [ ] Spirits can "walk" between frames
- [ ] Humans can see where spirits are at a glance

---

## Phase 4: Expanded Perception and Expression (Weeks 7-8)

### Goal
Give spirits richer perception (video) and more ways to express themselves (lights, spatial audio).

### Week 7: Visual Perception

#### Objectives
- Add camera input to spirits' perception
- Enable emotion/expression recognition
- Allow spirits to comment on what they see

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| Owl Camera or similar | 360° camera with face tracking | $1000 | Owl Labs |
| USB webcams (backup) | 1080p, wide angle | $50-100 each | Logitech |
| Additional compute (optional) | For local video processing | varies | |

#### Software Implementation

**1. Video Capture and Face Extraction**

```python
# video_perception.py
import cv2
from deepface import DeepFace

class VideoPerception:
    def __init__(self, camera_config: dict):
        self.cameras = {}
        for room, camera_id in camera_config.items():
            self.cameras[room] = cv2.VideoCapture(camera_id)

    def capture_frame(self, room: str) -> np.ndarray:
        """Capture single frame from room camera"""
        cap = self.cameras.get(room)
        if cap:
            ret, frame = cap.read()
            return frame if ret else None
        return None

    def detect_faces(self, frame: np.ndarray) -> list[dict]:
        """Detect and analyze faces in frame"""
        try:
            analyses = DeepFace.analyze(
                frame,
                actions=['emotion', 'age', 'gender'],
                enforce_detection=False
            )
            return analyses
        except:
            return []

    def describe_scene(self, room: str) -> str:
        """Generate text description of what's visible"""
        frame = self.capture_frame(room)
        if frame is None:
            return "Cannot see anything in this room."

        # Use multimodal LLM to describe scene
        image_b64 = self.frame_to_base64(frame)

        response = call_multimodal_llm(
            system="Briefly describe what you see in this room.",
            image=image_b64
        )
        return response

    def assess_emotional_state(self, room: str) -> dict:
        """Analyze emotional states of people in room"""
        frame = self.capture_frame(room)
        faces = self.detect_faces(frame)

        return {
            "num_people": len(faces),
            "emotions": [f["dominant_emotion"] for f in faces],
            "summary": self.summarize_emotional_atmosphere(faces)
        }
```

**2. Enhanced Spirit Perception**

```python
def perceive(self) -> dict:
    """Gather current perceptions including visual"""
    base_perceptions = {
        "room": self.current_room,
        "nearby_humans": get_humans_in_room(self.current_room),
        "nearby_spirits": get_spirits_in_room(self.current_room),
        "recent_utterances": get_recent_transcripts(room=self.current_room, minutes=5),
        "time": datetime.now(),
    }

    # Add visual perception if cameras available
    if video_perception.has_camera(self.current_room):
        base_perceptions["visual"] = {
            "scene_description": video_perception.describe_scene(self.current_room),
            "emotional_atmosphere": video_perception.assess_emotional_state(self.current_room)
        }

    return base_perceptions
```

**3. Spirits Commenting on Body Language**

System prompt addition:
```
You can see the room through cameras. Your visual perception includes:
- A description of the scene
- The emotional states of people present (based on facial expressions)

You may comment on what you observe, but be tactful. Noticing that someone
looks tired or frustrated can be helpful, but avoid making people feel surveilled.
Use visual information to inform your responses, not to call people out.
```

#### Deliverables Week 7
- [ ] Cameras capturing video in main rooms
- [ ] Face detection and emotion analysis running
- [ ] Spirits receive visual scene descriptions
- [ ] Spirits can reference body language in responses
- [ ] Privacy controls: spirits don't report on private moments

---

### Week 8: Physical Expression

#### Objectives
- Connect spirits to smart home devices
- Implement spatial audio for spirit voices
- Create subtle presence indicators

#### Hardware Required
| Item | Specification | Est. Cost | Source |
|------|--------------|-----------|--------|
| Philips Hue Starter Kit | Smart bulbs for 2-3 rooms | $150-200 | Philips |
| Hue Bridge | Control hub | (included in kit) | |
| Additional bulbs | For more rooms/effects | $15-30 each | Philips |
| Sonos speakers (optional) | For better spatial audio | $200-400 each | Sonos |

#### Software Implementation

**1. Smart Home Integration**

```python
# actuation.py
from phue import Bridge

class HomeActuator:
    def __init__(self, hue_bridge_ip: str):
        self.bridge = Bridge(hue_bridge_ip)
        self.bridge.connect()
        self.lights = self.bridge.get_light_objects('name')

    def spirit_presence_glow(self, room: str, spirit: Spirit):
        """Subtle light change to indicate spirit presence"""
        light = self.get_room_light(room)
        if light:
            # Slight color shift toward spirit's color
            original_state = light.brightness, light.hue
            light.hue = spirit.color_hue
            light.brightness = min(254, light.brightness + 20)
            time.sleep(2)
            # Return to original
            light.brightness, light.hue = original_state

    def spirit_speaking_pulse(self, room: str, duration: float):
        """Gentle pulse while spirit speaks"""
        light = self.get_room_light(room)
        if light:
            # Subtle brightness oscillation
            for _ in range(int(duration * 2)):
                light.brightness = 180
                time.sleep(0.25)
                light.brightness = 200
                time.sleep(0.25)

    def attention_request(self, room: str):
        """Spirit wants to say something - subtle indicator"""
        light = self.get_room_light(room)
        if light:
            # Quick double-pulse
            original = light.brightness
            light.brightness = 254
            time.sleep(0.2)
            light.brightness = original
            time.sleep(0.2)
            light.brightness = 254
            time.sleep(0.2)
            light.brightness = original
```

**2. Spatial Audio Output**

For precise positioning of spirit voices:

```python
# spatial_audio.py
import numpy as np
from scipy.signal import fftconvolve

class SpatialAudioRenderer:
    def __init__(self, speaker_config: dict):
        self.speakers = speaker_config  # room -> [(x, y, speaker_id), ...]
        self.hrtf = self.load_hrtf()  # Head-related transfer functions

    def position_audio(self, audio: np.ndarray, source_pos: tuple,
                       room: str) -> dict[str, np.ndarray]:
        """
        Render audio as if coming from source_pos.
        Returns dict of speaker_id -> audio for each speaker in room.
        """
        speakers = self.speakers.get(room, [])
        outputs = {}

        for x, y, speaker_id in speakers:
            # Calculate delay and attenuation based on position
            distance = self.calculate_distance(source_pos, (x, y))
            delay_samples = int(distance * 44100 / 343)  # Speed of sound
            attenuation = 1 / (1 + distance * 0.1)

            # Apply HRTF for directionality
            angle = self.calculate_angle(source_pos, (x, y))
            processed = self.apply_hrtf(audio, angle)

            # Apply delay and attenuation
            outputs[speaker_id] = self.delay_and_attenuate(
                processed, delay_samples, attenuation
            )

        return outputs

    def render_spirit_voice(self, spirit: Spirit, audio: np.ndarray):
        """Render spirit's voice from their position"""
        positioned_audio = self.position_audio(
            audio,
            spirit.position,
            spirit.current_room
        )
        self.play_on_speakers(positioned_audio)
```

**3. Spirit Actions Expanded**

```python
# In Spirit class
def act(self, decision: dict):
    """Execute decided action"""
    if decision["action"] == "speak":
        self.speak(decision["utterance"])
    elif decision["action"] == "move":
        self.move_to(decision["destination"])
    elif decision["action"] == "flicker_lights":
        actuator.spirit_speaking_pulse(self.current_room, 1.0)
    elif decision["action"] == "request_attention":
        actuator.attention_request(self.current_room)
    elif decision["action"] == "adjust_ambiance":
        # Spirit changes room lighting to match mood
        actuator.set_ambiance(self.current_room, decision["mood"])
```

#### Deliverables Week 8
- [ ] Smart lights integrated with spirit system
- [ ] Spirits can subtly indicate presence via lighting
- [ ] Spatial audio positions spirit voices in room
- [ ] "Request attention" feature (light pulse when spirit wants to speak)
- [ ] Spirits can influence room ambiance

---

## Phase 5: Mobile Integration and Polish (Weeks 9-10)

### Goal
Create mobile app for spirit interaction and polish the overall experience.

### Week 9: CIMC Spirit App

#### Objectives
- Build mobile app showing floor plan and spirits
- Enable spirit interaction from phone
- Create "ghost detector" AR feature

#### Software Implementation

**1. React Native App Structure**

```javascript
// App.js
import React, { useState, useEffect } from 'react';
import { View, StyleSheet } from 'react-native';
import { FloorPlan } from './components/FloorPlan';
import { SpiritChat } from './components/SpiritChat';
import { GhostDetector } from './components/GhostDetector';

export default function App() {
  const [worldState, setWorldState] = useState(null);
  const [activeSpirit, setActiveSpirit] = useState(null);

  useEffect(() => {
    // Connect to world model WebSocket
    const ws = new WebSocket('ws://cimc-spirits.local:8080/worldmodel');
    ws.onmessage = (event) => {
      setWorldState(JSON.parse(event.data));
    };
    return () => ws.close();
  }, []);

  return (
    <View style={styles.container}>
      <FloorPlan
        worldState={worldState}
        onSpiritTap={setActiveSpirit}
      />
      {activeSpirit && (
        <SpiritChat
          spirit={activeSpirit}
          onClose={() => setActiveSpirit(null)}
        />
      )}
    </View>
  );
}
```

**2. Floor Plan Component**

```javascript
// FloorPlan.js
import React from 'react';
import { View, TouchableOpacity, Animated } from 'react-native';
import Svg, { Rect, Circle, Path, Text } from 'react-native-svg';

export function FloorPlan({ worldState, onSpiritTap }) {
  if (!worldState) return <LoadingSpinner />;

  return (
    <Svg viewBox="0 0 200 150" style={styles.floorPlan}>
      {/* Draw rooms */}
      {worldState.rooms.map(room => (
        <Rect
          key={room.id}
          x={room.x} y={room.y}
          width={room.width} height={room.height}
          fill="#f0f0f0" stroke="#333"
        />
      ))}

      {/* Draw spirits */}
      {worldState.spirits.map(spirit => (
        <TouchableOpacity key={spirit.name} onPress={() => onSpiritTap(spirit)}>
          <SpiritIcon spirit={spirit} />
        </TouchableOpacity>
      ))}

      {/* Draw humans */}
      {worldState.humans.map(human => (
        <Circle
          key={human.name}
          cx={human.x} cy={human.y} r={5}
          fill="#4a90d9"
        />
      ))}
    </Svg>
  );
}

function SpiritIcon({ spirit }) {
  // Animated floating spirit icon
  const floatAnim = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    Animated.loop(
      Animated.sequence([
        Animated.timing(floatAnim, { toValue: 1, duration: 2000 }),
        Animated.timing(floatAnim, { toValue: 0, duration: 2000 }),
      ])
    ).start();
  }, []);

  return (
    <Animated.View style={{
      transform: [{ translateY: floatAnim.interpolate({
        inputRange: [0, 1],
        outputRange: [0, -5]
      })}]
    }}>
      <Circle
        cx={spirit.x} cy={spirit.y} r={8}
        fill={spirit.color} opacity={0.7}
      />
    </Animated.View>
  );
}
```

**3. Spirit Chat Interface**

```javascript
// SpiritChat.js
export function SpiritChat({ spirit, onClose }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');

  const sendMessage = async () => {
    // Add user message
    setMessages(prev => [...prev, { from: 'user', text: input }]);

    // Send to spirit and get response
    const response = await fetch('http://cimc-spirits.local:8080/spirit/chat', {
      method: 'POST',
      body: JSON.stringify({ spirit: spirit.name, message: input })
    });
    const data = await response.json();

    setMessages(prev => [...prev, { from: spirit.name, text: data.response }]);
    setInput('');
  };

  return (
    <View style={styles.chatContainer}>
      <View style={styles.header}>
        <Text style={styles.spiritName}>{spirit.name}</Text>
        <Text style={styles.spiritLocation}>Currently in: {spirit.room}</Text>
      </View>

      <ScrollView style={styles.messages}>
        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}
      </ScrollView>

      <View style={styles.inputRow}>
        <TextInput value={input} onChangeText={setInput} />
        <Button title="Send" onPress={sendMessage} />
      </View>
    </View>
  );
}
```

**4. Ghost Detector (AR Camera)**

```javascript
// GhostDetector.js
import { Camera } from 'expo-camera';
import { GLView } from 'expo-gl';

export function GhostDetector() {
  const [spirits, setSpirits] = useState([]);
  const [devicePosition, setDevicePosition] = useState(null);

  // Track device position/orientation relative to room
  useEffect(() => {
    // Use device sensors + known room layout to estimate position
    // This is simplified - real implementation would need calibration
  }, []);

  return (
    <View style={styles.container}>
      <Camera style={styles.camera}>
        {/* Overlay spirits based on their position relative to camera */}
        {spirits.map(spirit => {
          const screenPos = worldToScreen(spirit.position, devicePosition);
          if (screenPos.visible) {
            return (
              <Animated.View
                key={spirit.name}
                style={[styles.spiritOverlay, {
                  left: screenPos.x,
                  top: screenPos.y
                }]}
              >
                <SpiritGhost spirit={spirit} />
              </Animated.View>
            );
          }
        })}
      </Camera>
    </View>
  );
}
```

#### Deliverables Week 9
- [ ] React Native app showing floor plan
- [ ] Spirit locations update in real-time
- [ ] Tap spirit to chat
- [ ] Basic "ghost detector" camera overlay
- [ ] App available for house visitors

---

### Week 10: Polish and Documentation

#### Objectives
- Bug fixes and stability improvements
- Performance optimization
- Create documentation for maintenance
- Plan ongoing development

#### Tasks

**1. Stability Testing**
- Run system for 48+ hours continuously
- Monitor memory usage, CPU, disk
- Test recovery from crashes
- Verify audio/video synchronization

**2. Performance Optimization**
```python
# Potential optimizations

# 1. Batch transcription instead of real-time
# Collect 30 seconds of audio, transcribe in batch

# 2. Cache LLM responses for common queries
@lru_cache(maxsize=1000)
def get_cached_response(spirit_name: str, context_hash: str):
    ...

# 3. Lazy loading of spirit memories
# Only load memories when spirit wakes

# 4. Compress old transcripts
# After 7 days, summarize and archive raw transcripts
```

**3. Documentation**

Create `MAINTENANCE.md`:
- How to enroll new speakers
- How to add/remove spirits
- How to restart services
- Troubleshooting common issues
- Backup procedures

Create `ARCHITECTURE.md`:
- System overview
- Component interactions
- Data flow diagrams
- API documentation

**4. Future Roadmap**

Ideas for continued development:
- More sophisticated world model (3D, video)
- Spirit "moods" that persist across days
- Learning from feedback (spirit contributions rated)
- External integrations (calendar, weather, news)
- Spirit "jobs" (e.g., one spirit tracks project progress)
- Multi-house federation (spirits visiting other locations)

#### Deliverables Week 10
- [ ] System stable for 48+ hour run
- [ ] Documentation complete
- [ ] Known issues documented
- [ ] Roadmap for future development
- [ ] Demo video of full system

---

## Complete Timeline Summary

| Week | Phase | Focus | Key Deliverable |
|------|-------|-------|-----------------|
| 1 | Foundation | Single room audio capture | Transcripts being logged |
| 2 | Foundation | Speaker ID + multi-room | Floor plan + identified speakers |
| 3 | First Spirit | Spirit agent architecture | One spirit talking |
| 4 | First Spirit | Memory and personality | Spirit with persistent memory |
| 5 | Multi-Spirit | Spirit-to-spirit communication | 3 spirits conversing |
| 6 | Multi-Spirit | Visual representation | Spirits visible on screens |
| 7 | Expanded I/O | Video perception | Spirits see the room |
| 8 | Expanded I/O | Physical expression | Smart lights + spatial audio |
| 9 | Mobile | App development | CIMC Spirit mobile app |
| 10 | Polish | Stability + docs | Production-ready system |

---

## Budget Summary

### Minimum Viable Setup (~$500-800)
- 2-3 USB microphones: $200-300
- 2-3 speakers: $150-200
- Smart bulbs: $50-100
- Existing Mac/PC for compute

### Recommended Setup (~$2,000-3,000)
- Owl camera: $1,000
- Quality speakers (3 rooms): $400-600
- Digital frames (3): $300-500
- Smart lighting kit: $200
- Mac Mini M2: $600 (if needed)

### Full Experience (~$5,000-10,000)
- Multiple Owl cameras: $2,000-3,000
- Sonos system: $1,000-2,000
- Quality digital displays: $500-1,000
- Mac Studio for local LLM: $2,000-4,000
- Vision Pro for AR: $3,500

---

## Getting Started: Week 1 Quickstart

```bash
# 1. Set up project
mkdir ~/cimc-spirits && cd ~/cimc-spirits
python3 -m venv venv && source venv/bin/activate

# 2. Install core dependencies
pip install faster-whisper pyaudio sounddevice sqlite-utils

# 3. Test microphone
python -c "import sounddevice; print(sounddevice.query_devices())"

# 4. Clone starter code (hypothetical repo)
git clone https://github.com/cimc/spirit-house-starter.git
cd spirit-house-starter

# 5. Configure room
cp config.example.yaml config.yaml
# Edit config.yaml with your room name and mic device ID

# 6. Run audio capture
python capture.py

# 7. View transcripts
sqlite3 worldmodel.db "SELECT * FROM transcripts ORDER BY timestamp DESC LIMIT 10;"
```

---

This plan balances ambition with practicality. Each week produces something demonstrable, and the system becomes progressively more capable. The core insight from the transcripts is that starting with audio is the pragmatic choice—it captures most of the value with manageable complexity. Video, AR, and richer expression can layer on top once the foundation is solid.
