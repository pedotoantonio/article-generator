#!/usr/bin/env python3
"""
Article Generator - Main Entry Point
Automated article generation system for antoniopedoto.it
"""
import asyncio
import logging
import sys
import signal
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
import json

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from config import config
from news_fetcher import NewsFetcher, NewsItem
from article_generator import ArticleGenerator, GeneratedArticle
from image_handler import ImageHandler
from database import Database
from email_notifier import EmailNotifier
from social_poster import SocialMediaManager
from cyberleo_generator import CyberLeoGenerator, CyberLeoStory
from video_story_generator import VideoStoryGenerator, VideoStory
from youtube_uploader import YouTubeUploader, YouTubeVideoData
from video_generator import CyberLeoVideoGenerator
from llm_client import reset_llm_client
from audio_handler import AudioHandler
from story_validator import StoryValidator, ValidationResult
from podcast_generator import PodcastGenerator
from telegram_notifier import TelegramNotifier, notify_start, notify_published, notify_error, ArticleStatus
from ai_topic_scorer import AITopicScorer, ScoredTopic
from telegram_selector import TelegramArticleSelector

# Setup logging
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "article_generator.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class ArticleGeneratorService:
    """Main service for automated article generation"""

    def __init__(self):
        self.scheduler: Optional[AsyncIOScheduler] = None
        self.news_queue: List[NewsItem] = []
        self.articles_generated_today: int = 0
        self.last_news_fetch: Optional[datetime] = None
        self.running = True

        # Components
        self.article_generator = ArticleGenerator()
        self.cyberleo_generator = CyberLeoGenerator()
        self.video_story_generator = VideoStoryGenerator()
        self.youtube_uploader = YouTubeUploader()
        self.email_notifier = EmailNotifier()
        self.telegram_notifier = TelegramNotifier()
        self.social_manager = SocialMediaManager()
        self.ai_topic_scorer = AITopicScorer()  # AI-powered topic selection
        self.telegram_selector = TelegramArticleSelector()  # Manual article selection via Telegram
        self.db: Optional[Database] = None
        self.cyberleo_stories_today: int = 0
        self.videos_generated_today: int = 0

    async def start(self):
        """Start the article generator service"""
        logger.info("=" * 60)
        logger.info("Starting Article Generator Service")
        logger.info(f"Article interval: {config.ARTICLE_INTERVAL_HOURS} hours")
        logger.info(f"Max articles per day: {config.MAX_ARTICLES_PER_DAY}")
        logger.info("=" * 60)

        # Connect to database
        self.db = Database()
        await self.db.connect()

        # Setup scheduler
        self.scheduler = AsyncIOScheduler()

        # Job 1: Fetch news daily at configured hour
        self.scheduler.add_job(
            self.fetch_daily_news,
            CronTrigger(hour=config.DAILY_SEARCH_HOUR, minute=0),
            id='daily_news_fetch',
            name='Daily News Fetch'
        )

        # Job 2: Generate articles daily at configured hour (e.g., 06:00)
        self.scheduler.add_job(
            self.generate_article_job,
            CronTrigger(hour=config.ARTICLE_PUBLISH_HOUR, minute=0),
            id='article_generation',
            name='Article Generation'
        )
        logger.info(f"Articles scheduled daily at {config.ARTICLE_PUBLISH_HOUR}:00")

        # Job 3: Daily summary email at midnight
        self.scheduler.add_job(
            self.send_daily_summary,
            CronTrigger(hour=23, minute=59),
            id='daily_summary',
            name='Daily Summary Email'
        )

        # Job 4: Reset daily counter at midnight
        self.scheduler.add_job(
            self.reset_daily_counter,
            CronTrigger(hour=0, minute=0),
            id='reset_counter',
            name='Reset Daily Counter'
        )

        # Job 5: CyberLeo stories - TEMPORARILY DISABLED
        # self.scheduler.add_job(
        #     self.generate_cyberleo_story_job,
        #     CronTrigger(hour=config.CYBERLEO_PUBLISH_HOUR, minute=5),  # 5 minuti dopo gli articoli
        #     id='cyberleo_generation',
        #     name='CyberLeo Story Generation'
        # )
        logger.info("CyberLeo stories DISABLED (in standby)")

        # Job 6: YouTube Video Generation (daily at configured hour)
        if config.YOUTUBE_UPLOAD_ENABLED:
            self.scheduler.add_job(
                self.generate_and_upload_video_job,
                CronTrigger(hour=config.VIDEO_PUBLISH_HOUR, minute=0),
                id='youtube_video',
                name='YouTube Video Upload'
            )
            logger.info(f"YouTube video scheduled daily at {config.VIDEO_PUBLISH_HOUR}:00")
        else:
            logger.info("YouTube upload disabled (YOUTUBE_UPLOAD_ENABLED=false)")

        self.scheduler.start()

        # Initial news fetch if queue is empty
        if not self.news_queue:
            await self.fetch_daily_news()

        # Generate first article immediately
        await self.generate_article_job()

        # CyberLeo generation DISABLED (in standby)
        # logger.info("🦁 Starting CyberLeo story generation...")
        # await self.generate_cyberleo_story_job()

        logger.info("Service started successfully (CyberLeo in standby)")

    async def stop(self):
        """Stop the service gracefully"""
        logger.info("Stopping Article Generator Service...")
        self.running = False

        if self.scheduler:
            self.scheduler.shutdown(wait=True)

        if self.db:
            await self.db.close()

        logger.info("Service stopped")

    async def fetch_daily_news(self):
        """Fetch and prioritize news using AI-powered topic scoring"""
        logger.info("Fetching daily news with AI scoring...")

        try:
            # Fetch more news to have better selection pool
            async with NewsFetcher() as fetcher:
                news_items = await fetcher.get_prioritized_news(max_items=50)

            if not news_items:
                logger.warning("No news items fetched")
                return

            logger.info(f"Fetched {len(news_items)} raw news items")

            # Get recent articles for AI to check against
            existing_titles = await self.db.get_recent_article_titles(20)

            # Convert NewsItem to dict for AI scorer
            news_dicts = [
                {
                    "title": item.title,
                    "url": item.url,
                    "source": item.source,
                    "summary": item.summary
                }
                for item in news_items
            ]

            # Use AI to score and rank topics
            logger.info("Running AI topic scoring...")
            scored_topics = await self.ai_topic_scorer.score_topics(
                news_items=news_dicts,
                recent_articles=existing_titles
            )

            if not scored_topics:
                logger.warning("AI scoring returned no topics, falling back to basic filter")
                # Fallback to basic similarity filter
                filtered_news = []
                for item in news_items[:10]:
                    is_dup = any(
                        self._title_similarity(item.title.lower(), t) > 0.35
                        for t in existing_titles
                    )
                    if not is_dup:
                        filtered_news.append(item)
                self.news_queue = filtered_news
            else:
                # Convert ScoredTopic back to NewsItem format, keeping top scored
                # Store suggested_angle in summary for later use
                filtered_news = []
                for scored in scored_topics[:10]:  # Keep top 10
                    if scored.total_score >= 50:  # Minimum score threshold
                        news_item = NewsItem(
                            title=scored.title,
                            url=scored.url,
                            source=scored.source,
                            summary=f"[AI Score: {scored.total_score}] {scored.suggested_angle}\n\n{scored.summary}",
                            priority_score=scored.total_score
                        )
                        filtered_news.append(news_item)
                        logger.info(
                            f"Selected [{scored.total_score}]: {scored.title[:50]}... "
                            f"(O:{scored.originality_score} V:{scored.viral_potential} "
                            f"F:{scored.audience_fit})"
                        )

                self.news_queue = filtered_news

            self.last_news_fetch = datetime.now()
            logger.info(f"News queue updated with {len(self.news_queue)} AI-scored items")

            # Save queue to file for persistence
            self._save_news_queue()

        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            await self.email_notifier.send_error_notification(
                str(e), "Daily News Fetch"
            )

    async def generate_article_job(self):
        """Scheduled job to generate an article"""
        if not self.running:
            return

        # Check daily limit
        if self.articles_generated_today >= config.MAX_ARTICLES_PER_DAY:
            logger.info("Daily article limit reached, skipping")
            return

        # Check if we have news in queue
        if not self.news_queue:
            logger.warning("News queue is empty, fetching new news...")
            await self.fetch_daily_news()

            if not self.news_queue:
                logger.error("No news available to generate articles")
                return

        # Get next news item
        news_item = self.news_queue.pop(0)
        logger.info(f"Processing: {news_item.title}")

        # Notify Telegram - article generation started
        notify_start(news_item.title, "technical")

        try:
            # Generate article
            article = await self.article_generator.generate_article(news_item)

            if not article:
                logger.error(f"Failed to generate article for: {news_item.title}")
                return

            # Download cover image
            async with ImageHandler() as img_handler:
                cover_image_path = await img_handler.get_article_image(
                    article.slug,
                    article.cover_image_prompt
                )

            # Insert into database
            article_id = await self.db.insert_article(article, cover_image_path)

            if article_id:
                # Add tags
                await self.db.add_article_tags(article_id, article.suggested_tags)

                self.articles_generated_today += 1

                logger.info(f"Article published: #{article_id} - {article.title}")

                # Send email notification
                await self.email_notifier.send_notification(article, article_id)

                # Post to social media
                social_results = {}
                if config.SOCIAL_POSTING_ENABLED:
                    logger.info("Posting to social media...")
                    social_results = await self.social_manager.post_article(article, article_id)
                    for platform, result in social_results.items():
                        success = result.get("success", False) if isinstance(result, dict) else result
                        status = "OK" if success else "FAILED"
                        logger.info(f"  {platform}: {status}")

                # Notify Telegram - article published
                notify_published(
                    title=article.title,
                    article_type="technical",
                    article_id=article_id,
                    slug=article.slug,
                    social_results=social_results
                )

                # Generate podcast for the article
                try:
                    logger.info("🎙️ Generating podcast for article...")
                    podcast_gen = PodcastGenerator()
                    podcast = await podcast_gen.generate_podcast(article_id=article_id)
                    if podcast:
                        logger.info(f"🎙️ Podcast generated: {podcast.title} ({podcast.duration_seconds}s)")
                    else:
                        logger.warning("🎙️ Failed to generate podcast")
                    await podcast_gen.close_db()
                except Exception as e:
                    logger.error(f"🎙️ Error generating podcast: {e}")

                # Save progress
                self._save_progress()

            else:
                logger.error("Failed to insert article into database")

        except Exception as e:
            logger.error(f"Error generating article: {e}")
            notify_error(news_item.title, str(e), "generation")
            await self.email_notifier.send_error_notification(
                str(e), f"Article Generation: {news_item.title}"
            )

    async def generate_article_with_selection(self):
        """
        Generate article with manual selection via Telegram.

        Flow:
        1. Fetch and score news with AI
        2. Send top 10 options to Telegram
        3. Wait for user selection
        4. Generate the selected article
        """
        logger.info("=" * 60)
        logger.info("ARTICLE GENERATION WITH MANUAL SELECTION")
        logger.info("=" * 60)

        # Connect to database
        if not self.db:
            self.db = Database()
            await self.db.connect()

        # Step 1: Fetch and score news
        logger.info("[1/4] Fetching and scoring news...")
        async with NewsFetcher() as fetcher:
            news_items = await fetcher.get_prioritized_news(max_items=50)

        if not news_items:
            logger.error("No news items fetched")
            return

        # Get recent articles for AI scoring
        recent_titles = await self.db.get_recent_article_titles(20)

        # Convert to dicts for AI scorer
        news_dicts = [
            {"title": item.title, "url": item.url, "source": item.source, "summary": item.summary}
            for item in news_items
        ]

        # Score with AI
        logger.info("[2/4] Running AI topic scoring...")
        scored_topics = await self.ai_topic_scorer.score_topics(news_dicts, recent_titles)

        if not scored_topics:
            logger.error("AI scoring returned no topics")
            return

        # Step 2: Send to Telegram and wait for selection
        logger.info("[3/4] Sending options to Telegram...")
        selected_topic = await self.telegram_selector.select_article(scored_topics[:10])

        if not selected_topic:
            logger.info("No article selected, aborting")
            return

        # Step 3: Generate the selected article
        logger.info(f"[4/4] Generating article: {selected_topic.title[:50]}...")

        # Convert ScoredTopic to NewsItem for article generator
        news_item = NewsItem(
            title=selected_topic.title,
            url=selected_topic.url,
            source=selected_topic.source,
            summary=f"[AI Score: {selected_topic.total_score}] {selected_topic.suggested_angle}\n\n{selected_topic.summary}",
            priority_score=selected_topic.total_score
        )

        # Notify Telegram - article generation started
        notify_start(news_item.title, "technical")

        try:
            # Generate article
            article = await self.article_generator.generate_article(news_item)

            if not article:
                logger.error(f"Failed to generate article for: {news_item.title}")
                return

            # Download cover image
            async with ImageHandler() as img_handler:
                cover_image_path = await img_handler.get_article_image(
                    article.slug,
                    article.cover_image_prompt
                )

            # Insert into database
            article_id = await self.db.insert_article(article, cover_image_path)

            if article_id:
                # Add tags
                await self.db.add_article_tags(article_id, article.suggested_tags)

                logger.info(f"Article published: #{article_id} - {article.title}")

                # Send email notification
                await self.email_notifier.send_notification(article, article_id)

                # Post to social media
                social_results = {}
                if config.SOCIAL_POSTING_ENABLED:
                    logger.info("Posting to social media...")
                    social_results = await self.social_manager.post_article(article, article_id)
                    for platform, result in social_results.items():
                        success = result.get("success", False) if isinstance(result, dict) else result
                        status = "OK" if success else "FAILED"
                        logger.info(f"  {platform}: {status}")

                # Notify Telegram - article published
                notify_published(
                    title=article.title,
                    article_type="technical",
                    article_id=article_id,
                    slug=article.slug,
                    social_results=social_results
                )

                # Generate podcast for the article
                try:
                    logger.info("Generating podcast for article...")
                    podcast_gen = PodcastGenerator()
                    podcast = await podcast_gen.generate_podcast(article_id=article_id)
                    if podcast:
                        logger.info(f"Podcast generated: {podcast.title} ({podcast.duration_seconds}s)")
                    await podcast_gen.close_db()
                except Exception as e:
                    logger.error(f"Error generating podcast: {e}")

                logger.info("=" * 60)
                logger.info("ARTICLE GENERATION COMPLETE!")
                logger.info(f"URL: https://antoniopedoto.it/articles/{article.slug}")
                logger.info("=" * 60)

            else:
                logger.error("Failed to insert article into database")

        except Exception as e:
            logger.error(f"Error generating article: {e}")
            notify_error(news_item.title, str(e), "generation")
            await self.email_notifier.send_error_notification(
                str(e), f"Article Generation: {news_item.title}"
            )

    async def send_daily_summary(self):
        """Send daily summary email"""
        try:
            # Get today's articles from database
            articles_today = await self.db.get_article_count_today()
            recent_titles = await self.db.get_recent_article_titles(20)

            await self.email_notifier.send_daily_summary(
                articles_count=articles_today,
                articles_titles=recent_titles,
                errors_count=0  # TODO: track errors
            )

        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")

    async def reset_daily_counter(self):
        """Reset the daily article counter and LLM fallback state"""
        logger.info(f"Resetting daily counter. Articles generated today: {self.articles_generated_today}")
        logger.info(f"CyberLeo stories generated today: {self.cyberleo_stories_today}")
        self.articles_generated_today = 0
        self.cyberleo_stories_today = 0
        # Reset LLM fallback state so we try OpenAI again each day
        reset_llm_client()
        logger.info("LLM fallback state reset for new day")

    async def generate_and_upload_video_job(self):
        """Generate a CyberLeo video and upload to YouTube"""
        if not self.running:
            return

        # Check daily limit
        if self.videos_generated_today >= config.MAX_VIDEOS_PER_DAY:
            logger.info("Daily video limit reached, skipping")
            return

        logger.info("Generating and uploading YouTube video...")

        try:
            # 1. Generate NEW video story (not from existing DB stories)
            video_story = await self.video_story_generator.generate_video_story()
            if not video_story:
                logger.error("Failed to generate video story")
                return

            logger.info(f"Story generated: {video_story.title}")

            # 2. Generate video WITHOUT subtitles
            video_gen = CyberLeoVideoGenerator(include_subtitles=False)
            video_path = await video_gen.generate_video_from_story(video_story)

            if not video_path or not video_path.exists():
                logger.error("Failed to generate video file")
                return

            logger.info(f"Video generated: {video_path}")

            # 3. Insert video story into database as article
            article_id = await self._insert_video_story_as_article(video_story)
            story_url = f"https://antoniopedoto.it/articles/{video_story.slug}"

            # 4. Record video in tracking table
            video_record_id = await self.db.insert_video_record({
                'story_id': article_id,
                'title': video_story.title,
                'title_en': video_story.title_en,
                'topic_id': video_story.topic_id,
                'video_file_path': str(video_path)
            })

            # 5. Upload to YouTube if enabled
            if config.YOUTUBE_UPLOAD_ENABLED and self.youtube_uploader.is_configured():
                youtube_video = YouTubeVideoData(
                    file_path=video_path,
                    title=video_story.youtube_title,
                    description=video_story.youtube_description,
                    tags=video_story.youtube_tags,
                    made_for_kids=True
                )

                video_id = await self.youtube_uploader.upload_with_retry(youtube_video)

                if video_id:
                    youtube_url = f"https://www.youtube.com/watch?v={video_id}"

                    # Update database with YouTube URL
                    if video_record_id:
                        await self.db.update_video_youtube_status(
                            video_record_id, video_id, youtube_url
                        )

                    self.videos_generated_today += 1
                    logger.info(f"Video uploaded: {youtube_url}")

                    # Post to social media
                    if config.SOCIAL_POSTING_ENABLED:
                        social_article = type('obj', (object,), {
                            'title': f"Nuovo video CyberLeo: {video_story.title}",
                            'excerpt': f"Guarda il video: {youtube_url}",
                            'slug': video_story.slug,
                            'content': video_story.youtube_description
                        })()
                        await self.social_manager.post_article(social_article, article_id)

                else:
                    logger.error("Failed to upload video to YouTube")
                    if video_record_id:
                        await self.db.update_video_status(video_record_id, 'failed')
            else:
                logger.info("YouTube upload skipped (not configured or disabled)")
                self.videos_generated_today += 1

        except Exception as e:
            logger.error(f"Error in video generation job: {e}")
            await self.email_notifier.send_error_notification(
                str(e), "YouTube Video Generation"
            )

    async def _insert_video_story_as_article(self, story: VideoStory) -> Optional[int]:
        """Insert a video story into the articles database"""
        try:
            cyberleo_category_id = 13

            # Build content from scenes
            content_parts = [f"# {story.title}\n\n"]
            content_parts.append(f"*{story.excerpt}*\n\n")
            content_parts.append("---\n\n")

            for i, scene in enumerate(story.scenes, 1):
                content_parts.append(f"**Scena {i}:** {scene['narration']}\n\n")

            content_parts.append("---\n\n")
            content_parts.append(f"**Morale:** {story.moral}\n\n")
            content_parts.append("Alla prossima avventura!\n")

            content = "".join(content_parts)

            result = await self.db.pool.fetchrow("""
                INSERT INTO articles (
                    title, title_en, slug, slug_en, excerpt, excerpt_en,
                    content, content_en, tldr, tldr_en,
                    meta_title, meta_title_en, meta_description, meta_description_en,
                    meta_keywords, meta_keywords_en,
                    category_id, author_id, published, priority, media_type
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21)
                RETURNING id
            """,
                story.title,
                story.title_en,
                story.slug,
                story.slug,
                story.excerpt,
                story.excerpt_en,
                content,
                content,  # Same content for EN for now
                story.moral,
                story.moral_en,
                f"{story.title} | CyberLeo Video",
                f"{story.title_en} | CyberLeo Video",
                story.excerpt[:160],
                story.excerpt_en[:160],
                "cyberleo, video, sicurezza bambini, youtube",
                "cyberleo, video, kids safety, youtube",
                cyberleo_category_id,
                config.DEFAULT_AUTHOR_ID,
                True,
                50,
                'video'
            )

            return result['id'] if result else None

        except Exception as e:
            logger.error(f"Error inserting video story: {e}")
            return None

    async def generate_cyberleo_story_job(self):
        """
        Generate a CyberLeo story for children with full validation.

        Workflow:
        1. Generate story content
        2. Generate cover image and scene illustrations
        3. Generate audio narration for each page
        4. VALIDATE alignment between pages, images, and audio
        5. AUTO-CORRECT missing components
        6. Only publish if validation passes
        """
        if not self.running:
            return

        logger.info("🦁 Generating CyberLeo story with validation...")
        MAX_VALIDATION_ATTEMPTS = 2

        # Notify Telegram - CyberLeo generation started
        notify_start("CyberLeo Story", "cyberleo")

        try:
            # Step 1: Generate story
            story = await self.cyberleo_generator.generate_story()

            if not story:
                logger.error("❌ Failed to generate CyberLeo story")
                notify_error("CyberLeo Story", "Failed to generate story content", "generation")
                return

            logger.info(f"🦁 Story generated: {story.title}")

            # Step 2: Generate images
            scene_images = []
            cover_image_path = None

            async with ImageHandler() as img_handler:
                # Generate cover image
                cover_image_path = await img_handler.get_cyberleo_image(
                    story.slug,
                    story.cover_image_prompt
                )

                # Generate scene illustrations
                if story.scenes:
                    logger.info(f"🎨 Generating {len(story.scenes)} scene illustrations...")
                    scene_images = await img_handler.generate_cyberleo_scene_images(
                        story.slug,
                        story.scenes
                    )
                    logger.info(f"🎨 Generated {len(scene_images)} scene images")

                # Fallback: use scene_1 as cover if cover generation failed
                if not cover_image_path and scene_images:
                    import shutil
                    scene1_path = config.CYBERLEO_UPLOADS_DIR / story.slug / "scene_1.jpg"
                    cover_path = config.CYBERLEO_UPLOADS_DIR / story.slug / "cover.jpg"
                    if scene1_path.exists():
                        shutil.copy(scene1_path, cover_path)
                        cover_image_path = f"/uploads/stories/{story.slug}/cover.jpg"
                        logger.info(f"🎨 Cover fallback: copied scene_1.jpg as cover")

            # Step 3: Generate audio narration
            logger.info("🎤 Generating audio narration...")
            audio_handler = AudioHandler()

            # Use StoryValidator's page splitting for consistency
            validator = StoryValidator(
                audio_handler=audio_handler,
                image_handler=None  # Will create new handler for corrections
            )
            story_pages = validator.split_content_into_pages(story.content)
            logger.info(f"📖 Story divided into {len(story_pages)} pages")

            audio_files = await audio_handler.generate_story_audio(story.slug, story_pages)
            logger.info(f"🎤 Generated {len(audio_files)} audio files")

            # Step 4: VALIDATE with auto-correction
            logger.info("🔍 Validating story components...")

            # Create handlers for correction if needed
            async with ImageHandler() as correction_img_handler:
                correction_audio_handler = AudioHandler()

                validator = StoryValidator(
                    audio_handler=correction_audio_handler,
                    image_handler=correction_img_handler
                )

                validation_result = await validator.validate_story(
                    story=story,
                    slug=story.slug,
                    cover_image_path=cover_image_path,
                    scene_images=[s['path'] if isinstance(s, dict) else s for s in scene_images],
                    audio_files=[a['path'] if isinstance(a, dict) else a for a in audio_files],
                    auto_correct=True
                )

            # Log validation report
            report = validator.generate_validation_report(validation_result, story.slug)
            for line in report.split('\n'):
                logger.info(line)

            # Step 5: Check if we can publish
            if not validation_result.can_publish:
                logger.error("❌ VALIDATION FAILED - Story NOT published")
                for error in validation_result.errors:
                    logger.error(f"   ❌ {error}")

                # Try one more time with corrections
                if validation_result.corrections_made:
                    logger.info("🔄 Attempting second validation after corrections...")

                    validation_result = await validator.validate_story(
                        story=story,
                        slug=story.slug,
                        cover_image_path=cover_image_path,
                        scene_images=[s['path'] if isinstance(s, dict) else s for s in scene_images],
                        audio_files=[a['path'] if isinstance(a, dict) else a for a in audio_files],
                        auto_correct=False  # Don't try corrections again
                    )

                    if not validation_result.can_publish:
                        logger.error("❌ Second validation also failed - Story NOT published")
                        await self.email_notifier.send_error_notification(
                            f"CyberLeo story validation failed: {story.title}\n" +
                            "\n".join(validation_result.errors),
                            "CyberLeo Validation"
                        )
                        notify_error(story.title, "Validation failed after corrections", "validation")
                        return

            # Step 6: PUBLISH (only if validation passed)
            logger.info("✅ VALIDATION PASSED - Publishing story...")

            # Update cover_image_path from validation stats
            if validation_result.stats.get('cover_exists'):
                if not cover_image_path:
                    cover_image_path = f"/uploads/stories/{story.slug}/cover.jpg"

            article_id = await self._insert_cyberleo_story(story, cover_image_path)

            if article_id:
                self.cyberleo_stories_today += 1

                logger.info(f"🦁✅ CyberLeo story published: #{article_id} - {story.title}")
                logger.info(f"🔗 https://antoniopedoto.it/articles/{story.slug}")

                # Log final stats
                stats = validation_result.stats
                logger.info(
                    f"📊 Final stats: pages={stats['total_pages']}, "
                    f"audio={stats['pages_with_audio']}, "
                    f"images={stats['pages_with_image']}, "
                    f"cover={'✓' if stats['cover_exists'] else '✗'}"
                )

                # Post to social media if enabled
                social_results = {}
                if config.SOCIAL_POSTING_ENABLED:
                    social_article = type('obj', (object,), {
                        'title': story.title,
                        'excerpt': story.excerpt,
                        'slug': story.slug,
                        'content': story.content
                    })()
                    social_results = await self.social_manager.post_article(social_article, article_id)

                # Notify Telegram - CyberLeo story published
                notify_published(
                    title=story.title,
                    article_type="cyberleo",
                    article_id=article_id,
                    slug=story.slug,
                    social_results=social_results
                )

            else:
                logger.error("❌ Failed to insert CyberLeo story into database")
                notify_error(story.title, "Failed to insert into database", "publication")

        except Exception as e:
            logger.error(f"🦁❌ Error generating CyberLeo story: {e}")
            import traceback
            logger.error(traceback.format_exc())
            notify_error("CyberLeo Story", str(e), "generation")

    async def _insert_cyberleo_story(self, story: CyberLeoStory, cover_image_path: str) -> Optional[int]:
        """Insert a CyberLeo story into the database"""
        try:
            # Get or create CyberLeo category (ID 13)
            cyberleo_category_id = 13

            # Check if category exists, if not create it
            category = await self.db.pool.fetchrow(
                "SELECT id FROM categories WHERE id = $1", cyberleo_category_id
            )

            if not category:
                await self.db.pool.execute("""
                    INSERT INTO categories (id, name, name_en, slug, description, description_en, icon)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (id) DO NOTHING
                """,
                    cyberleo_category_id,
                    "CyberLeo - Storie per Bambini",
                    "CyberLeo - Kids Stories",
                    "cyberleo",
                    "Storie di sicurezza informatica per bambini con CyberLeo il leoncino digitale",
                    "Internet safety stories for children with CyberLeo the digital lion cub",
                    "shield"
                )
                logger.info("Created CyberLeo category")

            # Insert article
            result = await self.db.pool.fetchrow("""
                INSERT INTO articles (
                    title, title_en, slug, slug_en, excerpt, excerpt_en,
                    content, content_en, tldr, tldr_en,
                    meta_title, meta_title_en, meta_description, meta_description_en,
                    meta_keywords, meta_keywords_en,
                    cover_image, category_id, author_id, published, priority
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21)
                RETURNING id
            """,
                story.title,
                story.title_en,
                story.slug,
                story.slug,  # Same slug for EN
                story.excerpt,
                story.excerpt_en,
                story.content,
                story.content_en,
                story.moral,  # Use moral as TLDR
                story.moral,
                f"{story.title} | CyberLeo",
                f"{story.title_en} | CyberLeo",
                story.excerpt[:160],
                story.excerpt_en[:160] if story.excerpt_en else story.excerpt[:160],
                "cyberleo, sicurezza bambini, favole digitali, educazione informatica",
                "cyberleo, kids safety, digital stories, computer education",
                cover_image_path,
                cyberleo_category_id,
                config.DEFAULT_AUTHOR_ID,
                True,  # Published
                50  # Medium priority
            )

            article_id = result['id']

            # Add tags
            for tag_name in story.tags:
                await self.db.add_article_tags(article_id, [tag_name])

            return article_id

        except Exception as e:
            logger.error(f"Error inserting CyberLeo story: {e}")
            return None

    def _split_story_into_pages(self, content: str) -> List[str]:
        """Split story content into pages for audio generation.

        IMPORTANTE: Questo metodo DEVE usare lo stesso threshold (> 50) di
        cyberleo_generator._split_content_into_pages() per garantire che
        il numero di pagine audio corrisponda al numero di scene/immagini.
        """
        import re

        if not content:
            return []

        # Split by markdown headers or double newlines
        # THRESHOLD > 50 per allineamento con scene (NON usare > 30!)
        sections = re.split(r'(?=##\s)|(?=\n\n(?=[A-Z"🦁✨]))', content)
        sections = [s.strip() for s in sections if s.strip() and len(s.strip()) > 50]

        final_pages = []
        for section in sections:
            # If section is too long, split it further
            if len(section) > 800:
                paragraphs = section.split('\n\n')
                current_page = ''
                for para in paragraphs:
                    if len(current_page) + len(para) > 600:
                        if current_page.strip():
                            final_pages.append(current_page.strip())
                        current_page = para
                    else:
                        current_page += ('\n\n' if current_page else '') + para
                if current_page.strip():
                    final_pages.append(current_page.strip())
            else:
                final_pages.append(section)

        # Ensure we have at least a few pages
        if len(final_pages) < 3 and content:
            words = content.split()
            words_per_page = max(100, len(words) // 5)
            final_pages = []
            for i in range(0, len(words), words_per_page):
                page = ' '.join(words[i:i + words_per_page])
                if page.strip():
                    final_pages.append(page.strip())

        return final_pages  # Tutte le pagine (ogni pagina avrà un'immagine)

    def _validate_cyberleo_story(
        self,
        story: CyberLeoStory,
        cover_image_path: Optional[str],
        scene_images: list,
        audio_files: list,
        story_pages: list
    ) -> dict:
        """
        Valida che tutti i componenti della storia siano allineati.

        Verifica:
        1. Cover image esiste
        2. Numero scene = numero immagini scene generate
        3. Numero pagine = numero audio files
        4. Numero scene ~= numero pagine (tolleranza ±2)

        Returns:
            dict con 'valid' (bool) e 'warnings' (list[str])
        """
        warnings = []
        valid = True

        # 1. Cover image
        if not cover_image_path:
            warnings.append("Cover image mancante")
            valid = False

        # 2. Scene images vs scenes expected
        num_scenes = len(story.scenes) if story.scenes else 0
        num_scene_images = len(scene_images) if scene_images else 0

        if num_scene_images < num_scenes:
            warnings.append(
                f"Scene images incomplete: {num_scene_images}/{num_scenes} generate"
            )
            # Non fallisce ma avvisa

        # 3. Audio files vs pages
        num_pages = len(story_pages) if story_pages else 0
        num_audio = len(audio_files) if audio_files else 0

        if num_audio != num_pages:
            warnings.append(
                f"Audio-pagine mismatch: {num_audio} audio vs {num_pages} pagine"
            )
            valid = False

        # 4. Scene images vs audio (dovrebbero corrispondere)
        if abs(num_scene_images - num_audio) > 2:
            warnings.append(
                f"Scene-audio mismatch: {num_scene_images} immagini vs {num_audio} audio"
            )

        # 5. Verifica file esistono su disco
        if cover_image_path:
            cover_file = config.CYBERLEO_UPLOADS_DIR / story.slug / "cover.jpg"
            if not cover_file.exists():
                warnings.append(f"Cover file non trovato su disco: {cover_file}")
                valid = False

        # Log summary
        logger.info(
            f"📊 Validazione story {story.slug}: "
            f"cover={'✓' if cover_image_path else '✗'}, "
            f"scene={num_scene_images}/{num_scenes}, "
            f"audio={num_audio}/{num_pages}"
        )

        return {
            'valid': valid and len(warnings) == 0,
            'warnings': warnings,
            'stats': {
                'scenes_expected': num_scenes,
                'scenes_generated': num_scene_images,
                'pages': num_pages,
                'audio_files': num_audio,
                'cover_exists': bool(cover_image_path)
            }
        }

    def _title_similarity(self, title1: str, title2: str) -> float:
        """Calculate similarity between two titles (improved algorithm)"""
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
                      'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
                      'would', 'could', 'should', 'may', 'might', 'must', 'shall',
                      'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in',
                      'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into',
                      'through', 'during', 'before', 'after', 'above', 'below',
                      'between', 'under', 'again', 'further', 'then', 'once',
                      'here', 'there', 'when', 'where', 'why', 'how', 'all',
                      'each', 'few', 'more', 'most', 'other', 'some', 'such',
                      'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than',
                      'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because',
                      'it', 'its', 'this', 'that', 'these', 'those', 'new', 'says',
                      'said', 'announced', 'launches', 'unveils', 'reveals'}

        words1 = set(w for w in title1.lower().split() if w not in stop_words and len(w) > 2)
        words2 = set(w for w in title2.lower().split() if w not in stop_words and len(w) > 2)

        if not words1 or not words2:
            return 0.0

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def _save_news_queue(self):
        """Save news queue to file for persistence"""
        queue_file = Path(__file__).parent / "data" / "news_queue.json"
        queue_file.parent.mkdir(exist_ok=True)

        data = [
            {
                "title": item.title,
                "url": item.url,
                "source": item.source,
                "summary": item.summary,
                "priority_score": item.priority_score
            }
            for item in self.news_queue
        ]

        with open(queue_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _load_news_queue(self):
        """Load news queue from file"""
        queue_file = Path(__file__).parent / "data" / "news_queue.json"

        if queue_file.exists():
            try:
                with open(queue_file, 'r') as f:
                    data = json.load(f)

                self.news_queue = [
                    NewsItem(
                        title=item['title'],
                        url=item['url'],
                        source=item['source'],
                        summary=item['summary'],
                        priority_score=item['priority_score']
                    )
                    for item in data
                ]
                logger.info(f"Loaded {len(self.news_queue)} items from queue file")

            except Exception as e:
                logger.error(f"Error loading news queue: {e}")

    def _save_progress(self):
        """Save progress to file"""
        progress_file = Path(__file__).parent / "data" / "progress.json"
        progress_file.parent.mkdir(exist_ok=True)

        data = {
            "articles_generated_today": self.articles_generated_today,
            "last_news_fetch": self.last_news_fetch.isoformat() if self.last_news_fetch else None,
            "queue_size": len(self.news_queue),
            "updated_at": datetime.now().isoformat()
        }

        with open(progress_file, 'w') as f:
            json.dump(data, f, indent=2)


async def run_single_article():
    """Run a single article generation (for testing)"""
    logger.info("Running single article generation...")

    service = ArticleGeneratorService()
    service.db = Database()
    await service.db.connect()

    try:
        await service.fetch_daily_news()
        await service.generate_article_job()
    finally:
        await service.db.close()


async def run_select_article():
    """Run article generation with manual selection via Telegram"""
    logger.info("Running article generation with Telegram selection...")

    service = ArticleGeneratorService()

    try:
        await service.generate_article_with_selection()
    finally:
        if service.db:
            await service.db.close()


async def run_custom_article(topic: str):
    """Generate an article from a custom topic/title"""
    logger.info(f"Generating article for custom topic: {topic}")

    # Create a custom NewsItem from the topic
    custom_news = NewsItem(
        title=topic,
        url="https://antoniopedoto.it",
        source="Articolo Personalizzato",
        summary=f"Articolo approfondito su: {topic}",
        priority_score=100
    )

    # Initialize components
    db = Database()
    await db.connect()

    article_gen = ArticleGenerator()
    email_notifier = EmailNotifier()

    try:
        # Generate the article
        print(f"\n{'='*60}")
        print(f"Generazione articolo: {topic}")
        print(f"{'='*60}\n")

        article = await article_gen.generate_article(custom_news)

        if not article:
            print("❌ Errore nella generazione dell'articolo")
            return

        print(f"✅ Articolo generato: {article.title}")

        # Download cover image
        async with ImageHandler() as img_handler:
            cover_image_path = await img_handler.get_article_image(
                article.slug,
                article.cover_image_prompt
            )

        if cover_image_path:
            print(f"✅ Immagine scaricata: {cover_image_path}")
        else:
            print("⚠️ Immagine non disponibile")

        # Insert into database
        article_id = await db.insert_article(article, cover_image_path)

        if article_id:
            # Add tags
            await db.add_article_tags(article_id, article.suggested_tags)

            print(f"\n{'='*60}")
            print(f"✅ ARTICOLO PUBBLICATO!")
            print(f"{'='*60}")
            print(f"ID: {article_id}")
            print(f"Titolo IT: {article.title}")
            print(f"Titolo EN: {article.title_en}")
            print(f"Slug: {article.slug}")
            print(f"Tags: {', '.join(article.suggested_tags)}")
            print(f"Lunghezza IT: {len(article.content)} caratteri")
            print(f"Lunghezza EN: {len(article.content_en)} caratteri")
            print(f"\n🔗 Link: https://antoniopedoto.it/article/{article.slug}")
            print(f"{'='*60}\n")

            # Send email notification
            await email_notifier.send_notification(article, article_id)

            # Post to social media
            if config.SOCIAL_POSTING_ENABLED:
                print("📢 Pubblicazione sui social media...")
                social_manager = SocialMediaManager()
                social_results = await social_manager.post_article(article, article_id)
                for platform, success in social_results.items():
                    status = "✅" if success else "❌"
                    print(f"  {status} {platform}")

            # Generate podcast for the article
            try:
                print("\n🎙️ Generazione podcast...")
                podcast_gen = PodcastGenerator()
                podcast = await podcast_gen.generate_podcast(article_id=article_id)
                if podcast:
                    print(f"🎙️ Podcast generato: {podcast.title}")
                    print(f"   Durata: {podcast.duration_seconds}s")
                    print(f"   File: {podcast.audio_path}")
                else:
                    print("⚠️ Podcast non generato")
                await podcast_gen.close_db()
            except Exception as e:
                print(f"⚠️ Errore generazione podcast: {e}")

        else:
            print("❌ Errore nell'inserimento nel database")

    except Exception as e:
        logger.error(f"Error generating custom article: {e}")
        print(f"❌ Errore: {e}")

    finally:
        await db.close()


async def run_service():
    """Run the full service"""
    service = ArticleGeneratorService()

    # Handle signals for graceful shutdown
    loop = asyncio.get_event_loop()

    def signal_handler():
        logger.info("Received shutdown signal")
        asyncio.create_task(service.stop())

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, signal_handler)

    try:
        await service.start()

        # Keep running
        while service.running:
            await asyncio.sleep(60)

    except KeyboardInterrupt:
        pass
    finally:
        await service.stop()


async def run_video_generation(upload: bool = True):
    """Generate a CyberLeo video and optionally upload to YouTube"""
    logger.info("Generating CyberLeo video...")

    db = Database()
    await db.connect()

    video_gen = VideoStoryGenerator()
    uploader = YouTubeUploader()

    try:
        print("\nCyberLeo Video Generator")
        print("=" * 50)

        # 1. Generate story
        topic = video_gen.get_next_topic()
        print(f"Topic: {topic['title']}")
        print(f"Description: {topic['description']}")

        video_story = await video_gen.generate_video_story(topic)

        if not video_story:
            print("Failed to generate story")
            return

        print(f"\nStory: {video_story.title}")
        print(f"Scenes: {len(video_story.scenes)}")

        # 2. Generate video without subtitles
        print("\nGenerating video (no subtitles)...")
        generator = CyberLeoVideoGenerator(include_subtitles=False)
        video_path = await generator.generate_video_from_story(video_story)

        if not video_path or not video_path.exists():
            print("Failed to generate video")
            return

        print(f"Video: {video_path}")
        print(f"Size: {video_path.stat().st_size / 1024 / 1024:.1f} MB")

        # 3. Upload to YouTube if requested
        if upload and config.YOUTUBE_UPLOAD_ENABLED:
            if not uploader.is_configured():
                print("\nYouTube not configured.")
                print(f"1. Download client_secrets.json from Google Cloud Console")
                print(f"2. Save to: {uploader.credentials_file}")
                print(f"3. Set YOUTUBE_CHANNEL_ID in .env")
                print(f"4. Run: python main.py --mode video")
                return

            print("\nUploading to YouTube...")

            youtube_video = YouTubeVideoData(
                file_path=video_path,
                title=video_story.youtube_title,
                description=video_story.youtube_description,
                tags=video_story.youtube_tags,
                made_for_kids=True
            )

            video_id = await uploader.upload_with_retry(youtube_video)

            if video_id:
                youtube_url = f"https://www.youtube.com/watch?v={video_id}"
                print(f"\nVIDEO UPLOADED!")
                print(f"YouTube URL: {youtube_url}")

                # Save to database
                await db.insert_video_record({
                    'title': video_story.title,
                    'title_en': video_story.title_en,
                    'topic_id': video_story.topic_id,
                    'video_file_path': str(video_path)
                })

            else:
                print("Upload failed")

        else:
            print("\nVideo generated (upload skipped)")
            print(f"File: {video_path}")

        print("\n" + "=" * 50)

    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"Error: {e}")

    finally:
        await db.close()


async def run_cyberleo_story():
    """Generate a single CyberLeo story with full validation"""
    logger.info("Generating CyberLeo story with validation...")

    db = Database()
    await db.connect()

    generator = CyberLeoGenerator()

    try:
        # Show available topics
        print("\n🦁 CyberLeo Story Generator (con Validazione) 🦁")
        print("=" * 60)

        topic = generator.get_next_topic()
        print(f"📚 Argomento selezionato: {topic['title']}")
        print(f"📖 Descrizione: {topic['description']}")
        print(f"💡 Morale: {topic['moral']}")
        print("=" * 60)

        # Step 1: Generate story
        story = await generator.generate_story(topic)

        if not story:
            print("❌ Errore nella generazione della storia")
            return

        print(f"\n✅ Storia generata: {story.title}")

        # Step 2: Generate images
        scene_images = []
        cover_image_path = None

        async with ImageHandler() as img_handler:
            cover_image_path = await img_handler.get_cyberleo_image(
                story.slug,
                story.cover_image_prompt
            )

            if cover_image_path:
                print(f"✅ Immagine copertina: {cover_image_path}")

            # Generate scene illustrations
            if story.scenes:
                print(f"🎨 Generando {len(story.scenes)} scene illustrate...")
                scene_images = await img_handler.generate_cyberleo_scene_images(
                    story.slug,
                    story.scenes
                )
                print(f"✅ Generate {len(scene_images)} immagini delle scene")

            # Fallback: use scene_1 as cover
            if not cover_image_path and scene_images:
                import shutil
                scene1_path = config.CYBERLEO_UPLOADS_DIR / story.slug / "scene_1.jpg"
                cover_path = config.CYBERLEO_UPLOADS_DIR / story.slug / "cover.jpg"
                if scene1_path.exists():
                    shutil.copy(scene1_path, cover_path)
                    cover_image_path = f"/uploads/stories/{story.slug}/cover.jpg"
                    print(f"✅ Cover fallback: copiato scene_1.jpg come cover")

        # Step 3: Generate audio narration
        print("🎤 Generando narrazione audio...")
        audio_handler = AudioHandler()

        # Use StoryValidator's page splitting for consistency
        validator = StoryValidator()
        pages = validator.split_content_into_pages(story.content)
        print(f"📖 Storia divisa in {len(pages)} pagine")

        audio_files = await audio_handler.generate_story_audio(story.slug, pages)
        print(f"✅ Generati {len(audio_files)} file audio")

        # Step 4: VALIDATE with auto-correction
        print("\n🔍 Validazione componenti storia...")

        async with ImageHandler() as correction_img_handler:
            correction_audio_handler = AudioHandler()

            validator = StoryValidator(
                audio_handler=correction_audio_handler,
                image_handler=correction_img_handler
            )

            validation_result = await validator.validate_story(
                story=story,
                slug=story.slug,
                cover_image_path=cover_image_path,
                scene_images=[s['path'] if isinstance(s, dict) else s for s in scene_images],
                audio_files=[a['path'] if isinstance(a, dict) else a for a in audio_files],
                auto_correct=True
            )

        # Print validation report
        report = validator.generate_validation_report(validation_result, story.slug)
        print(report)

        # Step 5: Check if we can publish
        if not validation_result.can_publish:
            print("\n❌ VALIDAZIONE FALLITA - Storia NON pubblicata")
            for error in validation_result.errors:
                print(f"   ❌ {error}")
            print("\n⚠️ Correggi manualmente i problemi e riprova.")
            return

        # Step 6: PUBLISH
        print("\n✅ VALIDAZIONE PASSATA - Pubblicazione storia...")

        service = ArticleGeneratorService()
        service.db = db

        article_id = await service._insert_cyberleo_story(story, cover_image_path)

        if article_id:
            print(f"\n{'='*60}")
            print(f"🦁✅ STORIA CYBERLEO PUBBLICATA!")
            print(f"{'='*60}")
            print(f"ID: {article_id}")
            print(f"Titolo IT: {story.title}")
            print(f"Titolo EN: {story.title_en}")
            print(f"Slug: {story.slug}")
            print(f"Argomento: {story.topic}")
            print(f"Morale: {story.moral}")
            print(f"Tags: {', '.join(story.tags)}")

            # Final stats
            stats = validation_result.stats
            print(f"\n📊 Componenti finali:")
            print(f"   - Pagine: {stats['total_pages']}")
            print(f"   - Audio: {stats['pages_with_audio']}/{stats['total_pages']}")
            print(f"   - Immagini: {stats['pages_with_image']}/{stats['total_pages']}")
            print(f"   - Cover: {'✓' if stats['cover_exists'] else '✗'}")

            print(f"\n🔗 Link: https://antoniopedoto.it/articles/{story.slug}")
            print(f"{'='*60}\n")
        else:
            print("❌ Errore nell'inserimento nel database")

    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"❌ Errore: {e}")
        import traceback
        traceback.print_exc()

    finally:
        await db.close()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Article Generator Service')
    parser.add_argument(
        '--mode',
        choices=['service', 'single', 'select', 'topic', 'cyberleo', 'video', 'test-news', 'test-email'],
        default='service',
        help='Run mode: service (continuous), single (one article), select (manual selection via Telegram), topic (custom topic), cyberleo (CyberLeo story), video (generate YouTube video), test-news, test-email'
    )
    parser.add_argument(
        '--interval',
        type=float,
        help='Override article generation interval (hours)'
    )
    parser.add_argument(
        '--topic', '-t',
        type=str,
        help='Custom topic/title for article generation (use with --mode topic)'
    )
    parser.add_argument(
        '--no-upload',
        action='store_true',
        help='Generate video without uploading to YouTube (use with --mode video)'
    )

    args = parser.parse_args()

    # Override interval if specified
    if args.interval:
        config.ARTICLE_INTERVAL_HOURS = args.interval
        logger.info(f"Interval overridden to {args.interval} hours")

    if args.mode == 'service':
        asyncio.run(run_service())
    elif args.mode == 'single':
        asyncio.run(run_single_article())
    elif args.mode == 'select':
        asyncio.run(run_select_article())
    elif args.mode == 'topic':
        if not args.topic:
            # Interactive mode - ask for topic
            print("\n📝 Generatore Articoli - Modalità Personalizzata")
            print("=" * 50)
            topic = input("Inserisci il titolo/argomento dell'articolo:\n> ").strip()
            if not topic:
                print("❌ Nessun argomento inserito. Uscita.")
                return
        else:
            topic = args.topic
        asyncio.run(run_custom_article(topic))
    elif args.mode == 'cyberleo':
        asyncio.run(run_cyberleo_story())
    elif args.mode == 'video':
        upload = not args.no_upload
        asyncio.run(run_video_generation(upload=upload))
    elif args.mode == 'test-news':
        from news_fetcher import main as test_news
        asyncio.run(test_news())
    elif args.mode == 'test-email':
        from email_notifier import main as test_email
        asyncio.run(test_email())


if __name__ == "__main__":
    main()
