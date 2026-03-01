"""
StoryForge — FastAPI Backend
==============================
REST API that exposes story generation, editing, and narration.
Deployed on Google Cloud Run.
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

from story_engine import StoryEngine

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("storyforge")

# ---------------------------------------------------------------------------
# In-memory story store (swap for Firestore in production — see Step 5)
# ---------------------------------------------------------------------------
story_store: dict = {}

# ---------------------------------------------------------------------------
# App Lifecycle
# ---------------------------------------------------------------------------
engine: Optional[StoryEngine] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine
    logger.info("🚀 Starting StoryForge backend...")
    engine = StoryEngine()
    logger.info("✅ StoryEngine initialized")
    yield
    logger.info("👋 Shutting down StoryForge backend")


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="StoryForge API",
    description="AI-powered illustrated storybook generator using Gemini's interleaved output",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://*.web.app",         # Firebase Hosting
        "https://*.firebaseapp.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Request / Response Models
# ---------------------------------------------------------------------------

class StoryRequest(BaseModel):
    """Request body for generating a new story."""
    theme: str = Field(
        ...,
        description="The story theme or prompt",
        examples=["a brave little dragon who wants to become an astronaut"],
    )
    character_name: str = Field(
        default="",
        description="Main character name",
        examples=["Ember"],
    )
    character_traits: str = Field(
        default="",
        description="Character appearance/personality for visual consistency",
        examples=["a small, friendly green dragon with big orange eyes and tiny purple wings"],
    )
    num_scenes: int = Field(
        default=5,
        ge=3,
        le=8,
        description="Number of story scenes (3-8)",
    )
    age_range: str = Field(
        default="4-7",
        description="Target age range",
        examples=["4-7", "6-9", "3-5"],
    )
    art_style: str = Field(
        default="warm watercolor children's book illustration",
        description="Illustration art style",
    )
    custom_instructions: str = Field(
        default="",
        description="Any additional instructions for the story",
    )


class RefineRequest(BaseModel):
    """Request body for editing/refining an existing story."""
    edit_instruction: str = Field(
        ...,
        description="What to change in the story",
        examples=["Make the dragon purple instead of green", "Add a friendly robot sidekick"],
    )


class StoryResponse(BaseModel):
    """The complete story response."""
    id: str
    title: str
    theme: str
    character_description: str
    age_range: str
    art_style: str
    created_at: str
    scenes: list[dict]


class HealthResponse(BaseModel):
    status: str
    version: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint — also proves the service is running on Cloud Run."""
    return HealthResponse(status="healthy", version="1.0.0")


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="healthy", version="1.0.0")


@app.post("/api/story/create", response_model=StoryResponse)
async def create_story(request: StoryRequest):
    """
    Generate a new illustrated story.

    This is the core endpoint. It calls Gemini with interleaved output
    to generate text + images in a single response.
    """
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not initialized")

    try:
        logger.info(f"Creating story: theme='{request.theme}'")

        story = await engine.generate_story(
            theme=request.theme,
            character_name=request.character_name,
            character_traits=request.character_traits,
            num_scenes=request.num_scenes,
            age_range=request.age_range,
            art_style=request.art_style,
            custom_instructions=request.custom_instructions,
        )

        # Store the story
        story_store[story.id] = story
        logger.info(f"Story created: id={story.id}, scenes={len(story.scenes)}")

        return StoryResponse(**story.to_dict())

    except Exception as e:
        logger.error(f"Story generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Story generation failed: {str(e)}",
        )


@app.post("/api/story/{story_id}/refine", response_model=StoryResponse)
async def refine_story(story_id: str, request: RefineRequest):
    """
    Refine/edit an existing story.

    Uses multi-turn conversation to maintain context and character consistency.
    """
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not initialized")

    original_story = story_store.get(story_id)
    if not original_story:
        raise HTTPException(status_code=404, detail=f"Story {story_id} not found")

    try:
        logger.info(f"Refining story {story_id}: '{request.edit_instruction}'")

        updated_story = await engine.refine_story(
            story_id=story_id,
            edit_instruction=request.edit_instruction,
            original_story=original_story,
        )

        # Update the store
        story_store[story_id] = updated_story
        logger.info(f"Story refined: id={story_id}, scenes={len(updated_story.scenes)}")

        return StoryResponse(**updated_story.to_dict())

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Story refinement failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Story refinement failed: {str(e)}",
        )


@app.get("/api/story/{story_id}", response_model=StoryResponse)
async def get_story(story_id: str):
    """Retrieve a previously generated story."""
    story = story_store.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail=f"Story {story_id} not found")
    return StoryResponse(**story.to_dict())


# ---------------------------------------------------------------------------
# Run (for local development)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info",
    )
