#!/usr/bin/env python3
"""
AXON Article Publisher
Publishes the AXON project article to antoniopedoto.it with social media posting
"""
import asyncio
import logging
import sys
import re
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import config
from database import Database
from article_generator import GeneratedArticle
from image_handler import ImageHandler
from social_poster import SocialMediaManager
from llm_client import get_llm_client
from podcast_generator import PodcastGenerator
from telegram_notifier import notify_start, notify_published, notify_error

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# ARTICOLO ITALIANO - AXON: La rete AI comunitaria
# ============================================================================

ARTICLE_TITLE_IT = "AXON: La rete AI comunitaria che pensa insieme"

ARTICLE_CONTENT_IT = """
Immagina di poter usare un'intelligenza artificiale potente quanto ChatGPT o Claude, completamente gratuita, senza abbonamenti, senza dare i tuoi dati a nessuna big tech americana. Immagina che il tuo PC, quando non lo usi, contribuisca a rendere tutto questo possibile. Questa non è fantascienza: si chiama AXON.

## Il problema che nessuno vuole affrontare

C'è un elefante nella stanza dell'intelligenza artificiale. Per usare i migliori modelli AI oggi devi pagare tra €18 e €30 al mese. Per un privato è un lusso. Per una piccola impresa italiana, moltiplicato per ogni dipendente, diventa insostenibile. Per una scuola o un'associazione no-profit? Dimenticatelo.

Ma c'è di peggio. Ogni volta che scrivi una query a ChatGPT, i tuoi dati viaggiano verso server americani. Ogni domanda, ogni documento, ogni idea creativa che sottoponi all'AI finisce in data center controllati da aziende straniere. Per un'azienda che tratta dati sensibili, questo è un problema di compliance. Per un cittadino europeo, è una questione di sovranità digitale.

E intanto, mentre scrivo queste righe, miliardi di PC nel mondo stanno facendo... niente. Il tuo computer di casa è acceso, ma probabilmente sta usando meno del 5% della sua potenza. I server aziendali di notte dormono. Le workstation degli uffici restano inutilizzate per 16 ore al giorno. È uno spreco colossale.

## AXON: come funziona

AXON (AI Exchange Open Network) ribalta completamente il paradigma. Invece di pagare un abbonamento a OpenAI, contribuisci con la potenza computazionale che già possiedi ma non usi. In cambio, ricevi crediti che ti permettono di usare l'AI gratuitamente.

Il principio è semplice: **dai potenza quando non la usi, ricevi AI illimitata quando ne hai bisogno**.

Se hai familiarità con le reti P2P degli anni 2000 — eMule, BitTorrent, Gnutella — il concetto ti suonerà familiare. Solo che invece di condividere file, i nodi condividono inferenza AI. Ogni partecipante esegue localmente un modello linguistico (LLM) tramite Ollama, e quando arriva una richiesta dalla rete, la elabora e restituisce la risposta.

### L'architettura in dettaglio

La rete AXON si compone di quattro elementi fondamentali:

**Nodo Contributore**: è il cuore del sistema. Un PC o server che esegue un modello LLM (Llama, Mistral, Phi, Gemma) e processa le query per la rete. L'installazione avviene con un singolo comando: lo script rileva automaticamente il sistema operativo, verifica i requisiti hardware, installa Docker se necessario, e configura tutto.

**Router/Orchestratore**: seleziona il nodo ottimale per ogni richiesta, bilanciando qualità, latenza e disponibilità. Non c'è un server centrale: la logica di routing è distribuita.

**Registry**: un catalogo distribuito di tutti i nodi attivi, implementato su Redis per garantire velocità di accesso.

**QoS Monitor**: il sistema che misura e certifica la qualità di ogni nodo, assegnando punteggi che determinano priorità e ricompense.

## Il sistema di qualità che fa la differenza

Non tutti i nodi sono uguali. Un PC con una GPU RTX 4090 risponde in millisecondi; un vecchio laptop ci mette secondi. AXON gestisce questa eterogeneità con un sistema di Quality of Service sofisticato.

Ogni nodo viene valutato su quattro metriche:
- **Latenza di risposta** (25%): quanto velocemente genera i token
- **Uptime** (25%): percentuale di tempo online nelle ultime 24 ore
- **Qualità output** (30%): benchmark automatici periodici con risposte verificate
- **Hardware** (20%): RAM, GPU, CPU verificati all'onboarding

Il punteggio composito (0-100) determina il tier del nodo:

| Tier | Score | Vantaggi |
|------|-------|----------|
| A | 85-100 | Priorità massima, moltiplicatore crediti x1.5, badge Gold |
| B | 60-84 | Traffico normale, accesso a tutti i modelli |
| C | 40-59 | Traffico ridotto, solo modelli base |
| Escluso | <40 | Sospensione temporanea |

Questo meccanismo incentiva i nodi a mantenere standard elevati e garantisce che chi fa una richiesta riceva sempre risposte di qualità.

## Crediti e gamification

Il sistema di crediti è volutamente semplice. Non ci sono criptovalute, non ci sono token speculativi. I crediti sono interni alla piattaforma e servono esclusivamente per utilizzare i servizi.

**Come si guadagnano:**
- Nodo attivo per 1 ora: +10 crediti base
- Risposta con latenza < 2 secondi: bonus +20%
- Score Tier A: moltiplicatore x1.5
- Invito di un nuovo nodo (attivo > 72 ore): +100 crediti una tantum

**I livelli utente:**

| Livello | Crediti | Query/giorno | Extra |
|---------|---------|--------------|-------|
| Seme | 0-100 | 50 | Modelli base |
| Radice | 100-500 | 200 | Modelli avanzati |
| Albero | 500-2.000 | Illimitato | Priorità in coda |
| Foresta | 2.000+ | Illimitato | Voto governance + badge |

La gamification non è fine a se stessa: classifiche, badge e livelli motivano i contributori e creano una community attiva.

## Per chi è pensato AXON

### Privati e hobbisti
AI gratuita illimitata senza abbonamento. Il PC contribuisce di notte, di giorno usi i crediti accumulati. Privacy totale: le tue query non escono mai dalla rete comunitaria.

### Piccole imprese italiane
Zero costi API. Nessuna fattura OpenAI o Anthropic. Dati aziendali che restano in Italia, conformità GDPR nativa. L'API è compatibile OpenAI: cambi solo l'endpoint, il codice rimane identico.

### Sviluppatori
API REST open source, drop-in replacement per OpenAI. Sandbox gratuita illimitata per testing. Scelta libera del modello: Llama, Mistral, Phi, Gemma. Possibilità di gestire nodi specializzati (es. solo per codice o per una lingua specifica).

### Scuole e no-profit
AI didattica completamente gratuita. Nessun dato sensibile di minori esce dall'ente. Sovranità digitale europea: nessuna dipendenza da big tech straniere.

## La roadmap

Il progetto si sviluppa in quattro fasi:

**Fase 1 — Proof of Concept (Mesi 1-2)**
Nodo agent base con Ollama, router centralizzato semplice, sistema QoS base, installer multipiattaforma, repository GitHub pubblico.

**Fase 2 — Qualità e Community (Mesi 2-4)**
Benchmark automatico, score multi-metrica, dashboard web per contributori, sistema inviti, discovery automatica LAN.

**Fase 3 — Decentralizzazione (Mesi 4-7)**
DHT per discovery WAN, router distribuito, validatori peer-to-peer, knowledge base RAG distribuita, auto-update nodi.

**Fase 4 — Ecosistema (Mesi 7-12+)**
API pubblica stabile, nodi specializzati per dominio, governance comunitaria, programma partner per enti e scuole.

## Sicurezza e privacy by design

AXON è costruito con la sicurezza come principio fondante:
- Comunicazioni cifrate TLS 1.3 tra tutti i nodi
- Modelli che girano localmente: le query non escono mai dal nodo che le elabora
- Crediti firmati crittograficamente per prevenire manipolazioni
- Container Docker con permessi minimi (principle of least privilege)
- Sistema di reputazione che rende economicamente svantaggioso il comportamento malevolo
- Conformità GDPR by design: nessun dato personale necessario per partecipare

## Perché AXON, perché adesso

Siamo a un bivio. L'intelligenza artificiale sta diventando infrastruttura critica come l'elettricità o internet. Ma a differenza di queste, è completamente controllata da poche aziende americane. L'Europa è consumatore, non produttore. Paghiamo, dipendiamo, non controlliamo.

AXON è una risposta concreta. Come Wikipedia ha democratizzato la conoscenza, come Linux ha democratizzato il sistema operativo, AXON vuole democratizzare l'AI. Renderla accessibile a tutti, controllata da tutti, costruita da tutti.

La potenza per farlo esiste già. È distribuita su milioni di PC nel mondo che aspettano solo di essere connessi.

**AXON — The community AI network that thinks together.**

---

## Vuoi partecipare?

Il progetto è in fase di sviluppo attivo. Se vuoi contribuire — come sviluppatore, come tester, o semplicemente mettendo a disposizione il tuo PC — visita:

- **Sito web**: axon.community
- **GitHub**: github.com/axon-network
- **Discord**: discord.gg/axon
- **Email**: hello@axon.community

Il codice è open source (licenza MIT). La governance è comunitaria. Il futuro è distribuito.

---

## Seguimi sui Social

Resta aggiornato sulle ultime novità tech! Seguimi sui miei canali social per contenuti esclusivi e discussioni sulla tecnologia:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Articoli professionali e networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community e aggiornamenti

**Non dimenticare di iscriverti alla newsletter per ricevere gli articoli direttamente nella tua inbox!**
"""

ARTICLE_EXCERPT_IT = "AXON è una rete AI comunitaria P2P che permette di usare intelligenza artificiale gratuitamente contribuendo con la potenza computazionale inutilizzata del proprio PC. Zero costi, privacy totale, sovranità digitale."

ARTICLE_TLDR_IT = "AXON trasforma i PC inutilizzati in una rete distribuita per AI gratuita. Contribuisci potenza quando non usi il computer, ricevi crediti per usare AI illimitata. Niente abbonamenti, niente big tech, privacy totale. Open source e governance comunitaria."

# ============================================================================
# ENGLISH VERSION
# ============================================================================

ARTICLE_TITLE_EN = "AXON: The Community AI Network That Thinks Together"

ARTICLE_CONTENT_EN = """
Imagine being able to use artificial intelligence as powerful as ChatGPT or Claude, completely free, without subscriptions, without giving your data to any American big tech company. Imagine that your PC, when you're not using it, contributes to making all this possible. This isn't science fiction: it's called AXON.

## The Problem Nobody Wants to Address

There's an elephant in the artificial intelligence room. To use the best AI models today, you need to pay between €18 and €30 per month. For an individual, it's a luxury. For a small Italian business, multiplied by each employee, it becomes unsustainable. For a school or non-profit organization? Forget it.

But it gets worse. Every time you write a query to ChatGPT, your data travels to American servers. Every question, every document, every creative idea you submit to AI ends up in data centers controlled by foreign companies. For a company handling sensitive data, this is a compliance issue. For a European citizen, it's a matter of digital sovereignty.

And meanwhile, as I write these lines, billions of PCs worldwide are doing... nothing. Your home computer is on, but it's probably using less than 5% of its power. Corporate servers sleep at night. Office workstations remain unused for 16 hours a day. It's a colossal waste.

## AXON: How It Works

AXON (AI Exchange Open Network) completely flips the paradigm. Instead of paying a subscription to OpenAI, you contribute the computational power you already own but don't use. In return, you receive credits that allow you to use AI for free.

The principle is simple: **give power when you're not using it, receive unlimited AI when you need it**.

If you're familiar with P2P networks from the 2000s — eMule, BitTorrent, Gnutella — the concept will sound familiar. Except instead of sharing files, nodes share AI inference. Each participant locally runs a language model (LLM) via Ollama, and when a request comes from the network, they process it and return the response.

### The Architecture in Detail

The AXON network consists of four fundamental elements:

**Contributor Node**: the heart of the system. A PC or server running an LLM model (Llama, Mistral, Phi, Gemma) that processes queries for the network. Installation happens with a single command: the script automatically detects the operating system, verifies hardware requirements, installs Docker if necessary, and configures everything.

**Router/Orchestrator**: selects the optimal node for each request, balancing quality, latency, and availability. There's no central server: routing logic is distributed.

**Registry**: a distributed catalog of all active nodes, implemented on Redis for fast access.

**QoS Monitor**: the system that measures and certifies each node's quality, assigning scores that determine priority and rewards.

## The Quality System That Makes the Difference

Not all nodes are equal. A PC with an RTX 4090 GPU responds in milliseconds; an old laptop takes seconds. AXON manages this heterogeneity with a sophisticated Quality of Service system.

Each node is evaluated on four metrics:
- **Response Latency** (25%): how quickly it generates tokens
- **Uptime** (25%): percentage of time online in the last 24 hours
- **Output Quality** (30%): automatic periodic benchmarks with verified responses
- **Hardware** (20%): RAM, GPU, CPU verified at onboarding

The composite score (0-100) determines the node's tier:

| Tier | Score | Benefits |
|------|-------|----------|
| A | 85-100 | Maximum priority, credit multiplier x1.5, Gold badge |
| B | 60-84 | Normal traffic, access to all models |
| C | 40-59 | Reduced traffic, base models only |
| Excluded | <40 | Temporary suspension |

This mechanism incentivizes nodes to maintain high standards and ensures that requesters always receive quality responses.

## Credits and Gamification

The credit system is intentionally simple. No cryptocurrencies, no speculative tokens. Credits are internal to the platform and serve exclusively to use services.

**How to Earn:**
- Active node for 1 hour: +10 base credits
- Response with latency < 2 seconds: +20% bonus
- Tier A score: x1.5 multiplier
- Invite a new node (active > 72 hours): +100 one-time credits

**User Levels:**

| Level | Credits | Queries/day | Extra |
|-------|---------|-------------|-------|
| Seed | 0-100 | 50 | Base models |
| Root | 100-500 | 200 | Advanced models |
| Tree | 500-2,000 | Unlimited | Queue priority |
| Forest | 2,000+ | Unlimited | Governance vote + badge |

Gamification isn't an end in itself: rankings, badges, and levels motivate contributors and create an active community.

## Who Is AXON For

### Individuals and Hobbyists
Unlimited free AI without subscriptions. Your PC contributes at night, during the day you use accumulated credits. Total privacy: your queries never leave the community network.

### Small Italian Businesses
Zero API costs. No OpenAI or Anthropic invoices. Company data stays in Italy, native GDPR compliance. The API is OpenAI-compatible: just change the endpoint, the code stays identical.

### Developers
Open source REST API, drop-in replacement for OpenAI. Unlimited free sandbox for testing. Free model choice: Llama, Mistral, Phi, Gemma. Ability to manage specialized nodes (e.g., code-only or language-specific).

### Schools and Non-profits
Completely free educational AI. No sensitive data from minors leaves the institution. European digital sovereignty: no dependence on foreign big tech.

## The Roadmap

The project develops in four phases:

**Phase 1 — Proof of Concept (Months 1-2)**
Base node agent with Ollama, simple centralized router, basic QoS system, multiplatform installer, public GitHub repository.

**Phase 2 — Quality and Community (Months 2-4)**
Automatic benchmark, multi-metric score, web dashboard for contributors, invitation system, automatic LAN discovery.

**Phase 3 — Decentralization (Months 4-7)**
DHT for WAN discovery, distributed router, peer-to-peer validators, distributed RAG knowledge base, auto-update nodes.

**Phase 4 — Ecosystem (Months 7-12+)**
Stable public API, domain-specialized nodes, community governance, partner program for institutions and schools.

## Security and Privacy by Design

AXON is built with security as a founding principle:
- TLS 1.3 encrypted communications between all nodes
- Models run locally: queries never leave the processing node
- Cryptographically signed credits to prevent manipulation
- Docker containers with minimal permissions (principle of least privilege)
- Reputation system making malicious behavior economically disadvantageous
- GDPR compliance by design: no personal data required to participate

## Why AXON, Why Now

We're at a crossroads. Artificial intelligence is becoming critical infrastructure like electricity or the internet. But unlike these, it's completely controlled by a few American companies. Europe is a consumer, not a producer. We pay, we depend, we don't control.

AXON is a concrete answer. As Wikipedia democratized knowledge, as Linux democratized the operating system, AXON wants to democratize AI. Make it accessible to everyone, controlled by everyone, built by everyone.

The power to do this already exists. It's distributed across millions of PCs worldwide waiting to be connected.

**AXON — The community AI network that thinks together.**

---

## Want to Participate?

The project is in active development. If you want to contribute — as a developer, tester, or simply by making your PC available — visit:

- **Website**: axon.community
- **GitHub**: github.com/axon-network
- **Discord**: discord.gg/axon
- **Email**: hello@axon.community

The code is open source (MIT license). Governance is community-driven. The future is distributed.

---

## Follow Me on Social Media

Stay updated on the latest tech news! Follow me on my social channels for exclusive content and tech discussions:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Professional articles and networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community and updates

**Don't forget to subscribe to the newsletter to receive articles directly in your inbox!**
"""

ARTICLE_EXCERPT_EN = "AXON is a P2P community AI network that allows you to use artificial intelligence for free by contributing your PC's unused computational power. Zero costs, total privacy, digital sovereignty."

ARTICLE_TLDR_EN = "AXON transforms unused PCs into a distributed network for free AI. Contribute power when you're not using your computer, receive credits for unlimited AI. No subscriptions, no big tech, total privacy. Open source and community governance."

# Meta info
META_KEYWORDS_IT = "AXON, rete AI distribuita, intelligenza artificiale gratuita, P2P AI, AI comunitaria, open source AI, privacy AI, sovranità digitale, LLM locale, Ollama, alternativa ChatGPT gratuita"
META_KEYWORDS_EN = "AXON, distributed AI network, free artificial intelligence, P2P AI, community AI, open source AI, AI privacy, digital sovereignty, local LLM, Ollama, free ChatGPT alternative"

SUGGESTED_TAGS = ["AI", "Open Source", "P2P", "Distributed Computing", "Privacy", "LLM", "Community", "AXON"]

COVER_IMAGE_PROMPT = "A futuristic visualization of interconnected glowing nodes forming a neural network pattern, computers and servers connected by bright blue and orange energy streams, symbolizing distributed AI power sharing, dark tech background with constellation-like connection points, highly detailed digital art, cyberpunk aesthetic"

# Category ID for AI/Tech articles
CATEGORY_ID = 8


def generate_slug(title: str) -> str:
    """Generate URL-friendly slug from title"""
    slug = title.lower()
    # Remove special characters
    slug = re.sub(r'[àáâãäå]', 'a', slug)
    slug = re.sub(r'[èéêë]', 'e', slug)
    slug = re.sub(r'[ìíîï]', 'i', slug)
    slug = re.sub(r'[òóôõö]', 'o', slug)
    slug = re.sub(r'[ùúûü]', 'u', slug)
    slug = re.sub(r'[ñ]', 'n', slug)
    slug = re.sub(r"[''']", '', slug)
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'\s+', '-', slug)
    slug = re.sub(r'-+', '-', slug)
    slug = slug.strip('-')
    return slug


async def publish_axon_article():
    """Publish the AXON article to the database and social media"""

    print("\n" + "=" * 70)
    print("AXON ARTICLE PUBLISHER")
    print("=" * 70)

    # Notify start
    notify_start(ARTICLE_TITLE_IT, "technical")

    # Generate slugs
    slug_it = generate_slug(ARTICLE_TITLE_IT)
    slug_en = generate_slug(ARTICLE_TITLE_EN)

    print(f"\nTitle IT: {ARTICLE_TITLE_IT}")
    print(f"Title EN: {ARTICLE_TITLE_EN}")
    print(f"Slug IT: {slug_it}")
    print(f"Slug EN: {slug_en}")

    # Create GeneratedArticle object
    article = GeneratedArticle(
        # Italian
        title=ARTICLE_TITLE_IT,
        slug=slug_it,
        excerpt=ARTICLE_EXCERPT_IT,
        tldr=ARTICLE_TLDR_IT,
        content=ARTICLE_CONTENT_IT.strip(),
        meta_title=f"{ARTICLE_TITLE_IT} | Antonio Pedoto",
        meta_description=ARTICLE_EXCERPT_IT[:160],
        meta_keywords=META_KEYWORDS_IT,

        # English
        title_en=ARTICLE_TITLE_EN,
        slug_en=slug_en,
        excerpt_en=ARTICLE_EXCERPT_EN,
        tldr_en=ARTICLE_TLDR_EN,
        content_en=ARTICLE_CONTENT_EN.strip(),
        meta_title_en=f"{ARTICLE_TITLE_EN} | Antonio Pedoto",
        meta_description_en=ARTICLE_EXCERPT_EN[:160],
        meta_keywords_en=META_KEYWORDS_EN,

        # Shared
        cover_image_prompt=COVER_IMAGE_PROMPT,
        suggested_tags=SUGGESTED_TAGS,
        category_id=CATEGORY_ID,
        source_url="https://axon.community",
        source_name="AXON Network"
    )

    # Connect to database
    db = Database()
    await db.connect()

    try:
        # Step 1: Generate cover image
        print("\nGenerating cover image...")
        cover_image_path = None

        try:
            async with ImageHandler() as img_handler:
                cover_image_path = await img_handler.get_article_image(
                    article.slug,
                    article.cover_image_prompt
                )

            if cover_image_path:
                print(f"Cover image generated: {cover_image_path}")
            else:
                print("Warning: Cover image generation failed")
        except Exception as e:
            print(f"Warning: Image generation error: {e}")

        # Step 2: Insert into database
        print("\nInserting article into database...")
        article_id = await db.insert_article(article, cover_image_path)

        if not article_id:
            print("ERROR: Failed to insert article into database")
            notify_error(ARTICLE_TITLE_IT, "Database insertion failed", "publication")
            return

        print(f"Article inserted with ID: {article_id}")

        # Step 3: Add tags
        print("\nAdding tags...")
        await db.add_article_tags(article_id, article.suggested_tags)
        print(f"Tags added: {', '.join(article.suggested_tags)}")

        # Step 4: Post to social media
        print("\nPosting to social media...")
        social_results = {}

        if config.SOCIAL_POSTING_ENABLED:
            social_manager = SocialMediaManager()
            social_results = await social_manager.post_article(article, article_id)

            for platform, result in social_results.items():
                if isinstance(result, dict):
                    success = result.get("success", False)
                    url = result.get("url", "")
                    status = "OK" if success else "FAILED"
                    print(f"  {platform}: {status} {url}")
                else:
                    status = "OK" if result else "FAILED"
                    print(f"  {platform}: {status}")
        else:
            print("  Social posting disabled")

        # Step 5: Generate podcast (optional)
        try:
            print("\nGenerating podcast...")
            podcast_gen = PodcastGenerator()
            podcast = await podcast_gen.generate_podcast(article_id=article_id)
            if podcast:
                print(f"Podcast generated: {podcast.title} ({podcast.duration_seconds}s)")
            else:
                print("Podcast generation skipped or failed")
            await podcast_gen.close_db()
        except Exception as e:
            print(f"Podcast generation error (non-fatal): {e}")

        # Final summary
        print("\n" + "=" * 70)
        print("AXON ARTICLE PUBLISHED SUCCESSFULLY!")
        print("=" * 70)
        print(f"ID: {article_id}")
        print(f"Title IT: {article.title}")
        print(f"Title EN: {article.title_en}")
        print(f"Slug: {article.slug}")
        print(f"Words IT: {len(article.content.split())}")
        print(f"Words EN: {len(article.content_en.split())}")
        print(f"\nURL IT: https://antoniopedoto.it/articles/{article.slug}")
        print(f"URL EN: https://antoniopedoto.it/en/articles/{article.slug}")
        print("=" * 70 + "\n")

        # Notify success
        notify_published(
            title=article.title,
            article_type="technical",
            article_id=article_id,
            slug=article.slug,
            social_results=social_results
        )

        return article_id

    except Exception as e:
        logger.error(f"Error publishing article: {e}")
        import traceback
        traceback.print_exc()
        notify_error(ARTICLE_TITLE_IT, str(e), "publication")

    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(publish_axon_article())
