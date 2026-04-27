"""
Email Notifier Module
Sends email notifications for published articles using Resend API
"""
import asyncio
import logging
import resend
from datetime import datetime
from typing import Optional
from article_generator import GeneratedArticle
from config import config

logger = logging.getLogger(__name__)


class EmailNotifier:
    """Handles email notifications for article publication using Resend"""

    def __init__(self):
        self.api_key = config.RESEND_API_KEY
        self.from_email = config.FROM_EMAIL or "Article Generator <onboarding@resend.dev>"
        self.notification_email = config.NOTIFICATION_EMAIL

        if self.api_key:
            resend.api_key = self.api_key

    def _create_html_email(self, article: GeneratedArticle, article_id: int, article_url: str) -> str:
        """Create HTML email content"""
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px 10px 0 0;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 24px;
        }}
        .content {{
            background: #f9f9f9;
            padding: 30px;
            border: 1px solid #e0e0e0;
        }}
        .article-info {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .article-title {{
            font-size: 20px;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }}
        .article-excerpt {{
            color: #666;
            font-size: 14px;
            margin-bottom: 15px;
        }}
        .meta {{
            font-size: 12px;
            color: #888;
        }}
        .meta span {{
            display: inline-block;
            margin-right: 15px;
        }}
        .button {{
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 12px 24px;
            text-decoration: none;
            border-radius: 5px;
            font-weight: bold;
            margin-top: 15px;
        }}
        .button:hover {{
            background: #5a67d8;
        }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #888;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📰 Nuovo Articolo Pubblicato</h1>
        <p style="margin: 10px 0 0 0; opacity: 0.9;">antoniopedoto.it</p>
    </div>

    <div class="content">
        <div class="article-info">
            <div class="article-title">{article.title}</div>
            <div class="article-excerpt">{article.excerpt}</div>

            <div class="meta">
                <span>📅 {datetime.now().strftime('%d/%m/%Y %H:%M')}</span>
                <span>🏷️ Categoria: {article.category_id}</span>
                <span>🌐 IT + EN</span>
            </div>

            <a href="{article_url}" class="button">Leggi Articolo →</a>
        </div>

        <div class="article-info">
            <strong>🇬🇧 English Version:</strong>
            <div class="article-title" style="font-size: 16px; margin-top: 10px;">{article.title_en}</div>
            <div class="article-excerpt">{article.excerpt_en}</div>
        </div>

        <div class="article-info">
            <strong>📊 Dettagli Tecnici:</strong>
            <ul style="margin: 10px 0; padding-left: 20px;">
                <li>ID Articolo: #{article_id}</li>
                <li>Slug IT: {article.slug}</li>
                <li>Slug EN: {article.slug_en}</li>
                <li>Fonte: {getattr(article, 'source_name', 'N/A')}</li>
                <li>Tags: {', '.join(article.suggested_tags[:5]) if article.suggested_tags else 'N/A'}</li>
            </ul>
        </div>
    </div>

    <div class="footer">
        <p>Questo è un messaggio automatico generato da Article Generator</p>
        <p>antoniopedoto.it © {datetime.now().year}</p>
    </div>
</body>
</html>
"""

    async def send_notification(
        self,
        article: GeneratedArticle,
        article_id: int,
        success: bool = True
    ) -> bool:
        """Send email notification about published article using Resend"""
        if not self.api_key:
            logger.warning("RESEND_API_KEY not configured, skipping email")
            return False

        article_url = f"https://antoniopedoto.it/article/{article.slug}"
        html_content = self._create_html_email(article, article_id, article_url)

        try:
            params = {
                "from": self.from_email,
                "to": [self.notification_email],
                "subject": f"📰 Nuovo Articolo: {article.title[:50]}...",
                "html": html_content,
            }

            response = resend.Emails.send(params)
            logger.info(f"Notification email sent for article #{article_id}, email_id: {response.get('id', 'N/A')}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email via Resend: {e}")
            return False

    async def send_simple_notification(
        self,
        title: str,
        article_id: int,
        slug: str,
        excerpt: str = ""
    ) -> bool:
        """Send simple email notification (for manual articles)"""
        if not self.api_key:
            logger.warning("RESEND_API_KEY not configured, skipping email")
            return False

        article_url = f"https://antoniopedoto.it/article/{slug}"

        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; text-align: center; }}
        .content {{ background: #f9f9f9; padding: 30px; border: 1px solid #e0e0e0; margin-top: -5px; }}
        .button {{ display: inline-block; background: #667eea; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; margin-top: 15px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📰 Nuovo Articolo Pubblicato</h1>
    </div>
    <div class="content">
        <h2>{title}</h2>
        <p>{excerpt}</p>
        <p><strong>ID:</strong> #{article_id}</p>
        <p><strong>Data:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
        <a href="{article_url}" class="button">Leggi Articolo →</a>
    </div>
</body>
</html>
"""

        try:
            params = {
                "from": self.from_email,
                "to": [self.notification_email],
                "subject": f"📰 Nuovo Articolo: {title[:50]}...",
                "html": html_content,
            }

            response = resend.Emails.send(params)
            logger.info(f"Simple notification sent for article #{article_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to send simple notification: {e}")
            return False

    async def send_daily_summary(
        self,
        articles_count: int,
        articles_titles: list,
        errors_count: int = 0
    ) -> bool:
        """Send daily summary email"""
        if not self.api_key:
            logger.warning("RESEND_API_KEY not configured, skipping email")
            return False

        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #667eea; color: white; padding: 20px; border-radius: 10px; text-align: center; }}
        .content {{ padding: 20px; }}
        .stat {{ display: inline-block; text-align: center; margin: 10px 20px; }}
        .stat-value {{ font-size: 36px; font-weight: bold; color: #667eea; }}
        .stat-label {{ font-size: 14px; color: #888; }}
        ul {{ padding-left: 20px; }}
        li {{ margin: 5px 0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 Report Giornaliero</h1>
        <p>{datetime.now().strftime('%d %B %Y')}</p>
    </div>
    <div class="content">
        <div style="text-align: center; margin: 20px 0;">
            <div class="stat">
                <div class="stat-value">{articles_count}</div>
                <div class="stat-label">Articoli Pubblicati</div>
            </div>
            <div class="stat">
                <div class="stat-value">{errors_count}</div>
                <div class="stat-label">Errori</div>
            </div>
        </div>

        <h3>Articoli di oggi:</h3>
        <ul>
            {''.join(f'<li>{title}</li>' for title in articles_titles[:20])}
        </ul>
    </div>
</body>
</html>
"""

        try:
            params = {
                "from": self.from_email,
                "to": [self.notification_email],
                "subject": f"📊 Report Giornaliero - {articles_count} articoli pubblicati",
                "html": html_content,
            }

            response = resend.Emails.send(params)
            logger.info("Daily summary email sent")
            return True

        except Exception as e:
            logger.error(f"Failed to send daily summary: {e}")
            return False

    async def send_error_notification(self, error_message: str, context: str = "") -> bool:
        """Send error notification email"""
        if not self.api_key:
            return False

        html_content = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="font-family: Arial, sans-serif; padding: 20px;">
    <h2 style="color: #e53e3e;">⚠️ Errore Article Generator</h2>
    <p><strong>Data:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
    <p><strong>Contesto:</strong> {context}</p>
    <div style="background: #f7fafc; padding: 15px; border-radius: 5px; border-left: 4px solid #e53e3e;">
        <pre style="margin: 0; white-space: pre-wrap;">{error_message}</pre>
    </div>
</body>
</html>
"""

        try:
            params = {
                "from": self.from_email,
                "to": [self.notification_email],
                "subject": "⚠️ Article Generator - Errore",
                "html": html_content,
            }

            response = resend.Emails.send(params)
            return True

        except Exception as e:
            logger.error(f"Failed to send error notification: {e}")
            return False


# Singleton instance for easy import
notifier = EmailNotifier()


async def send_article_notification(title: str, article_id: int, slug: str, excerpt: str = "") -> bool:
    """Convenience function to send article notification"""
    return await notifier.send_simple_notification(title, article_id, slug, excerpt)


async def main():
    """Test email notifier"""
    logging.basicConfig(level=logging.INFO)

    if not config.RESEND_API_KEY:
        print("❌ RESEND_API_KEY not configured in .env file")
        print("Get your API key at: https://resend.com/api-keys")
        return

    print("✅ Email notifier configured with Resend")

    # Test send
    test = input("Send test email? (y/n): ")
    if test.lower() == 'y':
        success = await notifier.send_simple_notification(
            title="Test Email - Article Generator",
            article_id=0,
            slug="test-article",
            excerpt="Questo è un test del sistema di notifiche email."
        )
        print(f"Test email: {'✅ Sent' if success else '❌ Failed'}")


if __name__ == "__main__":
    asyncio.run(main())
