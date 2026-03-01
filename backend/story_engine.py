"""
StoryForge — Story Engine
==========================
Core engine that generates illustrated stories using Gemini's
interleaved text + image output capability.
"""

import os
import uuid
import base64
import logging
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class StoryScene:
    """A single scene in a story: narrative text + illustration."""
    scene_number: int
    title: str
    narrative: str
    image_base64: Optional[str] = None
    image_mime_type: str = "image/png"


@dataclass
class Story:
    """A complete generated story."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    theme: str = ""
    scenes: list[StoryScene] = field(default_factory=list)
    character_description: str = ""
    age_range: str = "4-7"
    art_style: str = "warm watercolor children's book illustration"
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "theme": self.theme,
            "scenes": [
                {
                    "scene_number": s.scene_number,
                    "title": s.title,
                    "narrative": s.narrative,
                    "image_base64": s.image_base64,
                    "image_mime_type": s.image_mime_type,
                }
                for s in self.scenes
            ],
            "character_description": self.character_description,
            "age_range": self.age_range,
            "art_style": self.art_style,
            "created_at": self.created_at,
        }


# ---------------------------------------------------------------------------
# Story Engine
# ---------------------------------------------------------------------------

class StoryEngine:
    """
    Generates illustrated stories using Gemini's interleaved output.

    Key capability: Gemini returns text and images woven together in a
    single response — no separate image generation calls needed.
    """

    # The system instruction that shapes Gemini into a story creator
    SYSTEM_INSTRUCTION = """You are StoryForge, a world-class children's storybook creator. 
You are both an author and an illustrator. When you create stories, you seamlessly 
weave narrative text and illustrations together.

CRITICAL RULES:
1. Every story has exactly {num_scenes} scenes.
2. For EACH scene, you MUST output:
   - A scene title (short, evocative)
   - A narrative paragraph (2-4 sentences, age-appropriate for {age_range} year olds)
   - An illustration for that scene
3. MAINTAIN CHARACTER CONSISTENCY: Use the EXACT same character descriptions 
   for every illustration. Characters must look the same in every scene.
4. Art style: {art_style}
5. Keep language simple, warm, and engaging for children.
6. Each story should have a clear beginning, middle, and satisfying end.
7. Include gentle life lessons (kindness, courage, friendship, curiosity).

CHARACTER CONSISTENCY TECHNIQUE:
When generating illustrations, always include the full character description 
in your internal visualization. For example, if the main character is 
"a small green dragon with big orange eyes and tiny purple wings," 
include that EXACT description in every illustration prompt.
"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is required")

        self.client = genai.Client(api_key=self.api_key)
        self.model = "gemini-2.5-flash-image"

        # Active chat sessions for multi-turn editing (story_id -> chat)
        self._chat_sessions: dict[str, genai.chats.Chat] = {}

    def _build_system_instruction(
        self,
        num_scenes: int = 5,
        age_range: str = "4-7",
        art_style: str = "warm watercolor children's book illustration",
    ) -> str:
        return self.SYSTEM_INSTRUCTION.format(
            num_scenes=num_scenes,
            age_range=age_range,
            art_style=art_style,
        )

    def _parse_response(self, response) -> tuple[list[str], list[dict]]:
        """
        Parse a Gemini response into text parts and image parts.

        Returns:
            (text_parts, image_parts) where image_parts have
            'data' (base64) and 'mime_type'.
        """
        text_parts = []
        image_parts = []

        for part in response.candidates[0].content.parts:
            if part.text is not None:
                text_parts.append(part.text)
            elif part.inline_data is not None:
                image_parts.append({
                    "data": base64.b64encode(part.inline_data.data).decode("utf-8"),
                    "mime_type": part.inline_data.mime_type or "image/png",
                })

        return text_parts, image_parts

    def _assemble_story(
        self,
        text_parts: list[str],
        image_parts: list[dict],
        theme: str,
        character_description: str,
        age_range: str,
        art_style: str,
    ) -> Story:
        """
        Assemble text and image parts into a structured Story object.

        The interleaved output alternates between text and images.
        We pair them up into scenes.
        """
        story = Story(
            theme=theme,
            character_description=character_description,
            age_range=age_range,
            art_style=art_style,
        )

        # Combine all text into one block, then split by scene markers
        full_text = "\n".join(text_parts)

        # Try to extract a story title from the first text part
        lines = full_text.strip().split("\n")
        for line in lines:
            cleaned = line.strip().strip("#").strip("*").strip()
            if cleaned and len(cleaned) < 100:
                story.title = cleaned
                break

        if not story.title:
            story.title = f"A Story About {theme.title()}"

        # Split text into scene blocks
        # Gemini typically outputs scene headers like "Scene 1:" or "**Scene 1:**"
        scene_texts = []
        current_scene_text = []

        for line in lines:
            stripped = line.strip().lower()
            # Detect scene boundaries
            is_scene_header = any(
                marker in stripped
                for marker in ["scene 1", "scene 2", "scene 3", "scene 4", "scene 5",
                               "scene 6", "scene 7", "scene 8",
                               "**scene", "## scene", "### scene",
                               "page 1", "page 2", "page 3", "page 4", "page 5"]
            )

            if is_scene_header and current_scene_text:
                scene_texts.append("\n".join(current_scene_text))
                current_scene_text = [line]
            else:
                current_scene_text.append(line)

        if current_scene_text:
            scene_texts.append("\n".join(current_scene_text))

        # If scene splitting didn't work well, just use the text parts directly
        if len(scene_texts) <= 1 and len(text_parts) > 1:
            scene_texts = text_parts

        # Pair text with images to create scenes
        num_scenes = max(len(scene_texts), len(image_parts))
        for i in range(num_scenes):
            scene = StoryScene(
                scene_number=i + 1,
                title=f"Scene {i + 1}",
                narrative=scene_texts[i].strip() if i < len(scene_texts) else "",
                image_base64=image_parts[i]["data"] if i < len(image_parts) else None,
                image_mime_type=image_parts[i]["mime_type"] if i < len(image_parts) else "image/png",
            )

            # Try to extract scene title from the narrative
            scene_lines = scene.narrative.split("\n")
            for sl in scene_lines:
                cleaned = sl.strip().strip("#").strip("*").strip(":").strip()
                if cleaned and len(cleaned) < 80 and "scene" not in cleaned.lower()[:10]:
                    scene.title = cleaned
                    break

            story.scenes.append(scene)

        return story

    async def generate_story(
        self,
        theme: str,
        character_name: str = "",
        character_traits: str = "",
        num_scenes: int = 5,
        age_range: str = "4-7",
        art_style: str = "warm watercolor children's book illustration",
        custom_instructions: str = "",
    ) -> Story:
        """
        Generate a complete illustrated story.

        Args:
            theme: The story theme (e.g., "a dragon who wants to be an astronaut")
            character_name: Optional main character name
            character_traits: Optional character description for consistency
            num_scenes: Number of scenes (3-8)
            age_range: Target age range
            art_style: Illustration style description
            custom_instructions: Any additional user instructions

        Returns:
            A Story object with interleaved text and images
        """
        num_scenes = max(3, min(8, num_scenes))  # Clamp to 3-8

        # Build character description for consistency
        char_desc = ""
        if character_name and character_traits:
            char_desc = f"The main character is {character_name}, who is {character_traits}."
        elif character_name:
            char_desc = f"The main character is named {character_name}."

        # Build the user prompt
        prompt = f"""Create a children's storybook with exactly {num_scenes} illustrated scenes.

Story theme: {theme}
{f"Main character: {char_desc}" if char_desc else ""}
{f"Additional instructions: {custom_instructions}" if custom_instructions else ""}

Remember: Generate an illustration for EVERY scene. The illustrations must be in 
{art_style} style. Maintain perfect character consistency across all illustrations.

Begin the story now."""

        system_instruction = self._build_system_instruction(
            num_scenes=num_scenes,
            age_range=age_range,
            art_style=art_style,
        )

        logger.info(f"Generating story: theme='{theme}', scenes={num_scenes}")

        # --- Make the Gemini API call ---
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                system_instruction=system_instruction,
                temperature=0.9,  # Creative but not chaotic
                max_output_tokens=8192,
            ),
        )

        # Parse and assemble
        text_parts, image_parts = self._parse_response(response)

        logger.info(f"Response: {len(text_parts)} text parts, {len(image_parts)} images")

        story = self._assemble_story(
            text_parts=text_parts,
            image_parts=image_parts,
            theme=theme,
            character_description=char_desc,
            age_range=age_range,
            art_style=art_style,
        )

        # Create a chat session for future edits
        chat = self.client.chats.create(
            model=self.model,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                system_instruction=system_instruction,
                temperature=0.9,
            ),
        )
        # Seed the chat with the original request and response so edits have context
        # (The chat object tracks conversation history automatically after first message)
        self._chat_sessions[story.id] = {
            "theme": theme,
            "char_desc": char_desc,
            "art_style": art_style,
            "age_range": age_range,
            "num_scenes": num_scenes,
        }

        return story

    async def refine_story(
        self,
        story_id: str,
        edit_instruction: str,
        original_story: Optional[Story] = None,
    ) -> Story:
        """
        Refine/edit an existing story using multi-turn conversation.

        Args:
            story_id: The ID of the story to edit
            edit_instruction: What to change (e.g., "Make the dragon purple")
            original_story: The original story for context

        Returns:
            Updated Story object
        """
        session_meta = self._chat_sessions.get(story_id)
        if not session_meta:
            raise ValueError(f"No active session for story {story_id}. Generate a story first.")

        # Build context-aware edit prompt
        prompt = f"""Edit the story based on this request: {edit_instruction}

IMPORTANT RULES FOR EDITING:
1. Regenerate ALL illustrations to reflect the changes.
2. Maintain the same number of scenes ({session_meta['num_scenes']}).
3. Keep character consistency — update ALL scenes, not just one.
4. Keep the same art style: {session_meta['art_style']}
5. Return the COMPLETE updated story with all scenes and illustrations.

Apply the edit now and return the full updated story."""

        # Use a fresh generate_content call with full context
        system_instruction = self._build_system_instruction(
            num_scenes=session_meta["num_scenes"],
            age_range=session_meta["age_range"],
            art_style=session_meta["art_style"],
        )

        # Include original story summary for context
        original_context = ""
        if original_story:
            scene_summaries = []
            for s in original_story.scenes:
                scene_summaries.append(f"Scene {s.scene_number}: {s.narrative[:150]}")
            original_context = (
                f"\n\nORIGINAL STORY CONTEXT:\n"
                f"Theme: {original_story.theme}\n"
                f"Character: {original_story.character_description}\n"
                f"Scenes:\n" + "\n".join(scene_summaries)
            )

        full_prompt = prompt + original_context

        response = self.client.models.generate_content(
            model=self.model,
            contents=full_prompt,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                system_instruction=system_instruction,
                temperature=0.9,
                max_output_tokens=8192,
            ),
        )

        text_parts, image_parts = self._parse_response(response)

        updated_story = self._assemble_story(
            text_parts=text_parts,
            image_parts=image_parts,
            theme=session_meta["theme"],
            character_description=session_meta["char_desc"],
            age_range=session_meta["age_range"],
            art_style=session_meta["art_style"],
        )
        updated_story.id = story_id  # Keep the same ID

        return updated_story
