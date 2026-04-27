"""
Configuration module for Article Generator
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""

    # Paths
    BASE_DIR = Path(__file__).parent
    UPLOADS_DIR = Path("/var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles")
    CYBERLEO_UPLOADS_DIR = Path("/home/sysadmin/cyberleo-website/frontend/public/uploads/stories")
    CYBERLEO_VIDEO_DIR = Path("/home/sysadmin/cyberleo-website/frontend/public/videos")
    LOGS_DIR = BASE_DIR / "logs"

    # Database
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "antoniopedoto_db")
    DB_USER = os.getenv("DB_USER", "antoniopedoto")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    @property
    def DATABASE_URL(self):
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Groq (fallback when OpenAI quota exceeded)
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

    # Email (Resend)
    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
    NOTIFICATION_EMAIL = os.getenv("NOTIFICATION_EMAIL", "pedotoa@gmail.com")
    FROM_EMAIL = os.getenv("FROM_EMAIL", "Article Generator <onboarding@resend.dev>")

    # Legacy SMTP (deprecated - use Resend)
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

    # Scheduler
    ARTICLE_INTERVAL_HOURS = float(os.getenv("ARTICLE_INTERVAL_HOURS", "24"))
    DAILY_SEARCH_HOUR = int(os.getenv("DAILY_SEARCH_HOUR", "5"))  # 5 AM - fetch news before publishing
    ARTICLE_PUBLISH_HOUR = int(os.getenv("ARTICLE_PUBLISH_HOUR", "6"))  # 6 AM - publish articles
    CYBERLEO_PUBLISH_HOUR = int(os.getenv("CYBERLEO_PUBLISH_HOUR", "6"))  # 6 AM - publish CyberLeo stories
    MAX_ARTICLES_PER_DAY = int(os.getenv("MAX_ARTICLES_PER_DAY", "1"))

    # News Sources
    NEWS_SOURCES = [
        "https://news.ycombinator.com/",
        "https://www.theverge.com/tech",
        "https://techcrunch.com/",
        "https://arstechnica.com/",
        "https://www.wired.com/tag/technology/",
    ]

    # Article Settings
    DEFAULT_AUTHOR_ID = os.getenv("DEFAULT_AUTHOR_ID", "dummy-user")
    DEFAULT_CATEGORY_ID = int(os.getenv("DEFAULT_CATEGORY_ID", "8"))  # AI category

    # Social Media - Telegram
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")  # Channel: @channel_name or chat_id

    # Social Media - Twitter/X
    TWITTER_API_KEY = os.getenv("TWITTER_API_KEY", "")
    TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET", "")
    TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN", "")
    TWITTER_ACCESS_SECRET = os.getenv("TWITTER_ACCESS_SECRET", "")

    # Social Media - Facebook
    FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID", "")
    FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "")
    FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
    FACEBOOK_ACCESS_TOKEN = os.getenv("FACEBOOK_ACCESS_TOKEN", "")

    # Social Media - LinkedIn
    LINKEDIN_CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
    LINKEDIN_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
    LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
    LINKEDIN_ORGANIZATION_ID = os.getenv("LINKEDIN_ORGANIZATION_ID", "")  # For company pages
    LINKEDIN_PERSON_ID = os.getenv("LINKEDIN_PERSON_ID", "")  # For personal profiles

    # Social Media Settings
    SOCIAL_POSTING_ENABLED = os.getenv("SOCIAL_POSTING_ENABLED", "true").lower() == "true"

    # Priority keywords for tech news
    PRIORITY_KEYWORDS = [
        "AI", "artificial intelligence", "machine learning", "GPT", "LLM",
        "cloud", "kubernetes", "docker", "devops",
        "security", "cybersecurity", "vulnerability", "hack",
        "programming", "python", "javascript", "rust", "golang",
        "linux", "open source", "github",
        "apple", "google", "microsoft", "amazon", "meta",
        "startup", "funding", "acquisition",
        "quantum computing", "blockchain", "web3",
        "5G", "IoT", "edge computing",
    ]

    # YouTube API Configuration
    YOUTUBE_CLIENT_SECRETS_FILE = os.getenv(
        "YOUTUBE_CLIENT_SECRETS_FILE",
        str(Path(__file__).parent / "data" / "client_secrets.json")
    )
    YOUTUBE_CHANNEL_ID = os.getenv("YOUTUBE_CHANNEL_ID", "")
    YOUTUBE_UPLOAD_ENABLED = os.getenv("YOUTUBE_UPLOAD_ENABLED", "false").lower() == "true"

    # Video Generation Settings
    VIDEO_INCLUDE_SUBTITLES = os.getenv("VIDEO_INCLUDE_SUBTITLES", "false").lower() == "true"
    VIDEO_PUBLISH_HOUR = int(os.getenv("VIDEO_PUBLISH_HOUR", "9"))  # 9:00 AM
    VIDEO_OUTPUT_DIR = Path(__file__).parent / "video_output"
    MAX_VIDEOS_PER_DAY = int(os.getenv("MAX_VIDEOS_PER_DAY", "1"))

config = Config()
