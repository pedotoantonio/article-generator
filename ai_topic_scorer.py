"""
AI Topic Scorer Module
Uses GPT to intelligently score and rank news topics for article generation.
Considers: originality, viral potential, audience fit, topic diversity.
"""
import asyncio
import logging
import json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from openai import OpenAI

from config import config

logger = logging.getLogger(__name__)


@dataclass
class ScoredTopic:
    """A news topic with AI-generated scores"""
    title: str
    url: str
    source: str
    summary: str

    # AI Scores (0-100)
    originality_score: int = 0      # How unique vs recent articles
    viral_potential: int = 0        # LinkedIn engagement potential
    audience_fit: int = 0           # Relevance for tech/sysadmin audience
    freshness_score: int = 0        # Is this a hot topic right now?
    unique_angle: int = 0           # Can we write something different?

    # Final computed score
    total_score: int = 0

    # AI reasoning
    reasoning: str = ""
    suggested_angle: str = ""

    # Flags
    is_russia_related: bool = False
    is_duplicate: bool = False


class AITopicScorer:
    """
    Scores news topics using AI to select the best articles to write.

    Scoring criteria:
    - Originality (25%): How different is this from recently published articles?
    - Viral Potential (25%): Will this get engagement on LinkedIn?
    - Audience Fit (20%): Is this relevant for tech professionals?
    - Freshness (15%): Is this a trending/hot topic?
    - Unique Angle (15%): Can we offer a fresh perspective?
    """

    # Content to ALWAYS skip
    BLOCKED_KEYWORDS = [
        'russia', 'russian', 'putin', 'kremlin', 'moscow',
        'ukraine war', 'ukrainian conflict',  # War-related
    ]

    # Categories for diversity tracking
    TOPIC_CATEGORIES = [
        'AI/ML', 'Cybersecurity', 'Cloud/DevOps', 'Programming',
        'Hardware', 'Business/Startups', 'Open Source', 'Mobile',
        'Web Development', 'Data/Analytics', 'Other'
    ]

    def __init__(self):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.recent_categories: List[str] = []  # Track recent article categories

    def _is_blocked_content(self, title: str, summary: str) -> bool:
        """Check if content contains blocked keywords"""
        text = f"{title} {summary}".lower()
        return any(blocked in text for blocked in self.BLOCKED_KEYWORDS)

    async def score_topics(
        self,
        news_items: List[Dict],
        recent_articles: List[str],
        recent_categories: Optional[List[str]] = None
    ) -> List[ScoredTopic]:
        """
        Score a batch of news topics using AI.

        Args:
            news_items: List of news items with title, url, source, summary
            recent_articles: Titles of recently published articles (last 20)
            recent_categories: Categories of recent articles for diversity

        Returns:
            List of ScoredTopic sorted by total_score (highest first)
        """
        if recent_categories:
            self.recent_categories = recent_categories

        # Pre-filter blocked content
        filtered_items = []
        for item in news_items:
            title = item.get('title', '')
            summary = item.get('summary', '')

            if self._is_blocked_content(title, summary):
                logger.info(f"Blocked (Russia/War): {title[:50]}...")
                continue

            filtered_items.append(item)

        if not filtered_items:
            logger.warning("No topics left after filtering blocked content")
            return []

        # Score topics in batches of 10 (API efficiency)
        all_scored = []
        batch_size = 10

        for i in range(0, len(filtered_items), batch_size):
            batch = filtered_items[i:i + batch_size]
            scored_batch = await self._score_batch(batch, recent_articles)
            all_scored.extend(scored_batch)

        # Sort by total score
        all_scored.sort(key=lambda x: x.total_score, reverse=True)

        # Log top 5
        logger.info("Top 5 scored topics:")
        for i, topic in enumerate(all_scored[:5], 1):
            logger.info(f"  {i}. [{topic.total_score}] {topic.title[:60]}...")

        return all_scored

    async def _score_batch(
        self,
        news_batch: List[Dict],
        recent_articles: List[str]
    ) -> List[ScoredTopic]:
        """Score a batch of news items using GPT"""

        # Build the prompt
        news_list = "\n".join([
            f"{i+1}. TITLE: {item.get('title', 'N/A')}\n"
            f"   SOURCE: {item.get('source', 'N/A')}\n"
            f"   SUMMARY: {item.get('summary', 'N/A')[:200]}"
            for i, item in enumerate(news_batch)
        ])

        recent_list = "\n".join([f"- {title}" for title in recent_articles[:15]])

        recent_cats = ", ".join(self.recent_categories[-5:]) if self.recent_categories else "None yet"

        prompt = f"""You are a content strategist for a tech magazine targeting IT professionals, developers, and system administrators. Your job is to score news topics for article potential.

RECENTLY PUBLISHED ARTICLES (avoid similar topics):
{recent_list}

RECENT CATEGORIES COVERED: {recent_cats}

NEWS TO EVALUATE:
{news_list}

For EACH news item, provide scores (0-100) and analysis:

1. **originality_score**: How different is this from recent articles? (100 = completely unique topic, 0 = we just wrote about this)

2. **viral_potential**: Will this get LinkedIn engagement? Consider:
   - Controversial or surprising angles
   - Practical value for professionals
   - Trending topics people are discussing
   - "Hot take" potential

3. **audience_fit**: Relevance for tech professionals (sysadmins, developers, IT managers)?
   - 100 = directly impacts their daily work
   - 50 = interesting but not directly relevant
   - 0 = consumer news, not professional

4. **freshness_score**: Is this a hot/trending topic right now?
   - 100 = breaking news everyone is talking about
   - 50 = ongoing relevant topic
   - 0 = old news or evergreen content

5. **unique_angle**: Can we write something different from other coverage?
   - 100 = strong contrarian or unique perspective possible
   - 50 = standard coverage but good topic
   - 0 = nothing new to add

Also provide:
- **category**: One of: AI/ML, Cybersecurity, Cloud/DevOps, Programming, Hardware, Business/Startups, Open Source, Mobile, Web Development, Data/Analytics, Other
- **reasoning**: 1 sentence explaining the scores
- **suggested_angle**: How should we approach this article to maximize engagement?

IMPORTANT RULES:
- Penalize topics similar to recent articles heavily (originality_score < 20)
- Boost topics in categories NOT recently covered
- Prefer actionable/practical content over pure news
- Controversial takes score higher on viral_potential

Return JSON array with one object per news item:
```json
[
  {{
    "index": 1,
    "originality_score": 85,
    "viral_potential": 70,
    "audience_fit": 90,
    "freshness_score": 60,
    "unique_angle": 75,
    "category": "AI/ML",
    "reasoning": "Fresh AI security angle not covered recently, high relevance for IT pros",
    "suggested_angle": "Focus on practical defense strategies rather than fear-mongering"
  }},
  ...
]
```

Return ONLY the JSON array, no other text."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # Fast and cheap for scoring
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert content strategist. Return only valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # More consistent scoring
                max_tokens=2000
            )

            content = response.choices[0].message.content.strip()

            # Clean JSON response
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            content = content.strip()

            scores_data = json.loads(content)

            # Build ScoredTopic objects
            scored_topics = []
            for item_data in scores_data:
                idx = item_data.get('index', 1) - 1
                if idx < 0 or idx >= len(news_batch):
                    continue

                news = news_batch[idx]

                # Calculate weighted total score
                total = (
                    item_data.get('originality_score', 0) * 0.25 +
                    item_data.get('viral_potential', 0) * 0.25 +
                    item_data.get('audience_fit', 0) * 0.20 +
                    item_data.get('freshness_score', 0) * 0.15 +
                    item_data.get('unique_angle', 0) * 0.15
                )

                # Diversity bonus: +10 if category not in recent 3
                category = item_data.get('category', 'Other')
                if category not in self.recent_categories[-3:]:
                    total += 10

                scored = ScoredTopic(
                    title=news.get('title', ''),
                    url=news.get('url', ''),
                    source=news.get('source', ''),
                    summary=news.get('summary', ''),
                    originality_score=item_data.get('originality_score', 0),
                    viral_potential=item_data.get('viral_potential', 0),
                    audience_fit=item_data.get('audience_fit', 0),
                    freshness_score=item_data.get('freshness_score', 0),
                    unique_angle=item_data.get('unique_angle', 0),
                    total_score=int(total),
                    reasoning=item_data.get('reasoning', ''),
                    suggested_angle=item_data.get('suggested_angle', '')
                )

                scored_topics.append(scored)

            return scored_topics

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI scores: {e}")
            logger.debug(f"Response was: {content[:500]}")
            # Return items with default scores
            return [
                ScoredTopic(
                    title=item.get('title', ''),
                    url=item.get('url', ''),
                    source=item.get('source', ''),
                    summary=item.get('summary', ''),
                    total_score=50  # Default middle score
                )
                for item in news_batch
            ]
        except Exception as e:
            logger.error(f"Error scoring topics with AI: {e}")
            return []

    async def get_best_topic(
        self,
        news_items: List[Dict],
        recent_articles: List[str],
        min_score: int = 60
    ) -> Optional[ScoredTopic]:
        """
        Get the single best topic to write about.

        Args:
            news_items: List of news items
            recent_articles: Recently published article titles
            min_score: Minimum score threshold (default 60)

        Returns:
            Best ScoredTopic or None if no topic meets threshold
        """
        scored = await self.score_topics(news_items, recent_articles)

        if not scored:
            return None

        best = scored[0]

        if best.total_score < min_score:
            logger.warning(
                f"Best topic score ({best.total_score}) below threshold ({min_score})"
            )
            return None

        return best


async def main():
    """Test the AI Topic Scorer"""
    logging.basicConfig(level=logging.INFO)

    scorer = AITopicScorer()

    # Test news items
    test_news = [
        {
            "title": "OpenAI Announces GPT-5 with Revolutionary Reasoning Capabilities",
            "source": "TechCrunch",
            "summary": "OpenAI has unveiled GPT-5, claiming significant improvements in reasoning and reduced hallucinations."
        },
        {
            "title": "Critical Vulnerability Found in Popular npm Package",
            "source": "The Register",
            "summary": "A severe security flaw affecting millions of Node.js applications has been discovered."
        },
        {
            "title": "Kubernetes 1.30 Released with Improved Security Features",
            "source": "CNCF Blog",
            "summary": "The latest Kubernetes release focuses on security hardening and easier cluster management."
        },
        {
            "title": "Russia Bans VPN Services in New Internet Crackdown",
            "source": "Wired",
            "summary": "Russian authorities have implemented new restrictions on VPN usage."
        },
        {
            "title": "Why Senior Developers Are Mass Quitting Big Tech",
            "source": "Hacker News",
            "summary": "A growing trend of experienced engineers leaving FAANG companies for startups."
        }
    ]

    # Simulate recent articles
    recent_articles = [
        "The Future of AI: What GPT-4 Means for Developers",
        "Kubernetes Best Practices for 2026",
        "Docker vs Podman: Which Container Runtime to Choose"
    ]

    print("\n" + "=" * 60)
    print("AI TOPIC SCORER TEST")
    print("=" * 60)

    scored = await scorer.score_topics(test_news, recent_articles)

    for topic in scored:
        print(f"\n[{topic.total_score}] {topic.title}")
        print(f"  Originality: {topic.originality_score} | Viral: {topic.viral_potential} | "
              f"Fit: {topic.audience_fit} | Fresh: {topic.freshness_score} | Angle: {topic.unique_angle}")
        print(f"  Reasoning: {topic.reasoning}")
        print(f"  Suggested angle: {topic.suggested_angle}")


if __name__ == "__main__":
    asyncio.run(main())
