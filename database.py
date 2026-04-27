"""
Database Module
Handles all database operations for articles
"""
import asyncio
import logging
from typing import Optional, List, Dict
from datetime import datetime
import asyncpg
from article_generator import GeneratedArticle
from config import config

logger = logging.getLogger(__name__)


class Database:
    """Database handler for article operations"""

    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self):
        """Create database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                host=config.DB_HOST,
                port=config.DB_PORT,
                database=config.DB_NAME,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                min_size=2,
                max_size=10
            )
            logger.info("Database connection pool created")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed")

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def insert_article(self, article: GeneratedArticle, cover_image_path: Optional[str] = None) -> Optional[int]:
        """Insert a new article into the database"""
        query = """
            INSERT INTO articles (
                title, slug, excerpt, tldr, content,
                meta_title, meta_description, meta_keywords,
                title_en, slug_en, excerpt_en, tldr_en, content_en,
                meta_title_en, meta_description_en, meta_keywords_en,
                cover_image, image_size, media_type, read_time, read_time_en,
                published, published_en, published_at, published_at_en,
                featured, category_id, author_id, primary_language,
                created_at, updated_at
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                $11, $12, $13, $14, $15, $16, $17, $18, $19, $20,
                $21, $22, $23, $24, $25, $26, $27, $28, $29, $30, $31
            )
            RETURNING id
        """

        now = datetime.utcnow()
        read_time = max(5, len(article.content.split()) // 200)  # ~200 words per minute
        read_time_en = max(5, len(article.content_en.split()) // 200)

        try:
            async with self.pool.acquire() as conn:
                # Check if slug already exists
                existing = await conn.fetchval(
                    "SELECT id FROM articles WHERE slug = $1 OR slug_en = $2",
                    article.slug, article.slug_en
                )
                if existing:
                    logger.warning(f"Article with slug {article.slug} already exists")
                    return None

                article_id = await conn.fetchval(
                    query,
                    article.title,
                    article.slug,
                    article.excerpt,
                    article.tldr,
                    article.content,
                    article.meta_title,
                    article.meta_description,
                    article.meta_keywords,
                    article.title_en,
                    article.slug_en,
                    article.excerpt_en,
                    article.tldr_en,
                    article.content_en,
                    article.meta_title_en,
                    article.meta_description_en,
                    article.meta_keywords_en,
                    cover_image_path,
                    70,  # image_size
                    'text',  # media_type
                    read_time,
                    read_time_en,
                    True,  # published
                    True,  # published_en
                    now,   # published_at
                    now,   # published_at_en
                    False, # featured
                    article.category_id,
                    config.DEFAULT_AUTHOR_ID,
                    'it',  # primary_language
                    now,   # created_at
                    now    # updated_at
                )

                logger.info(f"Article inserted with ID: {article_id}")
                return article_id

        except Exception as e:
            logger.error(f"Error inserting article: {e}")
            return None

    async def add_article_tags(self, article_id: int, tag_names: List[str]) -> bool:
        """Add tags to an article, creating new tags if needed"""
        try:
            async with self.pool.acquire() as conn:
                for tag_name in tag_names:
                    # Normalize tag name
                    tag_name = tag_name.strip().title()
                    tag_slug = tag_name.lower().replace(' ', '-')

                    # Get or create tag
                    tag_id = await conn.fetchval(
                        "SELECT id FROM tags WHERE slug = $1",
                        tag_slug
                    )

                    if not tag_id:
                        # Create new tag
                        tag_id = await conn.fetchval(
                            """INSERT INTO tags (name, slug, name_en, slug_en)
                               VALUES ($1, $2, $1, $2)
                               RETURNING id""",
                            tag_name, tag_slug
                        )
                        logger.info(f"Created new tag: {tag_name}")

                    # Link tag to article
                    await conn.execute(
                        """INSERT INTO article_tags (article_id, tag_id)
                           VALUES ($1, $2)
                           ON CONFLICT DO NOTHING""",
                        article_id, tag_id
                    )

                return True

        except Exception as e:
            logger.error(f"Error adding tags: {e}")
            return False

    async def get_recent_article_titles(self, limit: int = 50) -> List[str]:
        """Get recent article titles to avoid duplicates"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    """SELECT title, title_en FROM articles
                       ORDER BY created_at DESC LIMIT $1""",
                    limit
                )
                titles = []
                for row in rows:
                    titles.append(row['title'].lower())
                    if row['title_en']:
                        titles.append(row['title_en'].lower())
                return titles

        except Exception as e:
            logger.error(f"Error fetching recent titles: {e}")
            return []

    async def get_article_count_today(self) -> int:
        """Get the count of articles published today"""
        try:
            async with self.pool.acquire() as conn:
                count = await conn.fetchval(
                    """SELECT COUNT(*) FROM articles
                       WHERE DATE(published_at) = CURRENT_DATE"""
                )
                return count or 0

        except Exception as e:
            logger.error(f"Error getting article count: {e}")
            return 0

    async def get_existing_tags(self) -> List[Dict]:
        """Get all existing tags"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch("SELECT id, name, slug FROM tags")
                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching tags: {e}")
            return []

    async def get_categories(self) -> List[Dict]:
        """Get all categories"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT id, name, name_en, slug FROM categories"
                )
                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching categories: {e}")
            return []

    # ===== Video Tracking Methods =====

    async def insert_video_record(self, video_data: Dict) -> Optional[int]:
        """Insert a new video record into cyberleo_videos table"""
        query = """
            INSERT INTO cyberleo_videos (
                story_id, title, title_en, topic_id, video_file_path,
                duration_seconds, upload_status, scheduled_publish_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id
        """
        try:
            async with self.pool.acquire() as conn:
                video_id = await conn.fetchval(
                    query,
                    video_data.get('story_id'),
                    video_data['title'],
                    video_data.get('title_en'),
                    video_data['topic_id'],
                    video_data.get('video_file_path'),
                    video_data.get('duration_seconds'),
                    'pending',
                    video_data.get('scheduled_publish_at')
                )
                logger.info(f"Video record inserted with ID: {video_id}")
                return video_id
        except Exception as e:
            logger.error(f"Error inserting video record: {e}")
            return None

    async def update_video_youtube_status(
        self, video_id: int, youtube_video_id: str, youtube_url: str
    ) -> bool:
        """Update video record after successful YouTube upload"""
        query = """
            UPDATE cyberleo_videos
            SET youtube_video_id = $2,
                youtube_url = $3,
                upload_status = 'uploaded',
                published_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = $1
        """
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(query, video_id, youtube_video_id, youtube_url)
                logger.info(f"Video {video_id} updated with YouTube ID: {youtube_video_id}")
                return True
        except Exception as e:
            logger.error(f"Error updating video YouTube status: {e}")
            return False

    async def update_video_status(self, video_id: int, status: str, error_msg: str = None) -> bool:
        """Update video upload status"""
        query = """
            UPDATE cyberleo_videos
            SET upload_status = $2,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = $1
        """
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(query, video_id, status)
                return True
        except Exception as e:
            logger.error(f"Error updating video status: {e}")
            return False

    async def get_pending_video_uploads(self) -> List[Dict]:
        """Get videos waiting to be uploaded to YouTube"""
        query = """
            SELECT * FROM cyberleo_videos
            WHERE upload_status = 'pending'
              AND (scheduled_publish_at IS NULL OR scheduled_publish_at <= CURRENT_TIMESTAMP)
            ORDER BY created_at ASC
        """
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting pending videos: {e}")
            return []

    async def get_latest_cyberleo_story(self) -> Optional[Dict]:
        """Get the latest CyberLeo story from articles (category 13)"""
        query = """
            SELECT id, title, title_en, slug, slug_en, content, content_en, excerpt
            FROM articles
            WHERE category_id = 13
            ORDER BY created_at DESC
            LIMIT 1
        """
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(query)
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting latest CyberLeo story: {e}")
            return None

    async def get_video_count_today(self) -> int:
        """Get count of videos generated today"""
        try:
            async with self.pool.acquire() as conn:
                count = await conn.fetchval(
                    """SELECT COUNT(*) FROM cyberleo_videos
                       WHERE DATE(created_at) = CURRENT_DATE"""
                )
                return count or 0
        except Exception as e:
            logger.error(f"Error getting video count: {e}")
            return 0

    async def get_videos_without_youtube(self, limit: int = 10) -> List[Dict]:
        """Get videos that haven't been uploaded to YouTube yet"""
        query = """
            SELECT * FROM cyberleo_videos
            WHERE youtube_video_id IS NULL
              AND upload_status != 'failed'
            ORDER BY created_at DESC
            LIMIT $1
        """
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, limit)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting videos without YouTube: {e}")
            return []


async def main():
    """Test database operations"""
    logging.basicConfig(level=logging.INFO)

    async with Database() as db:
        # Test getting recent titles
        titles = await db.get_recent_article_titles(10)
        print(f"Recent titles: {len(titles)}")

        # Test article count
        count = await db.get_article_count_today()
        print(f"Articles today: {count}")

        # Test categories
        categories = await db.get_categories()
        print(f"Categories: {categories}")


if __name__ == "__main__":
    asyncio.run(main())
