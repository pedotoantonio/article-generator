#!/usr/bin/env python3
"""
Manual Article Publisher
Publishes a pre-written article to antoniopedoto.it with social media posting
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
# ARTICOLO ITALIANO - L'AI non sostituirà gli sviluppatori
# ============================================================================

ARTICLE_TITLE_IT = "L'AI non sostituirà gli sviluppatori: rivelerà chi lo è davvero"

ARTICLE_CONTENT_IT = """
Immagina di essere uno sviluppatore con anni di esperienza alle spalle, magari passato da junior a senior scalando la gerarchia aziendale. Poi arriva l'AI: tool come GitHub Copilot, Cursor o Claude che scrivono codice in pochi secondi, refactorizzano interi moduli e persino generano test automatici. Panico? No, opportunità. L'intelligenza artificiale non ruberà posti di lavoro, ma metterà in luce chi sa davvero trasformare un problema in un prodotto funzionante. In questo articolo esploreremo come l'AI stia ridefinendo il mondo dello sviluppo software, fase per fase, livello per livello.

## Il mito del programmatore "solo codice"

Sviluppare software non si riduce a digitare righe di codice. È un processo end-to-end che parte dall'analisi dei requisiti – capire cosa vuole davvero il cliente, non cosa dice di volere – e arriva alla manutenzione in produzione, passando per scelte architetturali, gestione dei rischi e compromessi su tempi, costi e qualità. L'AI eccelle nel "dal prompt al codice", ma inciampa miseramente sul resto.

Pensa a un progetto reale: devi integrare un sistema di pagamento in un'app e-commerce. Il cliente dice "voglio Stripe veloce". Tu traduci in requisiti: limiti di budget, scalabilità per Black Friday, compliance GDPR, fallback per downtime. Poi decidi se usare webhook custom o SDK pronti, valuti i trade-off di sicurezza e performance. L'AI può sputare il codice boilerplate, ma non negozierà con il cliente, non preverrà l'impatto di un bug su 10.000 transazioni né si assumerà la responsabilità legale se qualcosa va storto.

Questo è il punto: l'AI amplifica chi ha visione strategica, ma smaschera chi si limitava a copiare-incollare snippet da Stack Overflow. I "senior per anzianità" – quelli bravi solo a mantenere il status quo – ora faticano, mentre chi orchestra l'AI come un assistente potente sale di livello.

## Impatti sul mercato del lavoro

Sì, la domanda di sviluppatori "puri" si contrae. Con l'AI, un team di 5 persone consegna un progetto in metà tempo, riducendo i costi. Aziende low-cost spingono su "codice rapido e economico", con MVP buttati online in giorni. Risultato? Un'esplosione di software mediocri: bug nascosti, chiavi API esposte nei repo GitHub pubblici, vulnerabilità zero-day che costano milioni in breach.

Ma ecco il paradosso: la complessità non sparisce, aumenta. I sistemi diventano distribuiti, multi-cloud, con AI agents che si parlano tra loro. Servono più esperti per progettare, meno manovali del codice. Nel 2026, con agenti autonomi come Devin o Windsurf che gestiscono task end-to-end, il 30-40% dei lavori junior-mid potrebbe evaporare, ma nasceranno ruoli nuovi: AI orchestrator, prompt engineer con skills di system design, security auditor per codice generato.

Per un imprenditore italiano come me, che sviluppa app su Replit e deploya su Docker in Ubuntu, è un campanello d'allarme e un acceleratore. I miei progetti – dalla piattaforma per serie animate ai tool di monetizzazione Telegram – beneficiano enormemente: POC in ore invece che settimane.

## AI per livello di seniority: chi vince, chi perde

### I junior: tutor 24/7 o trappola?

Per un principiante, l'AI è oro. Immagina di imparare React: "Spiegami gli hooks con un esempio e-commerce". Boom, codice funzionante, spiegazione passo-passo. Acceleri l'onboarding del 300%, passi da "non so da dove iniziare" a "ho un prototipo".

Ma attenzione: senza mentoring e code review, interiorizzi pattern tossici. "Funziona in locale" non significa "buon design". Ho visto junior generare app con useState annidati ovunque, N+1 queries non ottimizzate, dipendenze obsolete. L'AI dice sì a tutto, ma non ti insegna a pensare criticamente.

Consiglio pratico: usa l'AI per il 70% del codice, ma fai review manuale sul 30%. Chiedi sempre "perché questo pattern e non un altro?".

### Mid-level: l'élite che decolla

Qui sta il vero boom. Hai basi solide: sai debuggare, refactorizzare, scegliere framework. L'AI diventa il tuo turbo: "Refactor questo modulo Node.js in microservizi con Docker, ottimizza per 10k req/s". Risultato? Analisi architetturale in minuti, non ore.

Nei miei progetti, come il bot Telegram per distribuzione contenuti, l'AI mi ha permesso di sperimentare API Suno per music generation e Midjourney per animazioni, integrandole in un flusso full-stack. Ma guido io: definisco vincoli (budget AWS sotto 50€/mese, latenza <200ms), valuto alternative.

Rischio? Delegare troppo e perdere il "pensiero sporco" – quel mix di intuizione e esperienza che l'AI non ha.

### Senior e lead: dei al comando

Per i veterani, l'AI comprime il time-to-impact. POC impossibili prima (es. simulare un modello ML per raccomandazioni personalizzate) ora in un pomeriggio. Analizzi trade-off architetturali: monolite vs serverless? Kubernetes o Docker Compose?

Ma la scelta finale è tua. L'AI propone 10 varianti; tu decidi basandoti su roadmap aziendale, team skills, rischi futuri. In produzione, generi test E2E, doc automatica, ma revi codice critico a mano. Perché? Un breach non è "colpa dell'AI".

## Il ciclo di vita del software nell'era AI

Dividiamolo in fasi, con best practice reali.

### POC: velocità massima, debito consapevole

Obiettivo: validare un'idea con minimo sforzo. L'AI è regina qui. Prompt: "Builda un'animazione cartoon 5-min con Three.js, style Pixar, storia su un robot musicista". Output: prototipo interattivo.

Devi accettarlo: sicurezza minima, no auth robusta, hack everywhere. Ma segui con MVP se piace.

Esempio mio: testato un'app per repurposing contenuti YouTube → shorts LinkedIn. AI ha generato il core in 2 ore; validato con 100 utenti Telegram.

### MVP: da hack a scalabile

Ora conta manutenibilità. L'AI aiuta su boilerplate (auth JWT, DB schema), ma tu disegni: "Quale queue per video processing? RabbitMQ o SQS?". Rifattorizzi, aggiungi monitoring (Prometheus + Grafana).

Pitfall comune: debito strutturale. Ho visto MVP con AI-generated SQL injection pronte all'uso. Soluzione: SAST tools come SonarQube prima del deploy.

### Produzione: responsabilità umana

Test auto, CI/CD pipeline, observability: l'AI brilla. Ma sicurezza? Manual review su tutto ciò che tocca dati sensibili. Policy: no AI su crittografia custom, audit trail per cambiamenti.

Nel mio stack (Node/Python, Docker su Ubuntu), integro Claude per doc e test, ma pusho solo dopo review.

## Sicurezza: la linea rossa invalicabile

L'AI genera vulnerabilità come Log4Shell su steroidi. Esempi reali: chiavi private in commenti codice, SQLi in query dinamiche, deserializzazione unsafe. In un mondo low-cost, chi verifica?

Strumenti: SAST/DAST (OWASP ZAP), secret scanning (GitHub Advanced), policy zero-trust. E umani: pair programming su feature critiche.

Frattura futura: agenti autonomi gestiranno deploy, ma con "human in the loop" per ethics e liability. L'AI non va in tribunale.

## Dal vibe coding all'intenzionalità

Addio prompt vaghi ("fammi un'app"). Benvenuto spec-driven dev: scrivi specs chiare, testabili ("Feature: upload video → AI clippa highlights <30s → posta su FB/LinkedIn. Constraints: <5s latenza, GDPR compliant").

IDE AI-native (Cursor, VSCode con Copilot X) lo rendono naturale. Il tuo valore? Contesto business, obiettivi misurabili. Il codice è commodity.

Nei miei flussi: specs in Markdown → AI genera → io iteriamo con "migliora X perché Y".

## Implicazioni per freelance e PMI italiane

In Italia, con mercato frammentato e budget risicati, l'AI livella il campo. Un one-man-show come antoniopedoto.it scala: produco musica AI (Suno), animo serie kids, distribuisco multi-canale. Ma vinco competendo su end-to-end: non solo codice, ma strategia monetizzazione (freemium Telegram, app store).

Consiglio: upskill su orchestration. Impara prompt engineering + system design. Usa tool gratuiti: Claude per specs, Grok per debug, Replit per collab.

## Prospettive 2026 e oltre

Con agenti come OpenAI o1-preview, il coding diventa supervisione. Ma complessità esplode: AI che scrivono AI, edge computing, quantum-safe crypto. Serviranno sviluppatori "generalisti rari" – rari perché combinano tech + business + etica.

Per te, sviluppatore: adatta o perisci. Inizia oggi: prendi un side project, 80% AI, 20% tuo genio. Vedrai la differenza.

Cosa ne pensi? Hai provato AI nei tuoi progetti? Dimmi nei commenti – e se vuoi template per specs AI-driven, scrivimi!

---

## Seguimi sui Social

Resta aggiornato sulle ultime novità tech! Seguimi sui miei canali social per contenuti esclusivi e discussioni sulla tecnologia:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Articoli professionali e networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community e aggiornamenti

**Non dimenticare di iscriverti alla newsletter per ricevere gli articoli direttamente nella tua inbox!**
"""

ARTICLE_EXCERPT_IT = "L'intelligenza artificiale non ruberà posti di lavoro agli sviluppatori, ma metterà in luce chi sa davvero trasformare un problema in un prodotto funzionante. Scopri come l'AI sta ridefinendo il mondo dello sviluppo software."

ARTICLE_TLDR_IT = "L'AI amplifica chi ha visione strategica, ma smaschera chi si limitava a copiare-incollare. I junior devono stare attenti a non interiorizzare pattern tossici, i mid-level decollano come elite, i senior diventano dei al comando. La sicurezza resta la linea rossa invalicabile."

# ============================================================================
# VERSIONE INGLESE
# ============================================================================

ARTICLE_TITLE_EN = "AI Won't Replace Developers: It Will Reveal Who Truly Is One"

ARTICLE_CONTENT_EN = """
Imagine being a developer with years of experience, having climbed from junior to senior through the corporate hierarchy. Then AI arrives: tools like GitHub Copilot, Cursor, or Claude that write code in seconds, refactor entire modules, and even generate automated tests. Panic? No, opportunity. Artificial intelligence won't steal jobs—it will highlight who truly knows how to transform a problem into a working product. In this article, let's explore how AI is redefining software development, phase by phase, level by level.

## The Myth of the "Code-Only" Programmer

Software development isn't just about typing lines of code. It's an end-to-end process that starts with requirements analysis—understanding what the client actually wants, not what they say they want—and extends to production maintenance, passing through architectural decisions, risk management, and trade-offs between time, cost, and quality. AI excels at "prompt to code" but stumbles miserably on everything else.

Consider a real project: you need to integrate a payment system into an e-commerce app. The client says "I want Stripe fast." You translate that into requirements: budget limits, Black Friday scalability, GDPR compliance, downtime fallback. Then you decide whether to use custom webhooks or ready-made SDKs, evaluate security and performance trade-offs. AI can spit out boilerplate code, but it won't negotiate with the client, won't anticipate the impact of a bug on 10,000 transactions, and won't take legal responsibility if something goes wrong.

This is the point: AI amplifies those with strategic vision but exposes those who merely copied and pasted snippets from Stack Overflow. The "seniors by tenure"—those good only at maintaining the status quo—now struggle, while those orchestrating AI as a powerful assistant level up.

## Labor Market Impacts

Yes, demand for "pure" developers is contracting. With AI, a team of 5 delivers a project in half the time, reducing costs. Low-cost companies push for "fast and cheap code," with MVPs thrown online in days. The result? An explosion of mediocre software: hidden bugs, API keys exposed in public GitHub repos, zero-day vulnerabilities costing millions in breaches.

But here's the paradox: complexity doesn't disappear—it increases. Systems become distributed, multi-cloud, with AI agents talking to each other. More experts are needed to design, fewer code laborers. In 2026, with autonomous agents like Devin or Windsurf handling end-to-end tasks, 30-40% of junior-mid jobs could evaporate, but new roles will emerge: AI orchestrator, prompt engineer with system design skills, security auditor for generated code.

For an Italian entrepreneur like me, developing apps on Replit and deploying on Docker in Ubuntu, it's both an alarm bell and an accelerator. My projects—from animated series platforms to Telegram monetization tools—benefit enormously: POCs in hours instead of weeks.

## AI by Seniority Level: Winners and Losers

### Juniors: 24/7 Tutor or Trap?

For a beginner, AI is gold. Imagine learning React: "Explain hooks with an e-commerce example." Boom, working code, step-by-step explanation. You accelerate onboarding by 300%, going from "I don't know where to start" to "I have a prototype."

But beware: without mentoring and code review, you internalize toxic patterns. "Works locally" doesn't mean "good design." I've seen juniors generate apps with nested useState everywhere, unoptimized N+1 queries, outdated dependencies. AI says yes to everything but doesn't teach you to think critically.

Practical advice: use AI for 70% of your code, but manually review the other 30%. Always ask "why this pattern and not another?"

### Mid-level: The Elite Takes Off

Here's where the real boom happens. You have solid foundations: you know how to debug, refactor, choose frameworks. AI becomes your turbo: "Refactor this Node.js module into microservices with Docker, optimize for 10k req/s." Result? Architectural analysis in minutes, not hours.

In my projects, like the Telegram bot for content distribution, AI allowed me to experiment with Suno API for music generation and Midjourney for animations, integrating them into a full-stack workflow. But I drive: I define constraints (AWS budget under €50/month, latency <200ms), evaluate alternatives.

The risk? Delegating too much and losing "dirty thinking"—that mix of intuition and experience AI doesn't have.

### Seniors and Leads: Gods in Command

For veterans, AI compresses time-to-impact. Previously impossible POCs (e.g., simulating an ML model for personalized recommendations) now done in an afternoon. You analyze architectural trade-offs: monolith vs serverless? Kubernetes or Docker Compose?

But the final choice is yours. AI proposes 10 variants; you decide based on company roadmap, team skills, future risks. In production, you generate E2E tests, automatic docs, but review critical code by hand. Why? A breach isn't "AI's fault."

## The Software Lifecycle in the AI Era

Let's break it down by phases, with real best practices.

### POC: Maximum Speed, Conscious Debt

Goal: validate an idea with minimal effort. AI reigns here. Prompt: "Build a 5-min cartoon animation with Three.js, Pixar style, story about a musical robot." Output: interactive prototype.

You must accept it: minimal security, no robust auth, hacks everywhere. But follow up with MVP if it works.

My example: tested an app for repurposing YouTube content → LinkedIn shorts. AI generated the core in 2 hours; validated with 100 Telegram users.

### MVP: From Hack to Scalable

Now maintainability matters. AI helps with boilerplate (JWT auth, DB schema), but you design: "Which queue for video processing? RabbitMQ or SQS?" You refactor, add monitoring (Prometheus + Grafana).

Common pitfall: structural debt. I've seen MVPs with AI-generated SQL injection ready to use. Solution: SAST tools like SonarQube before deploy.

### Production: Human Responsibility

Auto tests, CI/CD pipeline, observability: AI shines. But security? Manual review on everything touching sensitive data. Policy: no AI on custom cryptography, audit trail for changes.

In my stack (Node/Python, Docker on Ubuntu), I integrate Claude for docs and tests, but only push after review.

## Security: The Inviolable Red Line

AI generates vulnerabilities like Log4Shell on steroids. Real examples: private keys in code comments, SQLi in dynamic queries, unsafe deserialization. In a low-cost world, who verifies?

Tools: SAST/DAST (OWASP ZAP), secret scanning (GitHub Advanced), zero-trust policy. And humans: pair programming on critical features.

Future fracture: autonomous agents will handle deploys, but with "human in the loop" for ethics and liability. AI doesn't go to court.

## From Vibe Coding to Intentionality

Goodbye vague prompts ("make me an app"). Welcome spec-driven dev: write clear, testable specs ("Feature: upload video → AI clips highlights <30s → post to FB/LinkedIn. Constraints: <5s latency, GDPR compliant").

AI-native IDEs (Cursor, VSCode with Copilot X) make this natural. Your value? Business context, measurable objectives. Code is commodity.

In my workflows: specs in Markdown → AI generates → we iterate with "improve X because Y."

## Implications for Italian Freelancers and SMEs

In Italy, with a fragmented market and tight budgets, AI levels the playing field. A one-man-show like antoniopedoto.it scales: I produce AI music (Suno), animate kids' series, distribute multi-channel. But I win competing end-to-end: not just code, but monetization strategy (Telegram freemium, app store).

Advice: upskill on orchestration. Learn prompt engineering + system design. Use free tools: Claude for specs, Grok for debug, Replit for collab.

## 2026 Perspectives and Beyond

With agents like OpenAI o1-preview, coding becomes supervision. But complexity explodes: AI writing AI, edge computing, quantum-safe crypto. We'll need "rare generalist" developers—rare because they combine tech + business + ethics.

For you, developer: adapt or perish. Start today: take a side project, 80% AI, 20% your genius. You'll see the difference.

What do you think? Have you tried AI in your projects? Tell me in the comments—and if you want templates for AI-driven specs, write to me!

---

## Follow Me on Social Media

Stay updated on the latest tech news! Follow me on my social channels for exclusive content and tech discussions:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Professional articles and networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community and updates

**Don't forget to subscribe to the newsletter to receive articles directly in your inbox!**
"""

ARTICLE_EXCERPT_EN = "Artificial intelligence won't steal jobs from developers—it will highlight who truly knows how to transform a problem into a working product. Discover how AI is redefining software development."

ARTICLE_TLDR_EN = "AI amplifies those with strategic vision but exposes those who merely copied and pasted. Juniors must be careful not to internalize toxic patterns, mid-levels take off as elite, seniors become gods in command. Security remains the inviolable red line."

# Meta info
META_KEYWORDS_IT = "AI sviluppatori, intelligenza artificiale programmazione, GitHub Copilot, Cursor AI, Claude coding, futuro sviluppo software, junior developer AI, senior developer AI, sicurezza codice AI"
META_KEYWORDS_EN = "AI developers, artificial intelligence programming, GitHub Copilot, Cursor AI, Claude coding, future software development, junior developer AI, senior developer AI, AI code security"

SUGGESTED_TAGS = ["AI", "Sviluppo Software", "GitHub Copilot", "Claude", "Cursor", "Programmazione", "Sicurezza Informatica", "Futuro del Lavoro"]

COVER_IMAGE_PROMPT = "A futuristic split-screen showing a human developer working alongside a glowing AI hologram assistant, both collaborating on code projected in mid-air, modern tech office environment with blue and purple neon accents, highly detailed digital art"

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


async def publish_manual_article():
    """Publish the manual article to the database and social media"""

    print("\n" + "=" * 70)
    print("MANUAL ARTICLE PUBLISHER")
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
        source_url="https://antoniopedoto.it",
        source_name="Antonio Pedoto"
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
        print("ARTICLE PUBLISHED SUCCESSFULLY!")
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

    except Exception as e:
        logger.error(f"Error publishing article: {e}")
        import traceback
        traceback.print_exc()
        notify_error(ARTICLE_TITLE_IT, str(e), "publication")

    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(publish_manual_article())
