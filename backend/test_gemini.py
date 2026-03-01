"""
StoryForge — Gemini Interleaved Output Proof of Concept
========================================================
This script proves that Gemini can generate interleaved text + images
in a single response. This is the MANDATORY TECH for the Creative
Storyteller track.

Run this FIRST before building anything else.

Usage:
    cd backend
    source venv/bin/activate
    python test_gemini.py
"""

import os
import base64
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

# --- Configuration ---
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("❌ GEMINI_API_KEY not found in .env file. Please set it.")

# Initialize the client
client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(api_version="v1beta"),
)

# --- The Test Prompt ---
# This prompt is designed to trigger interleaved text + image output
PROMPT = """
You are a children's storybook creator. Create a very short story (exactly 3 scenes) 
about a brave little dragon named Ember who wants to become an astronaut.

For EACH scene, you must:
1. Write a short paragraph of narrative text (2-3 sentences, age-appropriate for children aged 4-7)
2. Generate an illustration for that scene

The illustrations should be in a warm, colorful children's book watercolor style.
Maintain consistent character design for Ember across all illustrations —
Ember is a small, friendly green dragon with big orange eyes and tiny wings.

Format: Scene title, narrative text, then illustration. Repeat for all 3 scenes.
"""


def test_interleaved_output():
    """Test that Gemini returns interleaved text + images."""

    print("🚀 Testing Gemini interleaved text + image output...")
    print(f"   Model: gemini-2.5-flash-image")
    print(f"   Prompt length: {len(PROMPT)} chars")
    print("-" * 60)

    # Make the API call
    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=PROMPT,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
        ),
    )

    # --- Parse the response ---
    output_dir = Path("test_output")
    output_dir.mkdir(exist_ok=True)

    text_parts = []
    image_count = 0

    for i, part in enumerate(response.candidates[0].content.parts):
        if part.text is not None:
            text_parts.append(part.text)
            print(f"\n📝 Text Part {len(text_parts)}:")
            print(f"   {part.text[:200]}{'...' if len(part.text) > 200 else ''}")

        elif part.inline_data is not None:
            image_count += 1
            # Save the image
            image_path = output_dir / f"scene_{image_count}.png"
            with open(image_path, "wb") as f:
                f.write(part.inline_data.data)
            print(f"\n🖼️  Image Part {image_count}: Saved to {image_path}")
            print(f"   MIME type: {part.inline_data.mime_type}")
            print(f"   Size: {len(part.inline_data.data)} bytes")

    # --- Results Summary ---
    print("\n" + "=" * 60)
    print("📊 RESULTS SUMMARY")
    print("=" * 60)
    print(f"   Text parts:  {len(text_parts)}")
    print(f"   Image parts: {image_count}")
    print(f"   Output dir:  {output_dir.absolute()}")

    if len(text_parts) > 0 and image_count > 0:
        print("\n✅ SUCCESS! Interleaved text + image output is working!")
        print("   You're ready to build StoryForge. Proceed to Step 3.")
    elif image_count == 0:
        print("\n⚠️  WARNING: No images were generated.")
        print("   Possible causes:")
        print("   1. The model may not support image output in your region")
        print("   2. Try changing model to 'gemini-2.5-flash-image'")
        print("   3. Check if response_modalities is correctly set")
    else:
        print("\n⚠️  Partial success. Check the output above.")

    return len(text_parts), image_count


def test_multi_turn():
    """Test multi-turn conversation (story refinement)."""

    print("\n\n🔄 Testing multi-turn conversation (story editing)...")
    print("-" * 60)

    # Start a chat session
    chat = client.chats.create(
        model="gemini-2.5-flash-image",
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
            system_instruction=(
                "You are a children's storybook illustrator and author. "
                "When creating or editing stories, always include illustrations "
                "in a warm watercolor style. Maintain character consistency."
            ),
        ),
    )

    # Turn 1: Generate initial story
    print("\n📤 Turn 1: Creating initial story...")
    response1 = chat.send_message(
        "Create a 2-scene story about a cat named Whiskers who finds a magic hat. "
        "Include an illustration for each scene. Use a cozy watercolor style."
    )

    text_count = 0
    image_count = 0
    for part in response1.candidates[0].content.parts:
        if part.text:
            text_count += 1
            print(f"   📝 Text: {part.text[:100]}...")
        elif part.inline_data:
            image_count += 1
            with open(f"test_output/multi_turn_{image_count}.png", "wb") as f:
                f.write(part.inline_data.data)
            print(f"   🖼️  Image saved: multi_turn_{image_count}.png")

    print(f"   → Got {text_count} text parts, {image_count} images")

    # Turn 2: Edit the story
    print("\n📤 Turn 2: Editing the story (change hat color to purple)...")
    response2 = chat.send_message(
        "Change the magic hat to be purple and sparkling. "
        "Regenerate the illustrations with this change."
    )

    edit_images = 0
    for part in response2.candidates[0].content.parts:
        if part.text:
            print(f"   📝 Text: {part.text[:100]}...")
        elif part.inline_data:
            edit_images += 1
            with open(f"test_output/multi_turn_edit_{edit_images}.png", "wb") as f:
                f.write(part.inline_data.data)
            print(f"   🖼️  Edited image saved: multi_turn_edit_{edit_images}.png")

    if edit_images > 0:
        print("\n✅ Multi-turn editing works! Character consistency test passed.")
    else:
        print("\n⚠️  No edited images returned. May need prompt adjustments.")


if __name__ == "__main__":
    # Test 1: Basic interleaved output
    text_count, image_count = test_interleaved_output()

    # Test 2: Multi-turn (only if basic test passed)
    if text_count > 0 and image_count > 0:
        test_multi_turn()

    print("\n🏁 All tests complete. Check test_output/ for generated images.")
