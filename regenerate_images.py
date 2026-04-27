#!/usr/bin/env python3
"""
Script per rigenerare le immagini degli articoli che hanno usato Picsum fallback.
Usa DALL-E per generare immagini contestuali.
"""
import asyncio
import logging
import sys
from pathlib import Path
from openai import AsyncOpenAI
import httpx

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Articoli con immagini Picsum da rigenerare
ARTICLES_TO_REGENERATE = [
    # Recenti - priorità alta
    {
        "slug": "qwen3-max-thinking-batte-gemini-3-pro-e-gpt-52-nellesame-dellintelligenza-artificiale",
        "title": "Qwen3-Max Thinking batte Gemini 3 Pro e GPT-5.2 nell'esame dell'intelligenza artificiale",
    },
    {
        "slug": "qwen3-max-thinking-supera-gemini-3-pro-e-gpt-52-nel-test-finale-dellumanita",
        "title": "Qwen3-Max Thinking supera Gemini 3 Pro e GPT-5.2 nel test finale dell'umanità",
    },
    # Più vecchi
    {
        "slug": "linus-torvalds-e-il-vibe-coding-innovazione-o-illusione",
        "title": "Linus Torvalds e il Vibe Coding: Innovazione o Illusione?",
    },
    {
        "slug": "linus-torvalds-e-il-vibe-coding-rivoluzione-o-illusione",
        "title": "Linus Torvalds e il Vibe Coding: Rivoluzione o Illusione?",
    },
    {
        "slug": "le-migliori-pratiche-devops-del-futuro-uno-sguardo-al-2026",
        "title": "Le Migliori Pratiche DevOps del Futuro: Uno Sguardo al 2026",
    },
    {
        "slug": "vulnerabilita-nei-cuffie-bluetooth-rischi-e-implicazioni-della-sicurezza",
        "title": "Vulnerabilità nei Cuffie Bluetooth: Rischi e Implicazioni della Sicurezza",
    },
    {
        "slug": "kilo-per-slack-il-bot-ai-che-rivoluziona-la-gestione-del-codice",
        "title": "Kilo per Slack: Il Bot AI che Rivoluziona la Gestione del Codice",
    },
    {
        "slug": "wikipedia-si-allea-con-i-giganti-dellai-accordi-storici-di-licenza",
        "title": "Wikipedia si Allea con i Giganti dell'AI: Accordi Storici di Licenza",
    },
    {
        "slug": "scoperta-vulnerabilita-di-sicurezza-nei-dispositivi-audio-bluetooth",
        "title": "Scoperta Vulnerabilità di Sicurezza nei Dispositivi Audio Bluetooth",
    },
]

UPLOADS_DIR = Path("/var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles")


async def generate_image_prompt(client: AsyncOpenAI, title: str) -> str:
    """Genera un prompt per DALL-E basato sul titolo dell'articolo."""
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Genera un prompt per DALL-E 3 per creare un'immagine professionale per un articolo tech. Il prompt deve essere in inglese, max 100 parole, descrivere un'illustrazione moderna e astratta, senza testo o persone."},
            {"role": "user", "content": f"Articolo: {title}"}
        ],
        max_tokens=150
    )
    return response.choices[0].message.content.strip()


async def generate_and_save_image(client: AsyncOpenAI, slug: str, title: str) -> bool:
    """Genera e salva un'immagine per un articolo."""
    try:
        # Genera prompt
        logger.info(f"Generando prompt per: {title[:50]}...")
        prompt = await generate_image_prompt(client, title)
        logger.info(f"Prompt: {prompt[:80]}...")

        # Genera immagine con DALL-E
        logger.info("Generando immagine con DALL-E 3...")
        response = await client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            n=1,
            size="1792x1024",
            quality="standard"
        )

        image_url = response.data[0].url

        # Scarica e salva l'immagine
        article_dir = UPLOADS_DIR / slug
        article_dir.mkdir(parents=True, exist_ok=True)
        cover_path = article_dir / "cover.jpg"

        async with httpx.AsyncClient() as http_client:
            img_response = await http_client.get(image_url)
            img_response.raise_for_status()

            with open(cover_path, 'wb') as f:
                f.write(img_response.content)

        logger.info(f"✅ Immagine salvata: {cover_path}")
        return True

    except Exception as e:
        logger.error(f"❌ Errore per {slug}: {e}")
        return False


async def main():
    from config import config

    client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)

    logger.info(f"Rigenerazione immagini per {len(ARTICLES_TO_REGENERATE)} articoli")
    logger.info("=" * 60)

    success = 0
    failed = 0

    for article in ARTICLES_TO_REGENERATE:
        logger.info(f"\n📷 Elaborando: {article['title'][:50]}...")

        result = await generate_and_save_image(
            client,
            article['slug'],
            article['title']
        )

        if result:
            success += 1
        else:
            failed += 1

        # Rate limiting
        await asyncio.sleep(2)

    logger.info("\n" + "=" * 60)
    logger.info(f"Completato: {success} successi, {failed} falliti")


if __name__ == "__main__":
    asyncio.run(main())
