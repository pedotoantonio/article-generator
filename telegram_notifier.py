"""
Telegram Notifier for Article Generator
Sends notifications to Telegram when articles are created/published.
"""

import os
import asyncio
import httpx
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class ArticleStatus(Enum):
    """Article creation status."""
    STARTED = "started"
    OUTLINE_CREATED = "outline_created"
    CONTENT_GENERATED = "content_generated"
    IMAGE_GENERATED = "image_generated"
    AUDIO_GENERATED = "audio_generated"
    SAVED_TO_DB = "saved_to_db"
    PUBLISHED_WEBSITE = "published_website"
    PUBLISHED_LINKEDIN = "published_linkedin"
    PUBLISHED_FACEBOOK = "published_facebook"
    PUBLISHED_TWITTER = "published_twitter"
    COMPLETED = "completed"
    FAILED = "failed"


class TelegramNotifier:
    """Sends article notifications to Telegram."""

    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        self.enabled = bool(self.bot_token and self.chat_id)
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"

        if not self.enabled:
            print("[TelegramNotifier] Disabled - missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID")

    async def _send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """Send a message to Telegram."""
        if not self.enabled:
            return False

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{self.base_url}/sendMessage",
                    json={
                        "chat_id": self.chat_id,
                        "text": text,
                        "parse_mode": parse_mode,
                        "disable_web_page_preview": False
                    }
                )
                return response.status_code == 200
        except Exception as e:
            print(f"[TelegramNotifier] Error sending message: {e}")
            return False

    def _sync_send(self, text: str) -> bool:
        """Synchronous wrapper for sending messages."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Create new event loop in thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self._send_message(text))
                    return future.result(timeout=30)
            else:
                return loop.run_until_complete(self._send_message(text))
        except Exception as e:
            print(f"[TelegramNotifier] Sync send error: {e}")
            # Fallback: direct sync request
            return self._send_sync_direct(text)

    def _send_sync_direct(self, text: str) -> bool:
        """Direct synchronous HTTP request."""
        if not self.enabled:
            return False

        try:
            import requests
            response = requests.post(
                f"{self.base_url}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": False
                },
                timeout=30
            )
            return response.status_code == 200
        except Exception as e:
            print(f"[TelegramNotifier] Direct send error: {e}")
            return False

    def notify_article_start(
        self,
        title: str,
        article_type: str = "technical",
        topic: Optional[str] = None
    ):
        """Notify when article generation starts."""
        emoji = "📝" if article_type == "technical" else "🦁"
        type_label = "Articolo Tecnico" if article_type == "technical" else "Storia CyberLeo"

        message = f"""
{emoji} <b>Generazione {type_label} Avviata</b>

<b>Titolo:</b> {title}
<b>Tipo:</b> {type_label}
{f'<b>Argomento:</b> {topic}' if topic else ''}
<b>Ora:</b> {datetime.now().strftime('%H:%M:%S')}

⏳ Generazione in corso...
        """.strip()

        self._sync_send(message)

    def notify_status_update(
        self,
        title: str,
        status: ArticleStatus,
        details: Optional[str] = None
    ):
        """Notify status updates during generation."""
        status_emojis = {
            ArticleStatus.OUTLINE_CREATED: "📋",
            ArticleStatus.CONTENT_GENERATED: "✍️",
            ArticleStatus.IMAGE_GENERATED: "🖼️",
            ArticleStatus.AUDIO_GENERATED: "🔊",
            ArticleStatus.SAVED_TO_DB: "💾",
        }

        emoji = status_emojis.get(status, "📌")
        status_text = status.value.replace("_", " ").title()

        message = f"""
{emoji} <b>Aggiornamento:</b> {status_text}

<b>Articolo:</b> {title[:50]}...
{f'<b>Dettagli:</b> {details}' if details else ''}
        """.strip()

        self._sync_send(message)

    def notify_article_published(
        self,
        title: str,
        article_type: str,
        article_id: int,
        slug: str,
        social_results: Optional[Dict[str, Any]] = None
    ):
        """Notify when article is published."""
        emoji = "📰" if article_type == "technical" else "🦁"
        type_label = "Articolo Tecnico" if article_type == "technical" else "Storia CyberLeo"

        # Build URL
        base_url = "https://antoniopedoto.it"
        article_url = f"{base_url}/article/{slug}"

        # Social status - handle both lowercase and capitalized keys
        social_status = ""
        social_links = ""
        if social_results:
            # Get results (handle both "LinkedIn" and "linkedin" keys)
            linkedin_result = social_results.get("LinkedIn", social_results.get("linkedin", {}))
            facebook_result = social_results.get("Facebook", social_results.get("facebook", {}))

            linkedin_success = linkedin_result.get("success", False) if isinstance(linkedin_result, dict) else linkedin_result
            facebook_success = facebook_result.get("success", False) if isinstance(facebook_result, dict) else facebook_result

            linkedin_emoji = "✅" if linkedin_success else "❌"
            facebook_emoji = "✅" if facebook_success else "❌"

            social_status = f"""
<b>📱 Social:</b>
  • LinkedIn: {linkedin_emoji}
  • Facebook: {facebook_emoji}
"""
            # Add links if available
            linkedin_url = linkedin_result.get("url") if isinstance(linkedin_result, dict) else None
            facebook_url = facebook_result.get("url") if isinstance(facebook_result, dict) else None

            if linkedin_url:
                social_links += f"\n🔗 <b>LinkedIn:</b> {linkedin_url}"
            if facebook_url:
                social_links += f"\n🔗 <b>Facebook:</b> {facebook_url}"

        message = f"""
{emoji} <b>{type_label} Pubblicato!</b>

<b>Titolo:</b> {title}
<b>ID:</b> #{article_id}

🌐 <b>Articolo:</b>
{article_url}
{social_status}{social_links}

<b>Ora:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
✅ Pubblicazione completata!
        """.strip()

        self._sync_send(message)

    def notify_article_failed(
        self,
        title: str,
        error: str,
        stage: str = "generation"
    ):
        """Notify when article generation fails."""
        message = f"""
❌ <b>Errore Generazione Articolo</b>

<b>Titolo:</b> {title}
<b>Fase:</b> {stage}
<b>Errore:</b> {error[:200]}

<b>Ora:</b> {datetime.now().strftime('%H:%M:%S')}
        """.strip()

        self._sync_send(message)

    def notify_daily_summary(
        self,
        articles_count: int,
        cyberleo_count: int,
        errors_count: int = 0
    ):
        """Send daily summary."""
        message = f"""
📊 <b>Report Giornaliero Article Generator</b>

<b>Articoli Tecnici:</b> {articles_count}
<b>Storie CyberLeo:</b> {cyberleo_count}
<b>Errori:</b> {errors_count}

<b>Data:</b> {datetime.now().strftime('%Y-%m-%d')}
        """.strip()

        self._sync_send(message)

    def send_custom_message(self, message: str) -> bool:
        """Send a custom message."""
        return self._sync_send(message)


# Singleton instance
_notifier: Optional[TelegramNotifier] = None


def get_notifier() -> TelegramNotifier:
    """Get or create the notifier singleton."""
    global _notifier
    if _notifier is None:
        _notifier = TelegramNotifier()
    return _notifier


# Convenience functions
def notify_start(title: str, article_type: str = "technical", topic: str = None):
    """Notify article generation started."""
    get_notifier().notify_article_start(title, article_type, topic)


def notify_status(title: str, status: ArticleStatus, details: str = None):
    """Notify status update."""
    get_notifier().notify_status_update(title, status, details)


def notify_published(title: str, article_type: str, article_id: int, slug: str, social_results: dict = None):
    """Notify article published."""
    get_notifier().notify_article_published(title, article_type, article_id, slug, social_results)


def notify_error(title: str, error: str, stage: str = "generation"):
    """Notify error."""
    get_notifier().notify_article_failed(title, error, stage)
