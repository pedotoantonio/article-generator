# Article Generator - Documentazione Tecnica Completa

**Versione:** 2.0
**Ultima modifica:** 2026-02-18
**Piattaforma target:** antoniopedoto.it
**Ambiente:** Ubuntu 22.04 LTS / Python 3.11+

---

## 1. Panoramica Sistema

Article Generator è un sistema automatizzato per la generazione, pubblicazione e distribuzione di contenuti bilingue (Italiano/Inglese) su un magazine tecnologico. Il sistema genera:

1. **Articoli Tecnici** - Articoli approfonditi su tecnologia, AI, cybersecurity (7000-8000 parole)
2. **Storie CyberLeo** - Storie educative per bambini sulla sicurezza informatica (in standby)
3. **Video YouTube** - Video animati delle storie CyberLeo
4. **Podcast** - Dialoghi stile NotebookLM con due voci

---

## 2. Stack Tecnologico

### 2.1 Linguaggio e Runtime
| Componente | Versione | Uso |
|------------|----------|-----|
| Python | 3.11+ | Runtime principale |
| asyncio | stdlib | Programmazione asincrona |
| APScheduler | 3.10+ | Scheduling task |

### 2.2 Dipendenze Python (requirements.txt)
```
aiohttp>=3.9.0          # HTTP client asincrono
asyncpg>=0.29.0         # Driver PostgreSQL async
openai>=1.12.0          # API OpenAI (GPT-4o, DALL-E, TTS)
feedparser>=6.0.10      # Parsing RSS feeds
beautifulsoup4>=4.12.0  # Parsing HTML
lxml>=5.0.0             # Parser XML
APScheduler>=3.10.0     # Scheduler
python-dotenv>=1.0.0    # Variabili ambiente
colorlog>=6.8.0         # Logging colorato
httpx>=0.25.0           # HTTP client moderno
google-api-python-client>=2.100.0  # YouTube API
google-auth-oauthlib>=1.1.0        # OAuth Google
resend                  # Email API
huggingface_hub         # Generazione immagini gratuite
groq                    # LLM alternativo gratuito
```

### 2.3 Database
| Componente | Versione | Dettagli |
|------------|----------|----------|
| PostgreSQL | 18 | Database principale |
| asyncpg | - | Driver async |

### 2.4 Servizi Esterni
| Servizio | Uso | Costo |
|----------|-----|-------|
| OpenAI GPT-4o | Generazione testo | $$ |
| OpenAI DALL-E 3 | Generazione immagini | $$ |
| OpenAI TTS | Text-to-Speech | $ |
| Groq (Llama 3.3 70B) | LLM fallback | GRATUITO |
| Hugging Face FLUX | Immagini fallback | GRATUITO |
| Pollinations.ai | Immagini fallback | GRATUITO |
| Piper TTS | Audio locale italiano | GRATUITO |
| ElevenLabs | TTS alta qualità | $ |
| Resend | Email transazionali | GRATUITO |
| Telegram Bot API | Notifiche | GRATUITO |
| LinkedIn API | Posting social | GRATUITO |
| Facebook Graph API | Posting social | GRATUITO |
| Twitter/X API | Posting social | $ |
| YouTube Data API | Upload video | GRATUITO |

---

## 3. Architettura Modulare

```
article-generator/
├── main.py                    # Entry point, scheduler, orchestrazione
├── config.py                  # Configurazione centralizzata
├── database.py                # Operazioni database async
├── llm_client.py              # Client LLM con fallback OpenAI → Groq
│
├── # GENERAZIONE CONTENUTI
├── news_fetcher.py            # Fetching RSS/Web news
├── article_generator.py       # Generazione articoli tecnici
├── cyberleo_generator.py      # Generazione storie bambini
├── video_story_generator.py   # Generazione script video
├── podcast_generator.py       # Generazione podcast dialogati
│
├── # MEDIA
├── image_handler.py           # Generazione/download immagini
├── audio_handler.py           # Generazione audio TTS
├── video_generator.py         # Rendering video
│
├── # DISTRIBUZIONE
├── social_poster.py           # Posting multi-piattaforma
├── email_notifier.py          # Notifiche email
├── telegram_notifier.py       # Notifiche Telegram
├── youtube_uploader.py        # Upload YouTube
│
├── # VALIDAZIONE
├── story_validator.py         # Validazione allineamento componenti
├── content_policy_checker.py  # Filtro contenuti
│
├── # UTILITIES
├── characters.py              # Definizioni personaggi CyberLeo
├── story_manifest.py          # Manifest storie
│
├── # DATI
├── data/
│   ├── news_queue.json        # Coda notizie
│   ├── progress.json          # Stato avanzamento
│   ├── cyberleo_used_topics.json
│   └── client_secrets.json    # OAuth YouTube
│
├── # MODELLI LOCALI
├── models/piper/              # Modelli TTS Piper
├── voices/                    # Voci Piper (paola.onnx, riccardo.onnx)
│
└── logs/                      # File di log
```

---

## 4. Moduli - Specifiche Dettagliate

### 4.1 main.py - Orchestrazione

**Classe:** `ArticleGeneratorService`

**Funzionalità:**
- Gestisce il ciclo di vita del servizio
- Scheduler APScheduler per task programmati
- Coordina generazione articoli e CyberLeo

**Job Schedulati:**
| Job | Trigger | Funzione |
|-----|---------|----------|
| daily_news_fetch | Cron (5:00) | Fetch notizie giornaliere |
| article_generation | Cron (6:00) | Genera articolo del giorno |
| cyberleo_generation | Cron (6:05) | Genera storia CyberLeo (DISABILITATO) |
| youtube_video | Cron (9:00) | Genera/carica video YouTube |
| daily_summary | Cron (23:59) | Email riepilogo giornaliero |
| reset_counter | Cron (0:00) | Reset contatori giornalieri |

**Modalità CLI:**
```bash
python main.py --mode service    # Servizio continuo
python main.py --mode single     # Singolo articolo da news
python main.py --mode topic -t "Titolo"  # Articolo custom
python main.py --mode cyberleo   # Singola storia CyberLeo
python main.py --mode video      # Genera video YouTube
```

---

### 4.2 config.py - Configurazione

**Variabili Ambiente Richieste:**

```env
# DATABASE
DB_HOST=localhost
DB_PORT=5432
DB_NAME=antoniopedoto_db
DB_USER=antoniopedoto
DB_PASSWORD=xxx

# LLM
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4o
GROQ_API_KEY=gsk_xxx           # Fallback gratuito

# EMAIL
RESEND_API_KEY=re_xxx
NOTIFICATION_EMAIL=admin@example.com
FROM_EMAIL=Article Generator <noreply@resend.dev>

# SCHEDULER
ARTICLE_INTERVAL_HOURS=24
DAILY_SEARCH_HOUR=5
ARTICLE_PUBLISH_HOUR=6
MAX_ARTICLES_PER_DAY=1

# SOCIAL MEDIA
TELEGRAM_BOT_TOKEN=xxx
TELEGRAM_CHAT_ID=xxx
FACEBOOK_PAGE_ID=xxx
FACEBOOK_ACCESS_TOKEN=xxx
LINKEDIN_ACCESS_TOKEN=xxx
LINKEDIN_PERSON_ID=xxx
TWITTER_API_KEY=xxx
TWITTER_API_SECRET=xxx
TWITTER_ACCESS_TOKEN=xxx
TWITTER_ACCESS_SECRET=xxx

# IMMAGINI
PEXELS_API_KEY=xxx             # Fallback stock photos
HF_TOKEN=hf_xxx                # Hugging Face

# AUDIO
ELEVENLABS_API_KEY=xxx         # TTS premium

# YOUTUBE
YOUTUBE_CHANNEL_ID=xxx
YOUTUBE_UPLOAD_ENABLED=false

# ARTICOLI
DEFAULT_AUTHOR_ID=dummy-user
DEFAULT_CATEGORY_ID=8
SOCIAL_POSTING_ENABLED=true
```

**Path Importanti:**
```python
UPLOADS_DIR = "/var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/articles"
CYBERLEO_UPLOADS_DIR = "/home/sysadmin/cyberleo-website/frontend/public/uploads/stories"
CYBERLEO_VIDEO_DIR = "/home/sysadmin/cyberleo-website/frontend/public/videos"
```

---

### 4.3 llm_client.py - Client LLM con Fallback

**Funzionalità:**
- Client unificato per OpenAI e Groq
- Fallback automatico quando quota OpenAI esaurita
- Reset giornaliero dello stato fallback

**Mapping Modelli:**
| OpenAI | Groq |
|--------|------|
| gpt-4o | llama-3.3-70b-versatile |
| gpt-4o-mini | llama-3.1-8b-instant |
| gpt-4-turbo | llama-3.3-70b-versatile |
| gpt-3.5-turbo | llama-3.1-8b-instant |

**API:**
```python
from llm_client import get_llm_client

llm = get_llm_client()
response = await llm.chat_completion(
    messages=[...],
    model="gpt-4o",
    temperature=0.7,
    max_tokens=4000
)
```

---

### 4.4 news_fetcher.py - Aggregazione News

**Fonti RSS Integrate:**
- TechCrunch
- Ars Technica
- The Verge
- Wired
- Hacker News (hnrss.org)
- MIT Tech Review
- ZDNet
- Engadget
- VentureBeat
- The Register

**Funzionalità:**
- Fetch parallelo da tutte le fonti
- Deduplicazione basata su similarità titoli (>60%)
- Scoring priorità basato su keywords
- Boost per notizie recenti (<24h)

**Keywords Priorità:**
```python
PRIORITY_KEYWORDS = [
    "AI", "artificial intelligence", "machine learning", "GPT", "LLM",
    "cloud", "kubernetes", "docker", "devops",
    "security", "cybersecurity", "vulnerability", "hack",
    "programming", "python", "javascript", "rust", "golang",
    "linux", "open source", "github", ...
]
```

---

### 4.5 article_generator.py - Generazione Articoli

**Struttura Output:**
```python
@dataclass
class GeneratedArticle:
    # Italiano
    title: str
    slug: str
    excerpt: str
    tldr: str
    content: str
    meta_title: str
    meta_description: str
    meta_keywords: str

    # Inglese
    title_en: str
    slug_en: str
    excerpt_en: str
    tldr_en: str
    content_en: str
    meta_title_en: str
    meta_description_en: str
    meta_keywords_en: str

    # Shared
    cover_image_prompt: str
    suggested_tags: List[str]
    category_id: int
    source_url: str
    source_name: str
```

**Pipeline Multi-Step:**
1. `_generate_outline()` - Genera struttura con 10-12 sezioni
2. `_generate_section()` - Genera ogni sezione (500-600 parole)
3. `_humanize_article()` - Rende il testo naturale
4. `_clean_article_content()` - Pulizia caratteri
5. `_generate_metadata()` - Meta tags e keywords
6. `_generate_english_article()` - Traduzione EN
7. `_generate_image_prompt()` - Prompt per DALL-E

**Caratteristiche Stile:**
- Hook potente iniziale
- Storytelling coinvolgente
- Dati e statistiche
- Box speciali (💡 Lo sapevi che...)
- FAQ con 5-7 domande
- Call to action finale

---

### 4.6 image_handler.py - Gestione Immagini

**Cascade di Generazione:**
1. **DALL-E 3** (OpenAI) - Qualità premium, 1792x1024
2. **Hugging Face FLUX** - Gratuito, con quota
3. **Pollinations.ai** - 100% gratuito, no quota
4. **Pexels API** - Stock photos fallback
5. **Picsum** - Ultimo fallback

**API:**
```python
async with ImageHandler() as handler:
    # Per articoli tecnici
    path = await handler.get_article_image(slug, prompt)
    # Output: /uploads/articles/{slug}/cover.jpg

    # Per CyberLeo
    path = await handler.get_cyberleo_image(slug, prompt)
    # Output: /uploads/stories/{slug}/cover.jpg

    # Scene illustrate
    scenes = await handler.generate_cyberleo_scene_images(slug, scenes_list)
```

---

### 4.7 audio_handler.py - Generazione Audio

**Cascade TTS:**
1. **Piper TTS** (locale) - Italiano nativo, gratuito, veloce
2. **ElevenLabs** - Alta qualità cloud
3. **OpenAI TTS HD** - Fallback finale

**Modelli Piper:**
- `it_IT-paola-medium.onnx` - Voce femminile italiana
- `riccardo.onnx` - Voce maschile italiana (podcast)

**Preprocessing Testo:**
- Sostituzione nomi personaggi con versioni fonetiche italiane
- Traduzione termini tecnici inglesi → italiano
- Rimozione emoji e markdown
- Normalizzazione onomatopee

**API:**
```python
handler = AudioHandler()
audio_files = await handler.generate_story_audio(slug, pages_list)
# Output: /uploads/stories/{slug}/audio_{n}.mp3
```

---

### 4.8 social_poster.py - Distribuzione Social

**Piattaforme Supportate:**

| Piattaforma | Classe | Caratteristiche |
|-------------|--------|-----------------|
| Telegram | `TelegramPoster` | HTML, immagini, preview link |
| Twitter/X | `TwitterPoster` | OAuth 1.0a, 280 char limit |
| Facebook | `FacebookPoster` | Graph API v18.0, foto con caption |
| LinkedIn | `LinkedInPoster` | UGC Post, contenuto EN completo |

**Formato LinkedIn:**
- Articolo completo in inglese (max 3000 char)
- Sezione sources con link
- Link al sito IT e EN
- Bio autore

**API:**
```python
manager = SocialMediaManager()
results = await manager.post_article(article, article_id)
# Returns: {"Telegram": True, "LinkedIn": {"success": True, "url": "..."}, ...}
```

---

### 4.9 database.py - Operazioni Database

**Schema Tabella `articles`:**
```sql
CREATE TABLE articles (
    id SERIAL PRIMARY KEY,
    title VARCHAR NOT NULL,
    slug VARCHAR UNIQUE NOT NULL,
    excerpt TEXT,
    tldr TEXT,
    content TEXT,
    meta_title VARCHAR,
    meta_description TEXT,
    meta_keywords TEXT,

    title_en VARCHAR,
    slug_en VARCHAR,
    excerpt_en TEXT,
    tldr_en TEXT,
    content_en TEXT,
    meta_title_en VARCHAR,
    meta_description_en TEXT,
    meta_keywords_en TEXT,

    cover_image VARCHAR,
    image_size INTEGER DEFAULT 70,
    media_type VARCHAR DEFAULT 'text',
    read_time INTEGER,
    read_time_en INTEGER,

    published BOOLEAN DEFAULT TRUE,
    published_en BOOLEAN DEFAULT TRUE,
    published_at TIMESTAMP,
    published_at_en TIMESTAMP,
    featured BOOLEAN DEFAULT FALSE,

    category_id INTEGER REFERENCES categories(id),
    author_id VARCHAR NOT NULL,
    primary_language VARCHAR DEFAULT 'it',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Tabelle Correlate:**
- `categories` - Categorie articoli
- `tags` - Tag
- `article_tags` - Relazione M:N articoli-tag
- `cyberleo_videos` - Tracking video YouTube

**API:**
```python
async with Database() as db:
    article_id = await db.insert_article(article, cover_image_path)
    await db.add_article_tags(article_id, tags_list)
    titles = await db.get_recent_article_titles(limit=50)
    count = await db.get_article_count_today()
```

---

### 4.10 podcast_generator.py - Podcast Dialogati

**Personaggi:**
- **Marco** (voce maschile) - Esperto tech, spiega concetti
- **Giulia** (voce femminile) - Curiosa, fa domande

**Pipeline:**
1. Fetch articolo da database
2. Genera script dialogo con LLM
3. Genera audio per ogni battuta con Piper TTS
4. Concatena con ffmpeg
5. Salva in `/uploads/podcasts/{article_id}.mp3`

**Output:**
```python
@dataclass
class GeneratedPodcast:
    article_id: int
    article_title: str
    article_slug: str
    title: str
    description: str
    audio_path: str
    duration_seconds: int
    dialogues: List[PodcastDialogue]
```

---

### 4.11 cyberleo_generator.py - Storie Bambini

**Personaggi Principali:**
| ID | Nome | Ruolo |
|----|------|-------|
| cyberleo | CyberLeo | Protagonista, leoncino digitale |
| bitty | Bitty | Coccinella aiutante |
| spammy | Spammy | Pipistrello curioso |
| firewall_fred | Firewall Fred | Orso guardiano |
| virus_vic | Virus Vic | Antagonista buffo |
| password_penny | Password Penny | Fatina chiavi |
| cloud_clara | Cloud Clara | Nuvoletta ricordi |
| hacker_hugo | Hacker Hugo | Antagonista |

**Argomenti (24 temi):**
- Password sicure, Link sospetti, Privacy, Cyberbullismo
- Download sicuri, Email phishing, Amici online
- Tempo schermo, Backup, Aggiornamenti, WiFi pubblico
- Giochi online, Foto/video, Sconosciuti, Acquisti
- Fake news, Webcam, Antivirus, Cookie, Programmazione
- Chiedere aiuto, Identità digitale, Notifiche, Geolocalizzazione

**Output:**
```python
@dataclass
class CyberLeoStory:
    title: str
    title_en: str
    slug: str
    excerpt: str
    excerpt_en: str
    content: str
    content_en: str
    cover_image_prompt: str
    topic: str
    moral: str
    tags: List[str]
    scenes: List[StoryScene]
```

---

### 4.12 telegram_notifier.py - Notifiche Real-time

**Eventi Notificati:**
- `notify_start()` - Inizio generazione
- `notify_status()` - Aggiornamenti stato
- `notify_published()` - Articolo pubblicato (con link social)
- `notify_error()` - Errori

**Formato Messaggio:**
```
📰 Articolo Tecnico Pubblicato!

Titolo: L'AI non sostituirà gli sviluppatori...
ID: #262

🌐 Articolo:
https://antoniopedoto.it/article/slug

📱 Social:
  • LinkedIn: ✅
  • Facebook: ✅

🔗 LinkedIn: https://linkedin.com/feed/update/...
```

---

## 5. Flussi di Dati

### 5.1 Flusso Articolo Automatico

```
┌─────────────────┐
│  News Fetcher   │ ─────┐
│  (RSS + Web)    │      │
└─────────────────┘      │
                         ▼
┌─────────────────┐   ┌─────────────────┐
│  Priority Queue │ ◄─│ Deduplication   │
│  (news_queue)   │   └─────────────────┘
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Content Policy  │ ─── No Russia, No duplicati recenti
│ Checker         │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         Article Generator               │
│  1. Outline (10-12 sezioni)             │
│  2. Sections (500-600 parole ciascuna)  │
│  3. Humanization                        │
│  4. Metadata generation                 │
│  5. English translation                 │
└────────┬────────────────────────────────┘
         │
         ├─────────────────┐
         ▼                 ▼
┌─────────────────┐  ┌─────────────────┐
│  Image Handler  │  │ Podcast Gen     │
│  (DALL-E/HF)    │  │ (Dialog + TTS)  │
└────────┬────────┘  └────────┬────────┘
         │                    │
         ├────────────────────┤
         ▼                    ▼
┌─────────────────────────────────────────┐
│              Database                    │
│  INSERT articles, tags, podcasts        │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         Social Poster                    │
│  Telegram → Facebook → LinkedIn          │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         Notifications                    │
│  Email (Resend) + Telegram Bot          │
└─────────────────────────────────────────┘
```

### 5.2 Flusso Pubblicazione Manuale

```python
# publish_manual_article.py
article = GeneratedArticle(
    title="...", content="...",
    title_en="...", content_en="...",
    ...
)

await db.insert_article(article, cover_image_path)
await db.add_article_tags(article_id, tags)
await social_manager.post_article(article, article_id)
await podcast_gen.generate_podcast(article_id=article_id)
```

---

## 6. Comandi Operativi

### 6.1 Gestione Servizio
```bash
# Script di controllo
./ctl.sh status    # Stato servizio
./ctl.sh start     # Avvia servizio
./ctl.sh stop      # Ferma servizio
./ctl.sh restart   # Riavvia

# Systemd diretto
sudo systemctl status article-generator
sudo systemctl restart article-generator
journalctl -u article-generator -f
```

### 6.2 Generazione Manuale
```bash
cd /home/sysadmin/article-generator
source venv/bin/activate

# Articolo da news
python main.py --mode single

# Articolo custom
python main.py --mode topic -t "Titolo dell'articolo"

# Storia CyberLeo
python main.py --mode cyberleo

# Video YouTube
python main.py --mode video
```

### 6.3 Logs
```bash
tail -f logs/article_generator.log
```

---

## 7. Replica del Sistema

### 7.1 Setup Ambiente
```bash
# 1. Clona repository
git clone <repo> article-generator
cd article-generator

# 2. Virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Dipendenze
pip install -r requirements.txt

# 4. Dipendenze sistema (Ubuntu)
sudo apt install ffmpeg piper-tts

# 5. Modelli Piper TTS
mkdir -p models/piper voices
# Download modelli da huggingface.co/rhasspy/piper-voices

# 6. Configurazione
cp .env.example .env
nano .env  # Inserisci chiavi API

# 7. Database
psql -U postgres -c "CREATE DATABASE mydb;"
# Esegui migrations o importa schema
```

### 7.2 Integrazione Frontend

Il frontend deve:
1. Leggere articoli da tabella `articles`
2. Servire immagini da `/uploads/articles/{slug}/cover.jpg`
3. Servire audio da `/uploads/podcasts/{article_id}.mp3`
4. Supportare routing bilingue (`/articles/` e `/en/articles/`)

### 7.3 Servizio Systemd
```ini
# /etc/systemd/system/article-generator.service
[Unit]
Description=Article Generator Service
After=network.target postgresql.service

[Service]
Type=simple
User=sysadmin
WorkingDirectory=/home/sysadmin/article-generator
Environment=PATH=/home/sysadmin/article-generator/venv/bin:$PATH
ExecStart=/home/sysadmin/article-generator/venv/bin/python main.py --mode service
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

---

## 8. API Reference Rapido

### 8.1 Pubblicazione Articolo Programmatica
```python
from database import Database
from article_generator import GeneratedArticle
from image_handler import ImageHandler
from social_poster import SocialMediaManager

# 1. Crea articolo
article = GeneratedArticle(
    title="...", slug="...", content="...",
    title_en="...", slug_en="...", content_en="...",
    excerpt="...", excerpt_en="...",
    tldr="...", tldr_en="...",
    meta_title="...", meta_description="...", meta_keywords="...",
    meta_title_en="...", meta_description_en="...", meta_keywords_en="...",
    cover_image_prompt="...",
    suggested_tags=["tag1", "tag2"],
    category_id=8,
    source_url="https://...",
    source_name="Source"
)

# 2. Genera immagine
async with ImageHandler() as img:
    cover = await img.get_article_image(article.slug, article.cover_image_prompt)

# 3. Inserisci in DB
db = Database()
await db.connect()
article_id = await db.insert_article(article, cover)
await db.add_article_tags(article_id, article.suggested_tags)

# 4. Pubblica social
manager = SocialMediaManager()
results = await manager.post_article(article, article_id)

await db.close()
```

### 8.2 Generazione Solo Immagine
```python
async with ImageHandler() as handler:
    path = await handler.get_article_image(
        "my-article-slug",
        "A futuristic AI robot in a tech lab, blue neon lights"
    )
```

### 8.3 Generazione Solo Audio
```python
handler = AudioHandler()
audio_files = await handler.generate_story_audio(
    "my-story-slug",
    ["Pagina 1 del racconto...", "Pagina 2 del racconto..."]
)
```

---

## 9. Note Importanti

### 9.1 Regole Editoriali (Hardcoded)
1. **MAI articoli sulla Russia** - Filtro automatico
2. **MAI ripetere argomenti ravvicinati** - Controllo ultimi 20 articoli
3. **Sincronizzazione sito-LinkedIn** - Pubblicazione simultanea

### 9.2 Limiti e Quote
| Servizio | Limite |
|----------|--------|
| OpenAI | Pay-per-use, fallback a Groq |
| DALL-E 3 | ~$0.04/immagine |
| ElevenLabs | 10k char/mese free |
| Hugging Face | Rate limited |
| Pollinations.ai | Illimitato |
| Piper TTS | Illimitato (locale) |

### 9.3 Fallback Chain
```
LLM: OpenAI GPT-4o → Groq Llama 3.3 70B
Images: DALL-E 3 → Hugging Face FLUX → Pollinations → Pexels → Picsum
Audio: Piper TTS → ElevenLabs → OpenAI TTS
```

---

## 10. Troubleshooting

| Problema | Soluzione |
|----------|-----------|
| Quota OpenAI esaurita | Il sistema switcha automaticamente a Groq |
| Immagini non generate | Verifica HF_TOKEN, il sistema usa Pollinations come fallback |
| Audio non italiano | Verifica modello Piper in `models/piper/` |
| Social post fallito | Verifica token in `.env`, controlla rate limits |
| Database connection | Verifica PostgreSQL running e credenziali |

---

**Documentazione generata automaticamente - Article Generator v2.0**
