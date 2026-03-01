# 🛠 StoryForge — Step-by-Step Build Guide
## Every Command, Every Click, Every File

---

## STEP 1: Get All Files Into Your Repo

### 1.1 — Download files from this conversation

Download all the files I've created and place them into your cloned repo so the structure looks like this:

```
StoryForge/
├── backend/
│   ├── main.py                 ← FastAPI server
│   ├── story_engine.py         ← Gemini story generation engine
│   ├── test_gemini.py          ← Proof of concept test script
│   ├── requirements.txt        ← Python dependencies
│   └── Dockerfile              ← For Cloud Run deployment
├── frontend/
│   └── index.html              ← React frontend (single file)
├── deploy.sh                   ← Automated deployment script (+0.2 bonus)
├── .gitignore
└── README.md
```

### 1.2 — Open your terminal

```bash
cd StoryForge
```

---

## STEP 2: Set Up the Backend

### 2.1 — Create Python virtual environment

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# OR
venv\Scripts\activate           # Windows
```

You should see `(venv)` in your terminal prompt.

### 2.2 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `google-genai` — Google's unified GenAI SDK (the required SDK)
- `fastapi` + `uvicorn` — Web framework + server
- `Pillow` — Image handling
- `python-dotenv` — Environment variable loading
- `google-cloud-firestore` — GCP Firestore (optional but earns GCP points)
- `google-cloud-texttospeech` — For audio narration (differentiator)

### 2.3 — Create your `.env` file

```bash
touch .env
```

Open it in your editor (VS Code: `code .env`) and paste:

```env
GEMINI_API_KEY=paste-your-actual-api-key-here
GCP_PROJECT_ID=storyforge
GCP_LOCATION=us-central1
```

**Where to get the API key if you haven't already:**
1. Go to https://aistudio.google.com/apikey
2. Click "Create API Key"
3. Select your GCP project (StoryForge)
4. Copy the key

---

## STEP 3: Run the Proof of Concept (CRITICAL — Do This First)

This proves Gemini's interleaved output works before you build anything else.

### 3.1 — Run the test

```bash
python test_gemini.py
```

### 3.2 — What you should see

```
🚀 Testing Gemini interleaved text + image output...
   Model: gemini-2.5-flash-image
   ...

📝 Text Part 1:
   Scene 1: The Big Dream...

🖼️  Image Part 1: Saved to test_output/scene_1.png
   MIME type: image/png
   Size: 234567 bytes

📝 Text Part 2:
   Scene 2: Building the Rocket...

🖼️  Image Part 2: Saved to test_output/scene_2.png
   ...

✅ SUCCESS! Interleaved text + image output is working!
```

### 3.3 — Check the generated images

Open the `test_output/` folder and look at the images. They should be children's book style illustrations.

### 3.4 — If something goes wrong

| Problem | Solution |
|---------|----------|
| `GEMINI_API_KEY not found` | Check your `.env` file has the key |
| `No images were generated` | Try model `gemini-2.5-flash-image` — it must be the image-capable model |
| `403 / Permission denied` | Check your API key is valid and has billing enabled |
| `Rate limit exceeded` | Wait a minute and try again, or check your API quota |
| `Model not found` | Run `pip install --upgrade google-genai` to get latest SDK |

---

## STEP 4: Run the Backend Server Locally

### 4.1 — Start the server

```bash
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
🚀 Starting StoryForge backend...
✅ StoryEngine initialized
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4.2 — Test the API

Open a NEW terminal tab (keep the server running) and run:

```bash
curl -X POST http://localhost:8000/api/story/create \
  -H "Content-Type: application/json" \
  -d '{
    "theme": "a brave little cat who learns to fly",
    "character_name": "Whiskers",
    "character_traits": "a fluffy orange tabby cat with bright green eyes and a tiny red scarf",
    "num_scenes": 3,
    "age_range": "4-7",
    "art_style": "warm watercolor children'\''s book illustration"
  }'
```

**Or use the Swagger UI:** Open http://localhost:8000/docs in your browser
- Click `POST /api/story/create`
- Click "Try it out"
- Paste the JSON above
- Click "Execute"
- You'll see the full JSON response with text + base64-encoded images

### 4.3 — Verify the response

The response should have:
- `id` — a UUID
- `title` — a story title
- `scenes` — an array with `narrative` text AND `image_base64` data

If `image_base64` is `null` for all scenes, something is wrong with the interleaved output — go back to Step 3.

---

## STEP 5: Run the Frontend

### 5.1 — Serve the frontend

Open ANOTHER terminal tab:

```bash
cd frontend
python3 -m http.server 3000
```

### 5.2 — Open in your browser

Go to: **http://localhost:3000**

You should see the StoryForge UI with:
- A text area for the story theme
- Character name/traits inputs
- Art style selector chips
- A "Create My Story" button

### 5.3 — Create your first story

1. In the theme box, type: `a brave little dragon who dreams of going to the moon`
2. Character Name: `Ember`
3. Character Appearance: `a small, friendly green dragon with big orange eyes and tiny purple wings`
4. Select "Watercolor" art style
5. Click **"📚 Create My Story"**
6. Wait 30-60 seconds (Gemini is generating text + images)
7. You should see a beautiful illustrated storybook appear!

### 5.4 — Test the edit feature

After a story is generated:
1. Scroll down to the "Edit Your Story" panel
2. Type: `Make the dragon purple instead of green`
3. Click "Apply Edit"
4. Wait for the updated story with new illustrations

---

## STEP 6: Deploy to Google Cloud Run

### 6.1 — Make sure gcloud CLI is installed and authenticated

```bash
gcloud auth login
gcloud config set project storyforge
```

This opens a browser for Google account authentication.

### 6.2 — Enable required APIs

```bash
gcloud services enable \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com \
    firestore.googleapis.com \
    texttospeech.googleapis.com
```

### 6.3 — Deploy using the automated script

```bash
cd ..  # Go to project root (StoryForge/)
chmod +x deploy.sh
export GEMINI_API_KEY=your-api-key-here
./deploy.sh
```

### 6.4 — OR deploy manually (if you prefer)

```bash
cd backend
gcloud run deploy storyforge-api \
    --source . \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars "GEMINI_API_KEY=your-key-here" \
    --memory 1Gi \
    --cpu 2 \
    --max-instances 10 \
    --timeout 300
```

It will ask:
- "Allow unauthenticated invocations?" → **Yes** (so judges can test it)

### 6.5 — Get your service URL

After deployment, you'll see:
```
Service URL: https://storyforge-api-xxxxx-uc.a.run.app
```

**Save this URL!** You'll need it for:
- The frontend configuration
- Your Devpost submission
- The demo video

### 6.6 — Test the deployed API

```bash
curl https://storyforge-api-xxxxx-uc.a.run.app/health
```

Should return: `{"status":"healthy","version":"1.0.0"}`

### 6.7 — Record GCP Proof Video (REQUIRED for submission)

1. Open Google Cloud Console: https://console.cloud.google.com
2. Navigate to **Cloud Run** (left menu → Cloud Run)
3. Click on your `storyforge-api` service
4. Start a screen recording (use OBS, QuickTime, or Loom)
5. Show:
   - The service name and region
   - The service URL
   - The "Logs" tab (click it, show recent logs)
   - The "Revisions" tab showing the deployment
6. Stop recording — this is your GCP proof video (keep it under 1 minute)

---

## STEP 7: Deploy Frontend to Firebase Hosting

### 7.1 — Install Firebase CLI

```bash
npm install -g firebase-tools
firebase login
```

### 7.2 — Initialize Firebase in the project root

```bash
cd StoryForge  # project root
firebase init hosting
```

When prompted:
- **Project:** Select your `storyforge` project
- **Public directory:** `frontend`
- **Single-page app?** Yes
- **Overwrite index.html?** No

### 7.3 — Update the API URL in the frontend

Open `frontend/index.html` and find this line:

```javascript
const API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:8000'
    : '';
```

Change it to:

```javascript
const API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:8000'
    : 'https://storyforge-api-xxxxx-uc.a.run.app';  // YOUR Cloud Run URL
```

### 7.4 — Deploy

```bash
firebase deploy --only hosting
```

You'll get a URL like: `https://storyforge-xxxxx.web.app`

---

## STEP 8: Write the Blog Post (+0.6 Bonus Points!)

### 8.1 — Go to dev.to or Medium

1. Create an account if you don't have one
2. Click "Write a post" / "New Story"

### 8.2 — Write the post

**Title:** "Building StoryForge: An AI Storybook Creator with Gemini's Interleaved Output"

**Must include this line** (required by rules):
> *"I created this content for the purposes of entering the Gemini Live Agent Challenge hackathon."*

**Suggested outline:**
1. Introduction — What is StoryForge?
2. The Problem — Personalized stories for kids are hard
3. Why Gemini's Interleaved Output — text + images in one response
4. Architecture — Cloud Run, Gemini API, FastAPI
5. Key Technical Decisions — character consistency, prompt engineering
6. Challenges & Learnings
7. Future Plans

### 8.3 — Share on social media

Post on Twitter/X, LinkedIn with hashtag: **#GeminiLiveAgentChallenge**

---

## STEP 9: Join GDG (+0.2 Bonus Points!)

1. Go to: https://gdg.community.dev/
2. Click "Sign In" (use your Google account)
3. Find a GDG chapter near you (or join any chapter)
4. Click "Join"
5. Go to your profile and copy the public profile URL
6. You'll paste this in the Devpost submission

---

## STEP 10: Record the Demo Video (< 4 Minutes)

### 10.1 — Tools

Use **OBS Studio** (free) or **Loom** (free tier). Record at 1920x1080.

### 10.2 — Script (follow this exactly)

**[0:00–0:25] THE HOOK**
- Face camera or voiceover
- "Every parent knows the challenge of finding a fresh, engaging bedtime story that's personal to their child. What if AI could create a fully illustrated storybook, unique to YOUR child, in under a minute?"

**[0:25–0:45] THE SOLUTION**
- Switch to app screen
- "Meet StoryForge — a Creative Storyteller agent powered by Gemini's interleaved output. It doesn't just write stories. It generates narrative text and custom illustrations woven together in a single, seamless response."

**[0:45–2:30] LIVE DEMO**
- Type in a story prompt (have it ready to paste for speed)
- Show the loading state
- Show the generated story with illustrations appearing
- Scroll through 3-4 scenes showing text + images
- Type an edit: "Make the dragon purple" → show the updated story
- Show character consistency across scenes

**[2:30–3:15] ARCHITECTURE**
- Show the architecture diagram
- Quick mention: "Gemini interleaved output via GenAI SDK, FastAPI on Cloud Run, Firestore for session management"
- Flash GCP console (Cloud Run service running)

**[3:15–3:50] IMPACT**
- "StoryForge transforms bedtime into creative bonding. Every child gets a story that's truly theirs."
- "This demonstrates how Gemini's multimodal capabilities move us beyond static chatbots into immersive creative experiences."

**[3:50–4:00] CLOSE**
- Show StoryForge logo/title
- "Built for the Gemini Live Agent Challenge. Links in description."

### 10.3 — Upload to YouTube

1. Go to YouTube Studio → Upload
2. Set as **Public** (required)
3. Add title: "StoryForge — AI Illustrated Storybook Creator | Gemini Live Agent Challenge"
4. Copy the YouTube URL

---

## STEP 11: Submit on Devpost (by March 16, 5:00 PM PDT)

Go to: https://geminiliveagentchallenge.devpost.com/

### Fill in ALL required fields:

| Field | What to Enter |
|-------|---------------|
| **Project name** | StoryForge |
| **Category** | Creative Storyteller |
| **Tagline** | AI-powered illustrated storybooks using Gemini's interleaved output |
| **Description** | Your full text description (problem, solution, tech, learnings) |
| **Video URL** | Your YouTube link |
| **GitHub URL** | https://github.com/Mohamed21882/StoryForge |
| **GCP Proof** | Upload your GCP console screen recording |
| **Architecture Diagram** | Upload in the image carousel |
| **Blog Post URL** | Your Medium/dev.to link (bonus) |
| **GDG Profile** | Your GDG community profile URL (bonus) |

### Hit Submit!

---

## Quick Reference: Key URLs

| What | URL |
|------|-----|
| Devpost submission | https://geminiliveagentchallenge.devpost.com/ |
| GCP Credits form | https://forms.gle/rKNPXA1o6XADvQGb7 |
| GDG signup | https://gdg.community.dev/ |
| Gemini API docs | https://ai.google.dev/gemini-api/docs |
| GenAI SDK docs | https://googleapis.github.io/python-genai/ |
| Cloud Run docs | https://cloud.google.com/run/docs |
| Your repo | https://github.com/Mohamed21882/StoryForge |
