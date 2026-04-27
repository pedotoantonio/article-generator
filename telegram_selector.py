"""
Telegram Article Selector Module
Sends article options to Telegram with inline buttons for selection.
"""
import asyncio
import aiohttp
import logging
import json
from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

from config import config
from ai_topic_scorer import ScoredTopic

logger = logging.getLogger(__name__)


@dataclass
class PendingSelection:
    """Tracks a pending article selection"""
    topics: List[ScoredTopic]
    sent_at: datetime
    message_id: Optional[int] = None
    expires_at: Optional[datetime] = None


class TelegramArticleSelector:
    """
    Sends article options to Telegram with inline buttons.
    User clicks a button to select which article to generate.
    """

    SELECTION_TIMEOUT_MINUTES = 60
    POLL_INTERVAL_SECONDS = 3

    def __init__(self):
        self.bot_token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.pending: Optional[PendingSelection] = None
        self.last_update_id: int = 0

    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    def _format_topic_list(self, topics: List[ScoredTopic]) -> str:
        """Format topics as a Telegram message"""
        lines = [
            "📊 <b>TOP 10 ARTICOLI DISPONIBILI</b>",
            "",
            "Clicca un bottone per generare l'articolo:",
            ""
        ]

        for i, topic in enumerate(topics[:10], 1):
            if topic.total_score >= 90:
                score_emoji = "🔥"
            elif topic.total_score >= 80:
                score_emoji = "⭐"
            elif topic.total_score >= 70:
                score_emoji = "👍"
            else:
                score_emoji = "📝"

            lines.append(f"<b>{i}. {topic.title[:55]}{'...' if len(topic.title) > 55 else ''}</b>")
            lines.append(f"   {score_emoji} Score: {topic.total_score} | 🎯 Fit: {topic.audience_fit}% | 📈 Viral: {topic.viral_potential}%")
            lines.append(f"   💡 <i>{topic.suggested_angle[:60]}{'...' if len(topic.suggested_angle) > 60 else ''}</i>")
            lines.append("")

        lines.append(f"⏰ Timeout: {self.SELECTION_TIMEOUT_MINUTES} minuti")

        return "\n".join(lines)

    def _build_inline_keyboard(self, num_topics: int) -> dict:
        """Build inline keyboard with numbered buttons"""
        buttons = []
        row = []

        for i in range(1, min(num_topics + 1, 11)):
            row.append({
                "text": str(i),
                "callback_data": f"select_{i}"
            })
            if len(row) == 5:  # 5 buttons per row
                buttons.append(row)
                row = []

        if row:
            buttons.append(row)

        # Add cancel button
        buttons.append([{
            "text": "❌ Annulla",
            "callback_data": "select_0"
        }])

        return {"inline_keyboard": buttons}

    async def send_article_options(self, topics: List[ScoredTopic]) -> bool:
        """Send the list of article options with inline buttons"""
        if not self.is_configured():
            logger.error("Telegram not configured")
            return False

        if not topics:
            logger.error("No topics to send")
            return False

        message = self._format_topic_list(topics[:10])
        keyboard = self._build_inline_keyboard(len(topics[:10]))

        try:
            async with aiohttp.ClientSession() as session:
                # Get latest update_id first
                await self._get_latest_update_id(session)

                # Send message with inline keyboard
                endpoint = f"{self.api_url}/sendMessage"
                data = {
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                    "reply_markup": json.dumps(keyboard)
                }

                async with session.post(endpoint, json=data) as response:
                    result = await response.json()

                    if result.get("ok"):
                        msg_id = result.get("result", {}).get("message_id")
                        logger.info(f"Sent article options with buttons (msg_id: {msg_id})")

                        self.pending = PendingSelection(
                            topics=topics[:10],
                            sent_at=datetime.now(),
                            message_id=msg_id,
                            expires_at=datetime.now() + timedelta(minutes=self.SELECTION_TIMEOUT_MINUTES)
                        )
                        return True
                    else:
                        logger.error(f"Telegram error: {result.get('description')}")
                        return False

        except Exception as e:
            logger.error(f"Error sending to Telegram: {e}")
            return False

    async def _get_latest_update_id(self, session: aiohttp.ClientSession) -> None:
        """Get the latest update_id to ignore old callbacks"""
        try:
            endpoint = f"{self.api_url}/getUpdates"
            params = {"limit": 1, "offset": -1}

            async with session.get(endpoint, params=params) as response:
                result = await response.json()

                if result.get("ok") and result.get("result"):
                    self.last_update_id = result["result"][-1]["update_id"]
        except Exception as e:
            logger.warning(f"Could not get latest update_id: {e}")

    async def wait_for_selection(self, timeout_minutes: Optional[int] = None) -> Optional[ScoredTopic]:
        """Wait for user to click an inline button"""
        if not self.pending:
            logger.error("No pending selection")
            return None

        timeout = timeout_minutes or self.SELECTION_TIMEOUT_MINUTES
        end_time = datetime.now() + timedelta(minutes=timeout)

        logger.info(f"Waiting for button click (timeout: {timeout} min)...")

        try:
            async with aiohttp.ClientSession() as session:
                while datetime.now() < end_time:
                    selection = await self._check_for_callback(session)

                    if selection is not None:
                        if selection == 0:
                            logger.info("User cancelled selection")
                            await self._update_message(session, "❌ Selezione annullata.")
                            return None

                        if 1 <= selection <= len(self.pending.topics):
                            selected_topic = self.pending.topics[selection - 1]
                            logger.info(f"User selected #{selection}: {selected_topic.title[:50]}...")

                            await self._update_message(
                                session,
                                f"✅ <b>Selezionato #{selection}:</b>\n\n"
                                f"{selected_topic.title}\n\n"
                                f"⏳ Generazione articolo in corso...\n"
                                f"(questo può richiedere 5-10 minuti)"
                            )
                            return selected_topic

                    await asyncio.sleep(self.POLL_INTERVAL_SECONDS)

                # Timeout
                logger.warning("Selection timeout reached")
                await self._update_message(session, "⏰ Timeout scaduto. Nessun articolo selezionato.")
                return None

        except Exception as e:
            logger.error(f"Error waiting for selection: {e}")
            return None
        finally:
            self.pending = None

    async def _check_for_callback(self, session: aiohttp.ClientSession) -> Optional[int]:
        """Check for callback query (button click)"""
        try:
            endpoint = f"{self.api_url}/getUpdates"
            params = {
                "offset": self.last_update_id + 1,
                "limit": 10,
                "timeout": 1,
                "allowed_updates": json.dumps(["callback_query"])
            }

            async with session.get(endpoint, params=params) as response:
                result = await response.json()

                if not result.get("ok"):
                    return None

                for update in result.get("result", []):
                    self.last_update_id = update["update_id"]

                    callback = update.get("callback_query")
                    if not callback:
                        continue

                    callback_data = callback.get("data", "")
                    callback_id = callback.get("id")
                    from_user = callback.get("from", {}).get("id")

                    # Answer the callback to remove loading state
                    await self._answer_callback(session, callback_id)

                    # Check if it's our selection callback
                    if callback_data.startswith("select_"):
                        try:
                            number = int(callback_data.split("_")[1])
                            logger.info(f"Received button click: {number} from user {from_user}")
                            return number
                        except (ValueError, IndexError):
                            pass

                return None

        except Exception as e:
            logger.error(f"Error checking for callback: {e}")
            return None

    async def _answer_callback(self, session: aiohttp.ClientSession, callback_id: str) -> None:
        """Answer callback query to remove loading indicator"""
        try:
            endpoint = f"{self.api_url}/answerCallbackQuery"
            data = {"callback_query_id": callback_id}
            await session.post(endpoint, json=data)
        except Exception as e:
            logger.warning(f"Could not answer callback: {e}")

    async def _update_message(self, session: aiohttp.ClientSession, new_text: str) -> None:
        """Update the original message with new text and remove buttons"""
        if not self.pending or not self.pending.message_id:
            return

        try:
            endpoint = f"{self.api_url}/editMessageText"
            data = {
                "chat_id": self.chat_id,
                "message_id": self.pending.message_id,
                "text": new_text,
                "parse_mode": "HTML"
            }
            await session.post(endpoint, json=data)
        except Exception as e:
            logger.warning(f"Could not update message: {e}")

    async def select_article(self, topics: List[ScoredTopic]) -> Optional[ScoredTopic]:
        """Complete flow: send options and wait for selection"""
        if not await self.send_article_options(topics):
            return None
        return await self.wait_for_selection()


async def main():
    """Test the Telegram selector with buttons"""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

    test_topics = [
        ScoredTopic(
            title="Google quantum-proofs HTTPS with new cryptography",
            url="https://example.com/1",
            source="Ars Technica",
            summary="Google implements post-quantum cryptography",
            originality_score=90, viral_potential=80, audience_fit=85,
            freshness_score=90, unique_angle=80, total_score=92,
            reasoning="Innovative security topic",
            suggested_angle="Focus on practical implications for web developers"
        ),
        ScoredTopic(
            title="OpenAI releases faster coding model",
            url="https://example.com/2",
            source="TechCrunch",
            summary="New model optimized for code",
            originality_score=85, viral_potential=75, audience_fit=90,
            freshness_score=85, unique_angle=70, total_score=88,
            reasoning="AI coding advancement",
            suggested_angle="Compare with existing solutions"
        ),
        ScoredTopic(
            title="Critical npm vulnerability affects millions",
            url="https://example.com/3",
            source="The Register",
            summary="Security flaw in popular package",
            originality_score=80, viral_potential=85, audience_fit=95,
            freshness_score=90, unique_angle=75, total_score=87,
            reasoning="High impact security issue",
            suggested_angle="Provide actionable remediation steps"
        ),
    ]

    selector = TelegramArticleSelector()

    print("Sending article options with buttons to Telegram...")
    selected = await selector.select_article(test_topics)

    if selected:
        print(f"\nSelected: {selected.title}")
    else:
        print("\nNo article selected")


if __name__ == "__main__":
    asyncio.run(main())
