"""
Image Handler Module
Generates contextual images for articles using OpenAI DALL-E
Uses Hugging Face for CyberLeo stories (free tier)
Falls back to Pexels API for stock photos
"""
import asyncio
import aiohttp
import logging
import os
import random
import io
from pathlib import Path
from typing import Optional
from datetime import datetime
from openai import AsyncOpenAI
from huggingface_hub import InferenceClient
from config import config

logger = logging.getLogger(__name__)

# Pexels API (fallback)
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
# Hugging Face token for free image generation
HF_TOKEN = os.getenv("HF_TOKEN", "")


class ImageHandler:
    """Handles image generation and downloading for articles"""

    # Hugging Face model for free image generation
    HF_MODEL = "black-forest-labs/FLUX.1-schnell"  # Fast, free tier compatible

    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.openai_client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
        # Hugging Face client - uses free tier with token for better rate limits
        self.hf_client = InferenceClient(token=HF_TOKEN) if HF_TOKEN else None

    async def __aenter__(self):
        headers = {"User-Agent": "ArticleGenerator/1.0"}
        if PEXELS_API_KEY:
            headers["Authorization"] = PEXELS_API_KEY

        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=120),
            headers=headers
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_article_image(self, article_slug: str, image_prompt: str) -> Optional[str]:
        """Get a contextual image for the article and return the path"""
        # Create directory for article images
        article_dir = config.UPLOADS_DIR / article_slug
        article_dir.mkdir(parents=True, exist_ok=True)

        image_path = article_dir / "cover.jpg"

        # PRIORITÀ 1: Hugging Face (free tier)
        logger.info(f"🤗 Generating image with Hugging Face for: {article_slug}")
        success = await self._generate_with_huggingface(image_prompt, image_path, width=1792, height=1024)

        # PRIORITÀ 2: Pollinations.ai (100% free, contextual)
        if not success:
            logger.info(f"🌸 Trying Pollinations.ai for: {article_slug}")
            success = await self._generate_with_pollinations(image_prompt, image_path, width=1792, height=1024)

        # PRIORITÀ 3: DALL-E (paid)
        if not success:
            logger.info(f"🎨 Trying DALL-E for: {article_slug}")
            success = await self._generate_with_dalle(image_prompt, image_path)

        # PRIORITÀ 4: Pexels (stock photos, contestuali)
        if not success and PEXELS_API_KEY:
            logger.info("📸 Trying Pexels stock photos...")
            success = await self._download_from_pexels(image_prompt, image_path)

        # NO PIÙ PICSUM! Le immagini casuali non sono contestuali
        # Se tutto fallisce, meglio nessuna immagine che una fuori contesto

        if success:
            # Return relative path for database
            return f"/uploads/articles/{article_slug}/cover.jpg"

        logger.warning(f"❌ Failed to get contextual image for {article_slug} - all providers failed")
        return None

    async def get_cyberleo_image(self, article_slug: str, image_prompt: str) -> Optional[str]:
        """Get a CyberLeo story image and save to CyberLeo portal.

        Uses Hugging Face (free) first, DALL-E as fallback.
        NOTE: Per CyberLeo NON usiamo Pexels/Picsum come fallback perché
        le immagini casuali non sono contestuali alla storia per bambini.
        """
        # Create directory for CyberLeo images
        config.CYBERLEO_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        article_dir = config.CYBERLEO_UPLOADS_DIR / article_slug
        article_dir.mkdir(parents=True, exist_ok=True)

        image_path = article_dir / "cover.jpg"

        # PRIORITÀ 1: Hugging Face (free tier)
        logger.info(f"🤗 Generating CyberLeo cover with Hugging Face for: {article_slug}")
        success = await self._generate_with_huggingface(image_prompt, image_path, width=1024, height=576)

        if not success:
            # PRIORITÀ 2: Pollinations.ai (100% free!)
            logger.info(f"🌸 Trying Pollinations.ai for CyberLeo cover: {article_slug}")
            success = await self._generate_with_pollinations(image_prompt, image_path, width=1024, height=576)

        if not success:
            # PRIORITÀ 3: DALL-E (paid fallback)
            logger.info(f"🔄 Falling back to DALL-E for CyberLeo cover: {article_slug}")
            success = await self._generate_with_dalle(image_prompt, image_path)

        if success:
            # Return relative path for CyberLeo portal
            return f"/uploads/stories/{article_slug}/cover.jpg"

        # NO FALLBACK: Per CyberLeo preferiamo usare scene_1 piuttosto che foto casuali
        logger.warning(f"Image generation failed for CyberLeo cover. Caller should use scene_1 as fallback.")
        return None

    async def generate_cyberleo_scene_images(self, article_slug: str, scenes: list) -> list:
        """Generate scene images for a CyberLeo story"""
        if not scenes:
            return []

        # Create directory for CyberLeo images
        config.CYBERLEO_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        article_dir = config.CYBERLEO_UPLOADS_DIR / article_slug
        article_dir.mkdir(parents=True, exist_ok=True)

        generated_images = []

        for scene in scenes:
            scene_num = scene.scene_number if hasattr(scene, 'scene_number') else scene.get('scene_number', 1)
            image_prompt = scene.image_prompt if hasattr(scene, 'image_prompt') else scene.get('image_prompt', '')

            if not image_prompt:
                continue

            image_path = article_dir / f"scene_{scene_num}.jpg"
            logger.info(f"Generating scene {scene_num} for {article_slug}")

            # Generate with DALL-E (direct prompt, already formatted for Pixar style)
            success = await self._generate_scene_with_dalle(image_prompt, image_path)

            if success:
                relative_path = f"/uploads/stories/{article_slug}/scene_{scene_num}.jpg"
                generated_images.append({
                    'scene_number': scene_num,
                    'path': relative_path
                })
                logger.info(f"Scene {scene_num} generated: {relative_path}")
            else:
                logger.warning(f"Failed to generate scene {scene_num} for {article_slug}")

        return generated_images

    async def generate_single_scene_image(self, slug: str, scene) -> Optional[str]:
        """
        Generate a single scene image for a CyberLeo story.
        Used by StoryValidator to regenerate missing images.

        Args:
            slug: Story slug
            scene: StoryScene object with scene_number and image_prompt

        Returns:
            Relative path to generated image, or None if failed
        """
        # Create directory for CyberLeo images
        config.CYBERLEO_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        article_dir = config.CYBERLEO_UPLOADS_DIR / slug
        article_dir.mkdir(parents=True, exist_ok=True)

        scene_num = scene.scene_number if hasattr(scene, 'scene_number') else scene.get('scene_number', 1)
        image_prompt = scene.image_prompt if hasattr(scene, 'image_prompt') else scene.get('image_prompt', '')

        if not image_prompt:
            logger.warning(f"No image prompt for scene {scene_num}")
            return None

        image_path = article_dir / f"scene_{scene_num}.jpg"
        logger.info(f"🎨 Regenerating scene {scene_num} for {slug}")

        # Generate with DALL-E
        success = await self._generate_scene_with_dalle(image_prompt, image_path)

        if success:
            relative_path = f"/uploads/stories/{slug}/scene_{scene_num}.jpg"
            logger.info(f"✅ Scene {scene_num} regenerated: {relative_path}")
            return relative_path
        else:
            logger.error(f"❌ Failed to regenerate scene {scene_num} for {slug}")
            return None

    async def _generate_scene_with_dalle(self, prompt: str, save_path: Path) -> bool:
        """
        Generate scene image - cascade through free options first:
        1. Hugging Face (free tier with quota)
        2. Pollinations.ai (100% free, no quota)
        3. DALL-E (paid, last resort)
        """
        # PRIORITÀ 1: Hugging Face (free tier)
        success = await self._generate_with_huggingface(prompt, save_path, width=1024, height=576)
        if success:
            return True

        # PRIORITÀ 2: Pollinations.ai (100% free, no quota!)
        logger.info("🌸 Trying Pollinations.ai (free, unlimited)...")
        success = await self._generate_with_pollinations(prompt, save_path, width=1024, height=576)
        if success:
            return True

        # PRIORITÀ 3: DALL-E (paid fallback)
        logger.info("🔄 Falling back to DALL-E for scene generation...")
        return await self._generate_scene_dalle_direct(prompt, save_path)

    async def _generate_scene_dalle_direct(self, prompt: str, save_path: Path) -> bool:
        """Generate scene image using DALL-E with direct prompt (no enhancement)"""
        try:
            # Truncate prompt to DALL-E's 4000 character limit
            if len(prompt) > 4000:
                logger.warning(f"Prompt too long ({len(prompt)} chars), truncating to 4000")
                prompt = prompt[:3990] + "..."

            response = await self.openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1792x1024",  # Wide format for storybook
                quality="standard",
                n=1
            )

            image_url = response.data[0].url

            if image_url:
                # Download the generated image
                async with self.session.get(image_url) as img_response:
                    if img_response.status == 200:
                        content = await img_response.read()
                        if len(content) > 10000:
                            with open(save_path, 'wb') as f:
                                f.write(content)
                            logger.info(f"DALL-E scene saved to {save_path} ({len(content)} bytes)")
                            return True

        except Exception as e:
            logger.error(f"Error generating scene with DALL-E: {e}")

        return False

    async def _generate_with_huggingface(self, prompt: str, save_path: Path, width: int = 1024, height: int = 576) -> bool:
        """Generate image using Hugging Face free tier (FLUX.1-schnell)"""
        if not self.hf_client:
            logger.warning("HF client not available (no HF_TOKEN configured)")
            return False

        try:
            # Truncate prompt if too long (HF models have limits)
            if len(prompt) > 2000:
                logger.warning(f"HF prompt too long ({len(prompt)} chars), truncating to 2000")
                prompt = prompt[:1990] + "..."

            logger.info(f"🤗 Generating with Hugging Face ({self.HF_MODEL})...")

            # Run synchronous HF client in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            image = await loop.run_in_executor(
                None,
                lambda: self.hf_client.text_to_image(
                    prompt,
                    model=self.HF_MODEL,
                    width=width,
                    height=height
                )
            )

            if image:
                # Save the PIL Image to file
                image.save(save_path, "JPEG", quality=90)
                file_size = save_path.stat().st_size
                logger.info(f"✅ HF image saved to {save_path} ({file_size} bytes)")
                return True

        except Exception as e:
            error_msg = str(e)
            if "rate limit" in error_msg.lower() or "429" in error_msg:
                logger.warning(f"⚠️ Hugging Face rate limited, will fallback to DALL-E")
            elif "queue" in error_msg.lower():
                logger.warning(f"⚠️ Hugging Face queue full, will fallback to DALL-E")
            else:
                logger.error(f"Error generating with Hugging Face: {e}")

        return False

    async def _generate_with_pollinations(self, prompt: str, save_path: Path, width: int = 1024, height: int = 576) -> bool:
        """
        Generate image using Pollinations.ai - 100% FREE, no API key needed!
        This is a reliable fallback when other services run out of quota.
        """
        try:
            # URL encode the prompt
            import urllib.parse
            encoded_prompt = urllib.parse.quote(prompt[:500])  # Pollinations works best with shorter prompts

            # Build the Pollinations URL
            url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true"

            logger.info(f"🌸 Generating with Pollinations.ai (free, no quota)...")

            if not self.session:
                self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120))

            async with self.session.get(url) as response:
                if response.status == 200:
                    content = await response.read()
                    if len(content) > 1000:  # Valid image should be > 1KB
                        with open(save_path, 'wb') as f:
                            f.write(content)
                        file_size = save_path.stat().st_size
                        logger.info(f"✅ Pollinations image saved to {save_path} ({file_size} bytes)")
                        return True
                    else:
                        logger.warning("Pollinations returned too small file")
                else:
                    logger.warning(f"Pollinations returned status {response.status}")

        except Exception as e:
            logger.error(f"Error generating with Pollinations: {e}")

        return False

    async def _generate_with_dalle(self, prompt: str, save_path: Path) -> bool:
        """Generate image using OpenAI DALL-E"""
        try:
            # Truncate prompt if too long (reserve space for enhancement)
            max_prompt_length = 3500  # Leave room for enhancement wrapper
            if len(prompt) > max_prompt_length:
                logger.warning(f"Prompt too long ({len(prompt)} chars), truncating to {max_prompt_length}")
                prompt = prompt[:max_prompt_length - 3] + "..."

            # Enhance prompt for better tech blog images
            enhanced_prompt = f"""Create a professional, modern blog header image for a technology article.
Style: Clean, minimalist, tech-focused illustration with subtle gradients and modern design.
Theme: {prompt}
Requirements:
- No text or letters in the image
- Professional color palette (blues, purples, teals)
- Abstract or conceptual representation
- Suitable as a wide banner image (16:9 ratio feel)
- High quality, photorealistic or stylized illustration"""

            # Final check after enhancement
            if len(enhanced_prompt) > 4000:
                enhanced_prompt = enhanced_prompt[:3990] + "..."

            response = await self.openai_client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1792x1024",  # Wide format for blog headers
                quality="standard",
                n=1
            )

            image_url = response.data[0].url

            if image_url:
                # Download the generated image
                async with self.session.get(image_url) as img_response:
                    if img_response.status == 200:
                        content = await img_response.read()
                        if len(content) > 10000:
                            with open(save_path, 'wb') as f:
                                f.write(content)
                            logger.info(f"DALL-E image saved to {save_path} ({len(content)} bytes)")
                            return True

        except Exception as e:
            logger.error(f"Error generating with DALL-E: {e}")

        return False

    async def _download_from_pexels(self, prompt: str, save_path: Path) -> bool:
        """Download from Pexels API with smart keyword extraction"""
        if not PEXELS_API_KEY:
            return False

        # Extract better keywords from prompt
        keywords = self._extract_smart_keywords(prompt)
        query = " ".join(keywords[:3]) if keywords else "technology"

        try:
            url = f"https://api.pexels.com/v1/search?query={query}&per_page=10&orientation=landscape"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    photos = data.get("photos", [])

                    if photos:
                        # Pick a random photo from results
                        photo = random.choice(photos)
                        image_url = photo.get("src", {}).get("large2x") or photo.get("src", {}).get("large")

                        if image_url:
                            return await self._download_image_url(image_url, save_path)

        except Exception as e:
            logger.error(f"Error with Pexels API: {e}")

        return False

    async def _download_from_picsum(self, save_path: Path) -> bool:
        """Download from Lorem Picsum (last resort fallback)"""
        seed = random.randint(1, 1000)
        url = f"https://picsum.photos/seed/{seed}/1200/630"

        try:
            async with self.session.get(url, allow_redirects=True) as response:
                if response.status == 200:
                    content = await response.read()
                    content_type = response.headers.get("Content-Type", "")

                    if len(content) > 5000 and "image" in content_type:
                        with open(save_path, 'wb') as f:
                            f.write(content)
                        logger.info(f"Picsum fallback image saved to {save_path}")
                        return True

        except Exception as e:
            logger.error(f"Error downloading from Picsum: {e}")

        return False

    async def _download_image_url(self, url: str, save_path: Path) -> bool:
        """Download image from a specific URL"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    content = await response.read()
                    if len(content) > 5000:
                        with open(save_path, 'wb') as f:
                            f.write(content)
                        logger.info(f"Image downloaded to {save_path}")
                        return True
        except Exception as e:
            logger.error(f"Error downloading from URL: {e}")
        return False

    def _extract_smart_keywords(self, text: str) -> list:
        """Extract relevant tech keywords from text for image search"""
        import re

        # Tech-related terms that make good image searches
        tech_terms = {
            "artificial intelligence": "AI technology",
            "machine learning": "neural network",
            "ai": "artificial intelligence",
            "gpt": "AI chatbot",
            "llm": "language model AI",
            "cloud": "cloud computing",
            "server": "data center",
            "kubernetes": "container technology",
            "docker": "software containers",
            "devops": "software development",
            "security": "cybersecurity",
            "cybersecurity": "digital security",
            "hacking": "cybersecurity",
            "vulnerability": "computer security",
            "programming": "coding software",
            "python": "programming code",
            "javascript": "web development",
            "rust": "programming",
            "golang": "software development",
            "linux": "operating system",
            "blockchain": "cryptocurrency technology",
            "quantum": "quantum computing",
            "robot": "robotics",
            "automation": "industrial automation",
            "5g": "wireless technology",
            "iot": "internet of things",
            "vr": "virtual reality",
            "ar": "augmented reality",
            "apple": "technology innovation",
            "google": "tech company",
            "microsoft": "software technology",
            "startup": "tech startup",
            "innovation": "technology innovation",
            "bluetooth": "wireless technology",
            "headphones": "audio technology",
            "smartphone": "mobile technology",
            "laptop": "computer technology",
            "coding": "programming",
            "software": "software development",
            "hardware": "computer hardware",
            "network": "computer network",
            "database": "data storage",
            "api": "software interface",
            "web": "web technology",
            "mobile": "mobile technology",
            "app": "mobile application"
        }

        text_lower = text.lower()
        found = []

        # Find matching tech terms
        for term, search_term in tech_terms.items():
            if term in text_lower:
                found.append(search_term)

        # If no specific terms found, extract meaningful words
        if not found:
            words = re.findall(r'\b[a-zA-Z]{4,}\b', text)
            found = [w.lower() for w in words[:3]]

        # Always add "technology" for context
        if found and "technology" not in " ".join(found).lower():
            found.append("technology")

        return found[:4]

    async def regenerate_image(self, article_slug: str, image_prompt: str) -> Optional[str]:
        """Regenerate image for an existing article"""
        return await self.get_article_image(article_slug, image_prompt)

    def cleanup_old_images(self, days: int = 30) -> int:
        """Remove images older than specified days"""
        count = 0
        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)

        if not config.UPLOADS_DIR.exists():
            return 0

        for article_dir in config.UPLOADS_DIR.iterdir():
            if article_dir.is_dir():
                for image_file in article_dir.glob("*.jpg"):
                    if image_file.stat().st_mtime < cutoff:
                        image_file.unlink()
                        count += 1

                # Remove empty directories
                try:
                    if not any(article_dir.iterdir()):
                        article_dir.rmdir()
                except:
                    pass

        logger.info(f"Cleaned up {count} old images")
        return count


async def main():
    """Test image handler"""
    logging.basicConfig(level=logging.INFO)

    async with ImageHandler() as handler:
        test_slug = "test-dalle-image"
        test_prompt = "artificial intelligence neural network deep learning"

        print(f"\nGenerating test image for: {test_prompt}")
        path = await handler.get_article_image(test_slug, test_prompt)

        if path:
            print(f"✅ Image generated: {path}")
        else:
            print("❌ Failed to generate image")


if __name__ == "__main__":
    asyncio.run(main())
