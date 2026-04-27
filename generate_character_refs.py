#!/usr/bin/env python3
"""
Generate Character Reference Images for CyberLeo
Creates consistent reference images for each character using Hugging Face.
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from characters import CHARACTERS, get_character_visual_prompt

load_dotenv()

# Output directory
OUTPUT_DIR = Path("/home/sysadmin/cyberleo-website/frontend/public/images/characters")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Hugging Face setup
HF_TOKEN = os.getenv("HF_TOKEN")
HF_MODEL = "black-forest-labs/FLUX.1-schnell"


def create_character_reference_prompt(char_id: str) -> str:
    """Create a detailed prompt for character reference image"""
    char = CHARACTERS.get(char_id)
    if not char:
        return ""

    # Build detailed prompt for reference sheet
    prompt = f"""Character reference sheet for "{char.name}" - a {char.species}.

STYLE: Pixar/Disney 3D animation, high quality CGI, professional character design.
BACKGROUND: Clean white/light gray gradient background, studio lighting.
COMPOSITION: Full body character portrait, centered, facing slightly to the right.

CHARACTER DETAILS:
{char.visual_description}

ACCESSORIES:
{chr(10).join(['- ' + acc for acc in char.accessories])}

EXPRESSION: {char.expression}

LIGHTING: Soft studio lighting, rim light on edges, subsurface scattering on fur/skin.
QUALITY: Ultra detailed, 4K quality, professional character design sheet.

The character should look friendly, approachable, and suitable for children's content.
NO text, NO labels, NO watermarks. Just the character on a clean background."""

    return prompt


def generate_character_image(char_id: str):
    """Generate reference image for a single character"""
    if not HF_TOKEN:
        print("Error: HF_TOKEN not found in environment")
        return False

    client = InferenceClient(token=HF_TOKEN)
    char = CHARACTERS.get(char_id)

    if not char:
        print(f"Character not found: {char_id}")
        return False

    output_path = OUTPUT_DIR / f"{char_id}.jpg"

    print(f"\n{'='*60}")
    print(f"Generating: {char.name}")
    print(f"Output: {output_path}")
    print(f"{'='*60}")

    prompt = create_character_reference_prompt(char_id)
    print(f"Prompt length: {len(prompt)} chars")

    try:
        # Generate image
        image = client.text_to_image(
            prompt[:2000],  # Truncate if needed
            model=HF_MODEL,
            width=1024,
            height=1024  # Square for character reference
        )

        # Save image
        image.save(output_path, "JPEG", quality=95)
        print(f"✅ Saved: {output_path} ({output_path.stat().st_size} bytes)")
        return True

    except Exception as e:
        print(f"❌ Error generating {char_id}: {e}")
        return False


def generate_all_characters():
    """Generate reference images for all characters"""
    print("\n🦁 CyberLeo Character Reference Generator 🦁")
    print("=" * 60)
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Model: {HF_MODEL}")
    print(f"Characters: {len(CHARACTERS)}")
    print("=" * 60)

    success_count = 0
    for char_id in CHARACTERS:
        if generate_character_image(char_id):
            success_count += 1
        # Small delay to avoid rate limiting
        import time
        time.sleep(2)

    print(f"\n{'='*60}")
    print(f"COMPLETED: {success_count}/{len(CHARACTERS)} characters generated")
    print(f"{'='*60}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Generate specific character
        char_id = sys.argv[1]
        generate_character_image(char_id)
    else:
        # Generate all characters
        generate_all_characters()
