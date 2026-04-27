"""
News Fetcher Module
Searches and aggregates tech news from multiple sources
"""
import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from bs4 import BeautifulSoup
import feedparser
import re
from config import config

logger = logging.getLogger(__name__)

@dataclass
class NewsItem:
    """Represents a news item"""
    title: str
    url: str
    source: str
    summary: str = ""
    published_at: Optional[datetime] = None
    priority_score: int = 0
    keywords: List[str] = field(default_factory=list)

    def calculate_priority(self, priority_keywords: List[str]) -> None:
        """Calculate priority score based on keywords"""
        text = f"{self.title} {self.summary}".lower()
        score = 0
        matched_keywords = []

        for keyword in priority_keywords:
            if keyword.lower() in text:
                score += 10
                matched_keywords.append(keyword)

        # Boost for recent news
        if self.published_at:
            hours_old = (datetime.now() - self.published_at).total_seconds() / 3600
            if hours_old < 6:
                score += 20
            elif hours_old < 12:
                score += 15
            elif hours_old < 24:
                score += 10

        self.priority_score = score
        self.keywords = matched_keywords


class NewsFetcher:
    """Fetches and aggregates tech news from multiple sources"""

    # Content to ALWAYS skip (editorial policy)
    BLOCKED_KEYWORDS = [
        'russia', 'russian', 'putin', 'kremlin', 'moscow',
        'ukraine war', 'ukrainian conflict',
    ]

    RSS_FEEDS = {
        "TechCrunch": "https://techcrunch.com/feed/",
        "Ars Technica": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "The Verge": "https://www.theverge.com/rss/index.xml",
        "Wired": "https://www.wired.com/feed/rss",
        "Hacker News": "https://hnrss.org/frontpage",
        "MIT Tech Review": "https://www.technologyreview.com/feed/",
        "ZDNet": "https://www.zdnet.com/news/rss.xml",
        "Engadget": "https://www.engadget.com/rss.xml",
        "VentureBeat": "https://venturebeat.com/feed/",
        "The Register": "https://www.theregister.com/headlines.atom",
    }

    def __init__(self):
        self.news_items: List[NewsItem] = []
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={"User-Agent": "ArticleGenerator/1.0"}
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def fetch_rss_feed(self, source_name: str, feed_url: str) -> List[NewsItem]:
        """Fetch news from an RSS feed"""
        items = []
        try:
            async with self.session.get(feed_url) as response:
                if response.status == 200:
                    content = await response.text()
                    feed = feedparser.parse(content)

                    for entry in feed.entries[:10]:  # Limit to 10 per source
                        published_at = None
                        if hasattr(entry, 'published_parsed') and entry.published_parsed:
                            published_at = datetime(*entry.published_parsed[:6])

                        summary = ""
                        if hasattr(entry, 'summary'):
                            # Clean HTML from summary
                            soup = BeautifulSoup(entry.summary, 'html.parser')
                            summary = soup.get_text()[:500]

                        item = NewsItem(
                            title=entry.title,
                            url=entry.link,
                            source=source_name,
                            summary=summary,
                            published_at=published_at
                        )
                        items.append(item)

                    logger.info(f"Fetched {len(items)} items from {source_name}")
        except Exception as e:
            logger.error(f"Error fetching {source_name}: {e}")

        return items

    async def fetch_all_feeds(self) -> List[NewsItem]:
        """Fetch news from all RSS feeds concurrently"""
        tasks = [
            self.fetch_rss_feed(name, url)
            for name, url in self.RSS_FEEDS.items()
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_items = []
        for result in results:
            if isinstance(result, list):
                all_items.extend(result)

        return all_items

    async def search_web_news(self, query: str = "technology software news today") -> List[NewsItem]:
        """Search for additional news via web search API"""
        # Using DuckDuckGo HTML search (no API key needed)
        items = []
        try:
            search_url = f"https://html.duckduckgo.com/html/?q={query}"
            async with self.session.get(search_url) as response:
                if response.status == 200:
                    content = await response.text()
                    soup = BeautifulSoup(content, 'html.parser')

                    for result in soup.select('.result')[:10]:
                        title_elem = result.select_one('.result__title')
                        link_elem = result.select_one('.result__url')
                        snippet_elem = result.select_one('.result__snippet')

                        if title_elem and link_elem:
                            item = NewsItem(
                                title=title_elem.get_text(strip=True),
                                url=link_elem.get('href', ''),
                                source="Web Search",
                                summary=snippet_elem.get_text(strip=True) if snippet_elem else ""
                            )
                            items.append(item)

        except Exception as e:
            logger.error(f"Error in web search: {e}")

        return items

    def filter_blocked_content(self, items: List[NewsItem]) -> List[NewsItem]:
        """Remove news items containing blocked keywords (Russia, etc.)"""
        filtered = []
        for item in items:
            text = f"{item.title} {item.summary}".lower()
            is_blocked = any(kw in text for kw in self.BLOCKED_KEYWORDS)
            if is_blocked:
                logger.debug(f"Blocked content: {item.title[:50]}...")
            else:
                filtered.append(item)
        return filtered

    def deduplicate_news(self, items: List[NewsItem]) -> List[NewsItem]:
        """Remove duplicate news items based on title similarity"""
        seen_titles = set()
        unique_items = []

        for item in items:
            # Normalize title for comparison
            normalized = re.sub(r'[^\w\s]', '', item.title.lower())
            words = set(normalized.split())

            # Check for similar titles
            is_duplicate = False
            for seen in seen_titles:
                seen_words = set(seen.split())
                # If more than 60% words match, consider duplicate
                if len(words & seen_words) / max(len(words), 1) > 0.6:
                    is_duplicate = True
                    break

            if not is_duplicate:
                seen_titles.add(normalized)
                unique_items.append(item)

        return unique_items

    async def get_prioritized_news(self, max_items: int = 50) -> List[NewsItem]:
        """Get news items sorted by priority"""
        logger.info("Starting news fetch...")

        # Fetch from all sources
        rss_items = await self.fetch_all_feeds()
        web_items = await self.search_web_news("latest technology software AI 2026")

        all_items = rss_items + web_items

        # Filter blocked content (Russia, etc.) - FIRST
        safe_items = self.filter_blocked_content(all_items)
        logger.info(f"After content filter: {len(safe_items)} items (blocked {len(all_items) - len(safe_items)})")

        # Deduplicate
        unique_items = self.deduplicate_news(safe_items)
        logger.info(f"Found {len(unique_items)} unique news items")

        # Calculate priorities
        for item in unique_items:
            item.calculate_priority(config.PRIORITY_KEYWORDS)

        # Sort by priority (highest first)
        sorted_items = sorted(unique_items, key=lambda x: x.priority_score, reverse=True)

        # Filter out items with zero priority
        filtered_items = [item for item in sorted_items if item.priority_score > 0]

        return filtered_items[:max_items]


async def main():
    """Test the news fetcher"""
    logging.basicConfig(level=logging.INFO)

    async with NewsFetcher() as fetcher:
        news = await fetcher.get_prioritized_news(20)

        print("\n=== Top Tech News ===\n")
        for i, item in enumerate(news, 1):
            print(f"{i}. [{item.priority_score}] {item.title}")
            print(f"   Source: {item.source}")
            print(f"   Keywords: {', '.join(item.keywords)}")
            print()


if __name__ == "__main__":
    asyncio.run(main())
