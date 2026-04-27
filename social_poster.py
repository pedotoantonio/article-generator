"""
Social Media Poster Module
Automatically posts articles to Telegram, Facebook, Twitter/X, and LinkedIn
"""
import asyncio
import aiohttp
import logging
import json
import re
from typing import Optional, Dict, List
from dataclasses import dataclass
from abc import ABC, abstractmethod
from datetime import datetime
import hashlib
import hmac
import base64
import urllib.parse
import time

from openai import OpenAI
from config import config

logger = logging.getLogger(__name__)


@dataclass
class SocialPost:
    """Represents a post to be shared on social media"""
    title: str
    excerpt: str
    url: str
    tags: List[str]
    image_url: Optional[str] = None
    full_content: Optional[str] = None  # Full article content for LinkedIn
    title_en: Optional[str] = None  # English title
    content_en: Optional[str] = None  # English content for LinkedIn
    sources: Optional[List[Dict[str, str]]] = None  # Sources with title and url

    def get_hashtags(self, limit: int = 5) -> str:
        """Convert tags to hashtags"""
        hashtags = []
        for tag in self.tags[:limit]:
            # Clean tag for hashtag use
            clean_tag = re.sub(r'[^a-zA-Z0-9]', '', tag.title())
            if clean_tag:
                hashtags.append(f"#{clean_tag}")
        return " ".join(hashtags)


class SocialPoster(ABC):
    """Abstract base class for social media posters"""

    @abstractmethod
    async def post(self, social_post: SocialPost) -> bool:
        """Post content to social media. Returns True if successful."""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """Check if this poster is properly configured"""
        pass

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Return the name of the platform"""
        pass


class TelegramPoster(SocialPoster):
    """Posts to Telegram channel/group via Bot API"""

    def __init__(self):
        self.bot_token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"

    @property
    def platform_name(self) -> str:
        return "Telegram"

    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    async def post(self, social_post: SocialPost) -> bool:
        if not self.is_configured():
            logger.warning("Telegram not configured, skipping")
            return False

        # Format message for Telegram (supports HTML)
        message = f"""<b>{social_post.title}</b>

{social_post.excerpt}

{social_post.get_hashtags()}

<a href="{social_post.url}">Leggi l'articolo completo</a>"""

        try:
            async with aiohttp.ClientSession() as session:
                # If we have an image, send photo with caption
                if social_post.image_url and social_post.image_url.startswith('http'):
                    endpoint = f"{self.api_url}/sendPhoto"
                    data = {
                        "chat_id": self.chat_id,
                        "photo": social_post.image_url,
                        "caption": message,
                        "parse_mode": "HTML"
                    }
                else:
                    # Send text message
                    endpoint = f"{self.api_url}/sendMessage"
                    data = {
                        "chat_id": self.chat_id,
                        "text": message,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": False
                    }

                async with session.post(endpoint, json=data) as response:
                    result = await response.json()

                    if result.get("ok"):
                        logger.info(f"Posted to Telegram successfully")
                        return True
                    else:
                        logger.error(f"Telegram error: {result.get('description')}")
                        return False

        except Exception as e:
            logger.error(f"Error posting to Telegram: {e}")
            return False


class TwitterPoster(SocialPoster):
    """Posts to Twitter/X via API v2"""

    def __init__(self):
        self.api_key = config.TWITTER_API_KEY
        self.api_secret = config.TWITTER_API_SECRET
        self.access_token = config.TWITTER_ACCESS_TOKEN
        self.access_secret = config.TWITTER_ACCESS_SECRET
        self.api_url = "https://api.twitter.com/2/tweets"

    @property
    def platform_name(self) -> str:
        return "Twitter/X"

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_secret and
                   self.access_token and self.access_secret)

    def _generate_oauth_signature(self, method: str, url: str, params: Dict) -> str:
        """Generate OAuth 1.0a signature"""
        # Sort parameters
        sorted_params = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
            for k, v in sorted(params.items())
        )

        # Create signature base string
        base_string = "&".join([
            method.upper(),
            urllib.parse.quote(url, safe=''),
            urllib.parse.quote(sorted_params, safe='')
        ])

        # Create signing key
        signing_key = f"{urllib.parse.quote(self.api_secret, safe='')}&{urllib.parse.quote(self.access_secret, safe='')}"

        # Generate signature
        signature = base64.b64encode(
            hmac.new(
                signing_key.encode(),
                base_string.encode(),
                hashlib.sha1
            ).digest()
        ).decode()

        return signature

    def _get_oauth_header(self, method: str, url: str) -> str:
        """Generate OAuth authorization header"""
        import uuid

        oauth_params = {
            "oauth_consumer_key": self.api_key,
            "oauth_nonce": uuid.uuid4().hex,
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_token": self.access_token,
            "oauth_version": "1.0"
        }

        # Generate signature
        oauth_params["oauth_signature"] = self._generate_oauth_signature(
            method, url, oauth_params
        )

        # Build header
        header = "OAuth " + ", ".join(
            f'{k}="{urllib.parse.quote(str(v), safe="")}"'
            for k, v in sorted(oauth_params.items())
        )

        return header

    async def post(self, social_post: SocialPost) -> bool:
        if not self.is_configured():
            logger.warning("Twitter not configured, skipping")
            return False

        # Twitter has 280 char limit, craft message carefully
        hashtags = social_post.get_hashtags(3)
        url = social_post.url

        # Calculate available space for title
        available = 280 - len(url) - len(hashtags) - 10  # 10 for spacing/newlines
        title = social_post.title[:available] if len(social_post.title) > available else social_post.title

        tweet_text = f"{title}\n\n{hashtags}\n\n{url}"

        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": self._get_oauth_header("POST", self.api_url),
                    "Content-Type": "application/json"
                }

                data = {"text": tweet_text}

                async with session.post(self.api_url, headers=headers, json=data) as response:
                    if response.status in [200, 201]:
                        result = await response.json()
                        logger.info(f"Posted to Twitter successfully: {result.get('data', {}).get('id')}")
                        return True
                    else:
                        error = await response.text()
                        logger.error(f"Twitter error ({response.status}): {error}")
                        return False

        except Exception as e:
            logger.error(f"Error posting to Twitter: {e}")
            return False


class FacebookPoster(SocialPoster):
    """Posts to Facebook Page via Graph API with image support"""

    def __init__(self):
        self.page_id = config.FACEBOOK_PAGE_ID
        self.access_token = config.FACEBOOK_ACCESS_TOKEN

    @property
    def platform_name(self) -> str:
        return "Facebook"

    def is_configured(self) -> bool:
        return bool(self.page_id and self.access_token)

    async def post(self, social_post: SocialPost):
        if not self.is_configured():
            logger.warning("Facebook not configured, skipping")
            return {"success": False}

        # Format message for Facebook
        message = f"""{social_post.title}

{social_post.excerpt}

{social_post.get_hashtags()}

🔗 Leggi l'articolo completo: {social_post.url}"""

        try:
            async with aiohttp.ClientSession() as session:
                # If we have an image, post as photo with caption
                if social_post.image_url:
                    api_url = f"https://graph.facebook.com/v18.0/{self.page_id}/photos"
                    data = {
                        "url": social_post.image_url,
                        "caption": message,
                        "access_token": self.access_token
                    }
                else:
                    # Fallback to link post without image
                    api_url = f"https://graph.facebook.com/v18.0/{self.page_id}/feed"
                    data = {
                        "message": message,
                        "link": social_post.url,
                        "access_token": self.access_token
                    }

                async with session.post(api_url, data=data) as response:
                    result = await response.json()

                    if "id" in result or "post_id" in result:
                        post_id = result.get('id') or result.get('post_id')
                        # Facebook post URL
                        post_url = f"https://www.facebook.com/{self.page_id}/posts/{post_id.split('_')[-1]}"
                        logger.info(f"Posted to Facebook successfully: {post_id}")
                        return {"success": True, "url": post_url, "post_id": post_id}
                    else:
                        logger.error(f"Facebook error: {result.get('error', {}).get('message')}")
                        return {"success": False}

        except Exception as e:
            logger.error(f"Error posting to Facebook: {e}")
            return {"success": False}


class LinkedInPoster(SocialPoster):
    """Posts to LinkedIn via API - Optimized for engagement with hook-based format"""

    # Links
    SITE_URL = "https://antoniopedoto.it"
    ABOUT_URL = "https://antoniopedoto.it/about"

    def __init__(self):
        self.access_token = config.LINKEDIN_ACCESS_TOKEN
        self.organization_id = config.LINKEDIN_ORGANIZATION_ID  # For company pages
        self.person_id = config.LINKEDIN_PERSON_ID  # For personal profiles
        self.api_url = "https://api.linkedin.com/v2/ugcPosts"
        self.openai_client = OpenAI(api_key=config.OPENAI_API_KEY) if config.OPENAI_API_KEY else None

    @property
    def platform_name(self) -> str:
        return "LinkedIn"

    def is_configured(self) -> bool:
        return bool(self.access_token and (self.organization_id or self.person_id))

    def _clean_markdown(self, text: str) -> str:
        """Clean markdown formatting for LinkedIn"""
        clean = re.sub(r'#{1,6}\s*', '', text)  # Remove headers
        clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', clean)  # Remove bold
        clean = re.sub(r'\*([^*]+)\*', r'\1', clean)  # Remove italic
        clean = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', clean)  # Remove links
        clean = re.sub(r'\n{3,}', '\n\n', clean)  # Reduce multiple newlines
        clean = re.sub(r'`([^`]+)`', r'\1', clean)  # Remove inline code
        clean = re.sub(r'```[\s\S]*?```', '', clean)  # Remove code blocks
        return clean.strip()

    def _generate_linkedin_post(self, title: str, content: str, article_url: str, hashtags: str) -> str:
        """
        Generate an engaging LinkedIn post using AI.
        Uses the "Hook + Insights + Question + CTA" format optimized for engagement.
        """
        if not self.openai_client:
            logger.warning("OpenAI not configured, using fallback format")
            return self._fallback_linkedin_format(title, content, article_url, hashtags)

        prompt = f"""Create a LinkedIn post in ENGLISH that will maximize engagement (likes, comments, shares).

ARTICLE TITLE: {title}

ARTICLE CONTENT (use this for context):
{content[:3000]}

RULES - FOLLOW EXACTLY:
1. Start with a powerful HOOK (2-3 lines max) that:
   - Creates curiosity or controversy
   - Uses a surprising statistic, bold statement, or contrarian view
   - Makes people STOP scrolling
   - NO emojis in the hook

2. After a blank line, add 3-5 KEY INSIGHTS as bullet points:
   - Use ">" at the start of each point
   - Each point should be a standalone valuable insight
   - Keep each point to 1-2 lines max
   - Use simple, conversational language

3. After the insights, add an ENGAGEMENT QUESTION:
   - Ask something that invites opinions/experiences
   - Make it easy to answer
   - Controversial questions work best

4. End with a simple CTA and hashtags

FORMAT TEMPLATE (follow this structure):
[Hook - 2-3 lines, no emojis, creates curiosity]

> First key insight or takeaway
> Second key insight
> Third key insight
> Fourth insight (optional)

[Engagement question]

Read full article: [URL will be added]

[3-5 hashtags]

IMPORTANT:
- Total length: 600-900 characters (excluding URL and hashtags)
- Write in ENGLISH only
- Be conversational, not corporate
- NO separators like ━━━
- NO author bio
- NO "About me" links
- NO flag emojis
- The hook MUST be visible before "See more" (first 210 characters)

Return ONLY the post text, nothing else."""

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a LinkedIn content expert who creates viral, engaging posts. You write in a conversational, authentic tone that drives engagement."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=800
            )

            post_text = response.choices[0].message.content.strip()

            # Replace placeholder URL and add actual hashtags
            if "[URL will be added]" in post_text:
                post_text = post_text.replace("[URL will be added]", article_url)
            elif "Read full article:" in post_text and article_url not in post_text:
                post_text = post_text.replace("Read full article:", f"Read full article: {article_url}")

            # Ensure hashtags are at the end if not already present
            if "#" not in post_text[-200:]:
                post_text = post_text.rstrip() + f"\n\n{hashtags}"

            logger.info(f"Generated LinkedIn post with AI ({len(post_text)} chars)")
            return post_text

        except Exception as e:
            logger.error(f"Error generating LinkedIn post with AI: {e}")
            return self._fallback_linkedin_format(title, content, article_url, hashtags)

    def _fallback_linkedin_format(self, title: str, content: str, article_url: str, hashtags: str) -> str:
        """Fallback format if AI generation fails"""
        clean_content = self._clean_markdown(content)

        # Extract first meaningful paragraph as hook
        paragraphs = [p.strip() for p in clean_content.split('\n\n') if p.strip() and len(p.strip()) > 50]
        hook = paragraphs[0][:200] if paragraphs else clean_content[:200]

        return f"""{title}

{hook}...

Read full article: {article_url}

{hashtags}"""

    async def post(self, social_post: SocialPost):
        if not self.is_configured():
            logger.warning("LinkedIn not configured, skipping")
            return {"success": False}

        # Skip CyberLeo articles on LinkedIn
        if 'cyberleo' in social_post.title.lower():
            logger.info("Skipping CyberLeo article on LinkedIn (not allowed)")
            return {"success": True, "skipped": True}

        # Determine author (organization or person)
        if self.organization_id:
            author = f"urn:li:organization:{self.organization_id}"
        else:
            author = f"urn:li:person:{self.person_id}"

        # Use English content if available
        title_en = getattr(social_post, 'title_en', None) or social_post.title
        content_en = getattr(social_post, 'content_en', None) or getattr(social_post, 'full_content', None) or social_post.excerpt

        # Generate optimized LinkedIn post with AI
        hashtags = social_post.get_hashtags(4)  # Max 4 hashtags for cleaner look
        text = self._generate_linkedin_post(
            title=title_en,
            content=content_en,
            article_url=social_post.url,
            hashtags=hashtags
        )

        # Ensure we don't exceed LinkedIn's limit
        if len(text) > 3000:
            text = text[:2950] + f"\n\nRead more: {social_post.url}"

        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json",
                    "X-Restli-Protocol-Version": "2.0.0"
                }

                # Build media object with thumbnail if image available
                media_object = {
                    "status": "READY",
                    "originalUrl": social_post.url,
                    "title": {
                        "text": title_en[:200]
                    },
                    "description": {
                        "text": social_post.excerpt[:200]
                    }
                }

                # Add thumbnail if image URL is available
                if social_post.image_url:
                    media_object["thumbnails"] = [{"url": social_post.image_url}]

                data = {
                    "author": author,
                    "lifecycleState": "PUBLISHED",
                    "specificContent": {
                        "com.linkedin.ugc.ShareContent": {
                            "shareCommentary": {
                                "text": text
                            },
                            "shareMediaCategory": "ARTICLE",
                            "media": [media_object]
                        }
                    },
                    "visibility": {
                        "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                    }
                }

                async with session.post(self.api_url, headers=headers, json=data) as response:
                    if response.status in [200, 201]:
                        result = await response.json()
                        share_id = result.get('id', '')
                        post_url = f"https://www.linkedin.com/feed/update/{share_id}" if share_id else ""
                        logger.info(f"Posted to LinkedIn successfully: {share_id}")
                        return {"success": True, "url": post_url, "post_id": share_id}
                    else:
                        error = await response.text()
                        logger.error(f"LinkedIn error ({response.status}): {error}")
                        return {"success": False}

        except Exception as e:
            logger.error(f"Error posting to LinkedIn: {e}")
            return {"success": False}


class SocialMediaManager:
    """Manages posting to all configured social media platforms"""

    def __init__(self):
        self.posters: List[SocialPoster] = [
            TelegramPoster(),
            TwitterPoster(),
            FacebookPoster(),
            LinkedInPoster()
        ]

    def get_configured_platforms(self) -> List[str]:
        """Return list of configured platform names"""
        return [p.platform_name for p in self.posters if p.is_configured()]

    async def post_article(self, article, article_id: int) -> Dict[str, bool]:
        """
        Post article to all configured social media platforms

        Args:
            article: GeneratedArticle object
            article_id: Database ID of the article

        Returns:
            Dict mapping platform name to success status
        """
        # Build article URL (using /articles/ plural)
        article_url = f"https://antoniopedoto.it/articles/{article.slug}"

        # Build full image URL if available
        image_url = None
        if hasattr(article, 'cover_image_prompt'):
            # Image is stored at /uploads/articles/{slug}/cover.jpg
            image_url = f"https://antoniopedoto.it/uploads/articles/{article.slug}/cover.jpg"

        # Get full article content if available
        full_content = None
        if hasattr(article, 'content'):
            full_content = article.content
        elif hasattr(article, 'full_content'):
            full_content = article.full_content

        # Get English content if available (for LinkedIn)
        title_en = getattr(article, 'title_en', None)
        content_en = getattr(article, 'content_en', None)

        # Build sources list - article URL is the main source
        sources = [
            {'title': 'Antonio Pedoto - Tech Magazine', 'url': article_url}
        ]
        # Add original source if available
        source_url = getattr(article, 'source_url', None)
        source_name = getattr(article, 'source_name', None)
        if source_url and source_name:
            sources.append({'title': source_name, 'url': source_url})

        # Create social post object
        social_post = SocialPost(
            title=article.title,
            excerpt=article.excerpt,
            url=article_url,
            tags=article.suggested_tags if hasattr(article, 'suggested_tags') else [],
            image_url=image_url,
            full_content=full_content,
            title_en=title_en,
            content_en=content_en,
            sources=sources
        )

        results = {}
        configured_count = 0
        success_count = 0

        for poster in self.posters:
            if poster.is_configured():
                configured_count += 1
                logger.info(f"Posting to {poster.platform_name}...")

                try:
                    result = await poster.post(social_post)
                    # Handle both old bool returns and new dict returns
                    if isinstance(result, dict):
                        results[poster.platform_name] = result
                        if result.get("success"):
                            success_count += 1
                    else:
                        # Legacy bool return
                        results[poster.platform_name] = {"success": result}
                        if result:
                            success_count += 1
                except Exception as e:
                    logger.error(f"Error posting to {poster.platform_name}: {e}")
                    results[poster.platform_name] = {"success": False, "error": str(e)}

                # Small delay between posts to avoid rate limits
                await asyncio.sleep(1)
            else:
                logger.debug(f"{poster.platform_name} not configured, skipping")

        logger.info(f"Social posting complete: {success_count}/{configured_count} successful")
        return results

    async def test_connections(self) -> Dict[str, str]:
        """Test all configured social media connections"""
        results = {}

        for poster in self.posters:
            if poster.is_configured():
                results[poster.platform_name] = "Configured"
            else:
                results[poster.platform_name] = "Not configured"

        return results


async def main():
    """Test social media connections"""
    logging.basicConfig(level=logging.INFO)

    manager = SocialMediaManager()

    print("\n" + "=" * 60)
    print("SOCIAL MEDIA CONFIGURATION STATUS")
    print("=" * 60)

    results = await manager.test_connections()

    for platform, status in results.items():
        emoji = "" if status == "Configured" else ""
        print(f"{emoji} {platform}: {status}")

    configured = manager.get_configured_platforms()
    print(f"\nConfigured platforms: {', '.join(configured) if configured else 'None'}")
    print("=" * 60)

    if not configured:
        print("\nTo configure social media, add credentials to .env file:")
        print("  - TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID")
        print("  - TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET")
        print("  - FACEBOOK_PAGE_ID, FACEBOOK_ACCESS_TOKEN")
        print("  - LINKEDIN_ACCESS_TOKEN, LINKEDIN_ORGANIZATION_ID or LINKEDIN_PERSON_ID")


if __name__ == "__main__":
    asyncio.run(main())
