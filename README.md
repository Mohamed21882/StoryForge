# 📚 StoryForge — AI Illustrated Storybook Creator

> **Gemini Live Agent Challenge 2026 | Creative Storyteller Track**

StoryForge is an AI-powered children's storybook creator that generates fully illustrated stories using **Gemini's native interleaved text and image output**. Describe a story theme, and StoryForge weaves together narrative text and custom illustrations into a seamless reading experience — all in a single Gemini response.

🎥 [Demo Video](YOUR_YOUTUBE_LINK_HERE) · 📝 [Blog Post](YOUR_BLOG_LINK_HERE) · 🌐 [Live App](YOUR_FIREBASE_URL_HERE)

---

## ✨ Features

- **Interleaved Story Generation** — Gemini generates text and illustrations woven together in a single response (no separate image API calls)
- **Character Consistency** — Maintains visual consistency of characters across all scenes through prompt engineering
- **Multi-Turn Editing** — Refine your story iteratively ("make the dragon purple", "add a rainbow")
- **Multiple Art Styles** — Choose from watercolor, cartoon, pixel art, anime, 3D render, and classic storybook styles
- **Age-Appropriate Content** — Tailored language for different age ranges (3-5, 4-7, 6-9)
- **Audio Narration** — Text-to-Speech powered story narration using Google Cloud TTS *(coming soon)*

---

## 🏗 Architecture

```
┌─────────────────┐      ┌────────────────────┐      ┌──────────────────┐
│                  │      │                    │      │                  │
│  React Frontend  │─────▶│  FastAPI Backend    │─────▶│  Gemini API      │
│  (Firebase       │◀─────│  (Cloud Run)       │◀─────│  (Interleaved    │
│   Hosting)       │      │                    │      │   Text + Image)  │
│                  │      │                    │      │                  │
└─────────────────┘      └────────┬───────────┘      └──────────────────┘
                                  │
                         ┌────────▼───────────┐
                         │    Firestore       │
                         │  (Story Sessions)  │
                         └────────────────────┘
```

**Tech Stack:**
| Component | Technology |
|-----------|-----------|
| AI Model | `gemini-2.5-flash-image` (Nano Banana) |
| SDK | Google GenAI SDK (`google-genai`) |
| Backend | Python 3.12 + FastAPI |
| Hosting | Google Cloud Run |
| Database | Cloud Firestore |
| Frontend | React (CDN) |
| Frontend Hosting | Firebase Hosting |
| Deployment | Automated via `deploy.sh` |

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- A [Gemini API key](https://aistudio.google.com/apikey)
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (for deployment)

### 1. Clone the repo
```bash
git clone https://github.com/Mohamed21882/StoryForge.git
cd StoryForge
```

### 2. Set up the backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 4. Run the proof-of-concept test
```bash
python test_gemini.py
```
You should see interleaved text + images generated successfully.

### 5. Start the backend server
```bash
python main.py
```
Server runs at `http://localhost:8000`. API docs at `http://localhost:8000/docs`.

### 6. Start the frontend
```bash
cd ../frontend
python3 -m http.server 3000
```
Open `http://localhost:3000` in your browser.

---

## ☁️ Cloud Deployment

### Automated deployment (recommended)
```bash
export GEMINI_API_KEY=your-api-key
chmod +x deploy.sh
./deploy.sh
```

### Manual deployment
```bash
cd backend
gcloud run deploy storyforge-api \
    --source . \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars "GEMINI_API_KEY=$GEMINI_API_KEY" \
    --memory 1Gi --cpu 2 --max-instances 10 --timeout 300
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/story/create` | Generate a new illustrated story |
| `POST` | `/api/story/{id}/refine` | Edit/refine an existing story |
| `GET` | `/api/story/{id}` | Retrieve a story |

### Example: Create a story
```bash
curl -X POST http://localhost:8000/api/story/create \
  -H "Content-Type: application/json" \
  -d '{
    "theme": "a brave little dragon who dreams of becoming an astronaut",
    "character_name": "Ember",
    "character_traits": "a small green dragon with big orange eyes",
    "num_scenes": 5,
    "art_style": "warm watercolor children'\''s book illustration"
  }'
```

---

## 🧠 How It Works

StoryForge leverages **Gemini's native interleaved output** — the model generates text and images woven together in a single API response. This is fundamentally different from traditional approaches that require separate text generation and image generation calls.

1. **User Input** → A story theme, character description, and style preferences
2. **Prompt Engineering** → A carefully crafted system prompt ensures character consistency, age-appropriate language, and scene-by-scene structure
3. **Gemini Interleaved Output** → The model returns alternating text and image parts in one response
4. **Response Parsing** → The backend parses interleaved parts into structured scenes
5. **Frontend Display** → Scenes are rendered as a beautiful storybook with text and illustrations

---

## 📂 Project Structure

```
StoryForge/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── story_engine.py      # Core Gemini story generation engine
│   ├── test_gemini.py       # Proof-of-concept test script
│   ├── requirements.txt     # Python dependencies
│   └── Dockerfile           # Cloud Run container
├── frontend/
│   └── index.html           # React frontend (single-file)
├── deploy.sh                # Automated GCP deployment script
├── .gitignore
└── README.md
```

---

## 🏆 Hackathon Submission

**Challenge:** [Gemini Live Agent Challenge](https://geminiliveagentchallenge.devpost.com/)
**Category:** Creative Storyteller
**Mandatory Tech:** Gemini interleaved/mixed output capabilities, hosted on Google Cloud

### Google Cloud Services Used
- **Cloud Run** — Backend API hosting
- **Firestore** — Story session storage
- **Cloud Text-to-Speech** — Audio narration
- **Cloud Build** — Container building
- **Artifact Registry** — Container image storage

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details.

---

*Built with ❤️ for the Gemini Live Agent Challenge 2026*
*#GeminiLiveAgentChallenge*
