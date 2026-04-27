"""
Podcast Generator Module
Generates NotebookLM-style podcast dialogues from articles
Uses 2 TTS voices (male/female) for engaging podcast content
"""
import asyncio
import logging
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
from datetime import datetime

from openai import OpenAI
from config import config
from database import Database
from llm_client import get_llm_client

logger = logging.getLogger(__name__)

# OpenAI TTS client
openai_client = OpenAI(api_key=config.OPENAI_API_KEY)

# Podcast output directory
PODCAST_UPLOADS_DIR = Path("/var/www/antoniopedoto.it/frontend/PersonalPortfolio/uploads/podcasts")
VOICES_DIR = Path(__file__).parent / "voices"

@dataclass
class PodcastDialogue:
    """A single dialogue line in the podcast"""
    speaker: str  # "marco" or "giulia"
    text: str

@dataclass
class GeneratedPodcast:
    """Represents a generated podcast"""
    article_id: int
    article_title: str
    article_slug: str
    title: str
    description: str
    audio_path: str
    duration_seconds: int
    dialogues: List[PodcastDialogue]


class PodcastGenerator:
    """Generates podcast dialogues from articles using 2 TTS voices"""

    DIALOGUE_SYSTEM_PROMPT = """Sei uno scrittore di podcast italiano. Il tuo compito è trasformare articoli tecnici in dialoghi coinvolgenti tra due conduttori:

MARCO (voce maschile): Esperto tecnologico, entusiasta, spiega i concetti tecnici in modo accessibile
GIULIA (voce femminile): Curiosa, fa domande intelligenti, rappresenta il punto di vista del pubblico

REGOLE IMPORTANTI:
1. Crea un dialogo NATURALE, come una vera conversazione tra amici
2. Ogni battuta deve essere BREVE (1-3 frasi, massimo 50 parole)
3. Alterna sempre tra Marco e Giulia
4. Usa espressioni colloquiali italiane ("Sai cosa?", "Esatto!", "Aspetta un attimo...")
5. Includi reazioni naturali ("Incredibile!", "Interessante!", "Non ci avevo pensato!")
6. Marco spiega, Giulia fa domande e commenta
7. EVITA lunghi monologhi - mantieni il ritmo veloce
8. Inizia con un'introduzione accogliente e concludi con un saluto
9. Durata target: 15-25 battute totali per un podcast di 5-8 minuti

REGOLE LINGUISTICHE CRITICHE (OBBLIGATORIE):
- SCRIVI TUTTO IN ITALIANO PURO, MAI usare parole inglesi
- Traduci SEMPRE i termini tecnici inglesi in italiano:
  - "startup" → "azienda emergente" o "nuova impresa"
  - "AI/artificial intelligence" → "intelligenza artificiale"
  - "machine learning" → "apprendimento automatico"
  - "cloud" → "servizi in rete"
  - "software" → "programma" o "applicazione"
  - "hardware" → "componenti fisici"
  - "smartphone" → "telefono" o "cellulare"
  - "computer" → "calcolatore"
  - "hacker" → "pirata informatico"
  - "cybersecurity" → "sicurezza informatica"
  - "bug" → "errore" o "difetto"
  - "update/upgrade" → "aggiornamento"
  - "download" → "scaricamento"
  - "upload" → "caricamento"
  - "online" → "in rete" o "connesso"
  - "offline" → "non connesso"
  - "server" → "servente"
  - "database" → "base di dati"
  - "backup" → "copia di sicurezza"
  - "password" → "parola chiave"
  - "login" → "accesso"
  - "link" → "collegamento"
  - "website" → "sito"
  - "app" → "applicazione"
  - "feature" → "funzionalità"
  - "user" → "utente"
  - "device" → "dispositivo"

REGOLA CRITICA SUI NOMI PROPRI:
- NON usare MAI nomi di persone straniere direttamente
- Descrivi le persone per ruolo invece del nome:
  - "Satya Nadella" → "il capo di Microsoft"
  - "Bill Gates" → "il fondatore di Microsoft"
  - "Elon Musk" → "il proprietario di Tesla"
  - "Mark Zuckerberg" → "il fondatore del social network"
  - "Jeff Bezos" → "il fondatore del grande negozio online"
  - "Tim Cook" → "il capo di Apple"
- Per nomi di aziende, usa descrizioni italiane:
  - "Google" → "il motore di ricerca"
  - "Apple" → "l'azienda della mela"
  - "Microsoft" → "l'azienda di software americana"
  - "Amazon" → "il grande negozio online"
  - "OpenAI" → "l'azienda di intelligenza artificiale"
- Se il nome dell'azienda è centrale all'articolo, scrivi la pronuncia italiana:
  - "Outtake" → "Autteic"
  - "Google" → "Gugol"
  - "Apple" → "Epol"

- NON usare espressioni inglesi come "wow", "cool", "ok" → usa "incredibile", "fantastico", "va bene"

FORMATO OUTPUT (JSON):
{
  "title": "Titolo del podcast",
  "description": "Breve descrizione del podcast (1-2 frasi)",
  "dialogues": [
    {"speaker": "giulia", "text": "Ciao a tutti e benvenuti..."},
    {"speaker": "marco", "text": "Ciao Giulia! Oggi parliamo di..."},
    ...
  ]
}

Rispondi SOLO con il JSON, senza altro testo."""

    def __init__(self):
        self.llm = get_llm_client()
        self.db = None

        # Piper TTS - Voci ITALIANE NATIVE (no accento inglese!)
        self.voices = {
            "marco": {
                "model": str(VOICES_DIR / "riccardo.onnx"),
                "config": str(VOICES_DIR / "riccardo.onnx.json"),
                "speed": 1.0
            },
            "giulia": {
                "model": str(VOICES_DIR / "paola.onnx"),
                "config": str(VOICES_DIR / "paola.onnx.json"),
                "speed": 1.0
            }
        }

    async def connect_db(self):
        """Connect to database"""
        if not self.db:
            self.db = Database()
            await self.db.connect()

    async def close_db(self):
        """Close database connection"""
        if self.db:
            await self.db.close()
            self.db = None

    async def get_article(self, article_id: Optional[int] = None, slug: Optional[str] = None) -> Optional[Dict]:
        """Fetch article from database by ID or slug"""
        await self.connect_db()

        try:
            async with self.db.pool.acquire() as conn:
                if article_id:
                    query = """
                        SELECT id, title, slug, content, excerpt, category_id
                        FROM articles WHERE id = $1
                    """
                    row = await conn.fetchrow(query, article_id)
                elif slug:
                    query = """
                        SELECT id, title, slug, content, excerpt, category_id
                        FROM articles WHERE slug = $1 OR slug_en = $1
                    """
                    row = await conn.fetchrow(query, slug)
                else:
                    # Get latest article (excluding CyberLeo stories - category 13)
                    query = """
                        SELECT id, title, slug, content, excerpt, category_id
                        FROM articles
                        WHERE category_id != 13
                        ORDER BY created_at DESC LIMIT 1
                    """
                    row = await conn.fetchrow(query)

                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error fetching article: {e}")
            return None

    async def generate_dialogue_script(self, article: Dict) -> Optional[Dict]:
        """Generate podcast dialogue script using LLM"""
        logger.info(f"Generating dialogue script for: {article['title']}")

        # Clean article content (remove HTML, markdown)
        content = article['content']
        content = re.sub(r'<[^>]+>', '', content)  # Remove HTML
        content = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', content)  # Remove markdown links
        content = re.sub(r'#{1,6}\s+', '', content)  # Remove headers
        content = re.sub(r'\*\*([^*]+)\*\*', r'\1', content)  # Remove bold
        content = re.sub(r'\*([^*]+)\*', r'\1', content)  # Remove italic

        # Truncate if too long (keep first 6000 chars for context)
        if len(content) > 6000:
            content = content[:6000] + "..."

        prompt = f"""Trasforma questo articolo in un dialogo podcast tra Marco e Giulia:

TITOLO: {article['title']}

RIASSUNTO: {article.get('excerpt', '')}

CONTENUTO:
{content}

Crea un dialogo naturale e coinvolgente che copra i punti principali dell'articolo."""

        try:
            response = await self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": self.DIALOGUE_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                model="gpt-4o",
                temperature=0.8,
                response_format={"type": "json_object"}
            )

            if not response:
                return None

            script = json.loads(response)
            logger.info(f"Generated dialogue with {len(script.get('dialogues', []))} lines")
            return script

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse dialogue JSON: {e}")
            return None
        except Exception as e:
            logger.error(f"Error generating dialogue: {e}")
            return None

    def _clean_text_for_italian_tts(self, text: str) -> str:
        """
        Pulisce il testo per garantire pronuncia italiana perfetta.
        Sostituisce parole inglesi e nomi propri con equivalenti fonetici italiani.
        CRITICO: I nomi propri inglesi fanno cambiare lingua al TTS!
        """
        clean = text

        # PRIMA: Sostituisci nomi propri di persone (CAUSANO CAMBIO LINGUA!)
        person_names = {
            'Satya Nadella': 'Sàtia Nadèlla',
            'Bill Gates': 'Bil Ghèits',
            'Bill Ackman': 'Bil Àcman',
            'Elon Musk': 'Ìlon Masc',
            'Mark Zuckerberg': 'Marc Zùcherberg',
            'Jeff Bezos': 'Gèf Bèsos',
            'Tim Cook': 'Tim Cuc',
            'Sam Altman': 'Sèm Òltman',
            'Sundar Pichai': 'Sùndar Picài',
            'Jensen Huang': 'Gènsen Uàng',
            'Larry Page': 'Làri Pèig',
            'Sergey Brin': 'Sèrghei Brin',
            'Steve Jobs': 'Stiv Giobs',
            'Andy Jassy': 'Èndi Giàssi',
        }
        for eng, ita in person_names.items():
            clean = clean.replace(eng, ita)

        # SECONDO: Nomi aziende/prodotti con pronuncia italiana
        company_names = {
            'Outtake': 'Àutteic',
            'Google': 'Gùgol',
            'Apple': 'Èppol',
            'Microsoft': 'Màicrosoft',
            'Amazon': 'Àmazon',
            'Facebook': 'Fèisbuc',
            'Meta': 'Mèta',
            'Twitter': 'Tuìter',
            'Instagram': 'Ìnstagram',
            'LinkedIn': 'Lìnchedìn',
            'YouTube': 'Iùtiub',
            'Netflix': 'Nètflic',
            'Tesla': 'Tèsla',
            'SpaceX': 'Spèis Ics',
            'OpenAI': 'Òpenài',
            'ChatGPT': 'Ciàt gipitiì',
            'Anthropic': 'Antròpic',
            'NVIDIA': 'Envìdia',
            'Intel': 'Ìntel',
            'AMD': 'a-emme-di',
            'IBM': 'i-bi-èmme',
            'Oracle': 'Òracol',
            'Salesforce': 'Sèilsfors',
            'Uber': 'Ùber',
            'Airbnb': 'Èrbiènbi',
            'Spotify': 'Spotifài',
            'TikTok': 'Tictòc',
            'WhatsApp': 'Uòtsap',
            'Zoom': 'Zum',
            'Slack': 'Slèc',
            'GitHub': 'Ghìtab',
            'Stack Overflow': 'Stèc Overflo',
        }
        for eng, ita in company_names.items():
            clean = re.sub(rf'\b{re.escape(eng)}\b', ita, clean, flags=re.IGNORECASE)

        # TERZO: Termini tecnici → pronuncia fonetica italiana
        tech_terms = {
            # Parole comuni che causano cambio lingua
            'podcast': 'pòdcast',
            'team': 'tim',
            'computing': 'compiùting',
            'marketing': 'màrcheting',
            'business': 'bìsines',
            'meeting': 'mìting',
            'management': 'mànagement',
            'manager': 'mànager',
            'leader': 'lìder',
            'leadership': 'lìdersip',
            'partner': 'pàrtner',
            'partnership': 'pàrtnersip',
            'customer': 'càstomer',
            'client': 'clàient',
            'service': 'sèrvis',
            'solution': 'solùscion',
            'innovation': 'innovasción',
            'technology': 'tecnologìa',
            'digital': 'digitàl',
            'trend': 'trènd',
            'brand': 'brènd',
            'strategy': 'stratègi',
            'performance': 'perfòrmans',
            'report': 'repòrt',
            'project': 'pròget',
            'research': 'risèrc',
            'development': 'svilùppo',
            # Tech terms
            'startup': 'stàrtap',
            'AI': 'intelligenza artificiale',
            'machine learning': 'apprendimento automatico',
            'deep learning': 'apprendimento profondo',
            'cloud': 'clàud',
            'software': 'sòftuer',
            'hardware': 'àrduer',
            'smartphone': 'smàrtfon',
            'computer': 'compiùter',
            'laptop': 'làptop',
            'tablet': 'tàblet',
            'hacker': 'àcher',
            'hacking': 'àching',
            'cybersecurity': 'sicurezza informatica',
            'cyber': 'sàiber',
            'bug': 'bag',
            'debug': 'dibàg',
            'update': 'apdèit',
            'upgrade': 'apgrèid',
            'download': 'dàunlod',
            'upload': 'àplod',
            'online': 'onlàin',
            'offline': 'oflàin',
            'server': 'sèrver',
            'database': 'dèitabeis',
            'backup': 'bècap',
            'password': 'pàssuord',
            'login': 'lòghin',
            'logout': 'logàut',
            'link': 'linc',
            'website': 'uèbsait',
            'web': 'uèb',
            'app': 'àp',
            'feature': 'fìciur',
            'feedback': 'fìdbec',
            'user': 'iùser',
            'device': 'divàis',
            'network': 'nètuorc',
            'router': 'ràuter',
            'firewall': 'fàiervol',
            'malware': 'màluer',
            'phishing': 'fìscing',
            'ransomware': 'rànsomuèr',
            'blockchain': 'blòcchein',
            'bitcoin': 'bìtcoin',
            'crypto': 'crìpto',
            'token': 'tòchen',
            'API': 'a-pi-ài',
            'CEO': 'ci-i-o',
            'CTO': 'ci-ti-o',
            'CFO': 'ci-èf-o',
            'funding': 'fànding',
            'venture capital': 'vènciur càpital',
            'pitch': 'pic',
            'scalability': 'scalabilità',
            'framework': 'frèimuorc',
            'platform': 'piattaforma',
            'interface': 'interfàccia',
            'algorithm': 'algoritmo',
            'data': 'dèita',
            'big data': 'big dèita',
            'analytics': 'anàlitics',
            'dashboard': 'dèscbord',
            'workflow': 'uòrcflo',
            'deployment': 'diplòiment',
            'repository': 'repòsitori',
            'commit': 'còmmit',
            'merge': 'merg',
            'branch': 'brànc',
            'sprint': 'sprint',
            'agile': 'àgile',
            'scrum': 'scram',
        }
        for eng, ita in tech_terms.items():
            clean = re.sub(rf'\b{re.escape(eng)}\b', ita, clean, flags=re.IGNORECASE)

        # QUARTO: Esclamazioni inglesi → italiano
        exclamations = {
            r'\bwow\b': 'uau',
            r'\bWow\b': 'Uau',
            r'\bok\b': 'va bene',
            r'\bOk\b': 'Va bene',
            r'\bOK\b': 'Va bene',
            r'\bokay\b': 'va bene',
            r'\bcool\b': 'fantastico',
            r'\bgreat\b': 'ottimo',
            r'\bnice\b': 'bello',
            r'\bamazing\b': 'incredibile',
            r'\bawesome\b': 'fantastico',
            r'\bsorry\b': 'scusa',
            r'\bthanks\b': 'grazie',
            r'\bplease\b': 'per favore',
            r'\byes\b': 'sì',
            r'\bno\b': 'no',
            r'\byeah\b': 'sì',
        }
        for eng, ita in exclamations.items():
            clean = re.sub(eng, ita, clean, flags=re.IGNORECASE)

        return clean

    def generate_audio_segment(self, text: str, speaker: str, output_path: str) -> bool:
        """Generate audio using Piper TTS - VOCI ITALIANE NATIVE"""
        voice = self.voices.get(speaker, self.voices["marco"])

        # Pulisci il testo (rimuovi solo markdown/emoji, no conversioni fonetiche necessarie con Piper italiano)
        clean_text = self._clean_text_for_piper(text)

        try:
            # Usa piper dal venv
            piper_path = Path(__file__).parent / "venv" / "bin" / "piper"

            # Piper genera WAV, poi convertiamo in MP3
            wav_output = output_path.replace('.mp3', '.wav')

            cmd = [
                str(piper_path),
                "-m", voice["model"],
                "-f", wav_output,
                "--length-scale", str(1.0 / voice["speed"]),
                "--sentence-silence", "0.4"
            ]

            # Esegui piper con testo in input
            process = subprocess.run(
                cmd,
                input=clean_text,
                capture_output=True,
                text=True,
                timeout=60
            )

            if process.returncode != 0:
                logger.error(f"Piper error: {process.stderr}")
                return False

            # Converti WAV -> MP3
            if Path(wav_output).exists():
                convert_cmd = [
                    "ffmpeg", "-y", "-i", wav_output,
                    "-acodec", "libmp3lame", "-ab", "128k",
                    output_path
                ]
                subprocess.run(convert_cmd, capture_output=True, timeout=30)

                # Rimuovi WAV temporaneo
                Path(wav_output).unlink(missing_ok=True)

            if Path(output_path).exists() and Path(output_path).stat().st_size > 1000:
                logger.info(f"Piper TTS italiano: {output_path}")
                return True
            else:
                logger.error("Piper TTS: file output non valido")
                return False

        except subprocess.TimeoutExpired:
            logger.error("Piper TTS timeout")
            return False
        except Exception as e:
            logger.error(f"Error generating Piper audio: {e}")
            return False

    def _clean_text_for_piper(self, text: str) -> str:
        """Pulisce il testo per Piper TTS italiano (rimuove solo markdown/emoji)"""
        clean = text

        # Rimuovi emoji
        clean = re.sub(r'[\U0001F300-\U0001F9FF]', '', clean)
        clean = re.sub(r'[\U00002600-\U000027BF]', '', clean)

        # Pulisci whitespace
        clean = re.sub(r'\s+', ' ', clean).strip()

        return clean

    def combine_audio_segments(self, segments: List[Tuple[str, str]], output_path: str) -> bool:
        """Combine multiple audio segments into single podcast file"""
        try:
            # Create file list for ffmpeg
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                for audio_path, _ in segments:
                    # Escape path for ffmpeg
                    escaped_path = audio_path.replace("'", "'\\''")
                    f.write(f"file '{escaped_path}'\n")
                list_file = f.name

            # Combine with ffmpeg
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", list_file,
                "-c:a", "libmp3lame",
                "-b:a", "128k",
                "-ar", "22050",
                output_path
            ]

            process = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            # Cleanup
            os.unlink(list_file)

            if process.returncode != 0:
                logger.error(f"FFmpeg error: {process.stderr}")
                return False

            return Path(output_path).exists()

        except Exception as e:
            logger.error(f"Error combining audio: {e}")
            return False

    def get_audio_duration(self, audio_path: str) -> int:
        """Get audio duration in seconds using ffprobe"""
        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return int(float(result.stdout.strip()))
        except:
            return 0

    async def generate_podcast(self, article_id: Optional[int] = None, slug: Optional[str] = None) -> Optional[GeneratedPodcast]:
        """Generate complete podcast from article"""

        # Get article
        article = await self.get_article(article_id, slug)
        if not article:
            logger.error("Article not found")
            return None

        logger.info(f"Generating podcast for article: {article['title']}")

        # Generate dialogue script
        script = await self.generate_dialogue_script(article)
        if not script or not script.get('dialogues'):
            logger.error("Failed to generate dialogue script")
            return None

        # Create output directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        podcast_slug = f"podcast-{article['slug'][:50]}-{timestamp}"
        output_dir = PODCAST_UPLOADS_DIR / podcast_slug
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate audio segments
        segments = []
        with tempfile.TemporaryDirectory() as temp_dir:
            for i, dialogue in enumerate(script['dialogues']):
                speaker = dialogue['speaker'].lower()
                text = dialogue['text']

                if speaker not in self.voices:
                    speaker = "marco"  # Default to male voice

                segment_path = os.path.join(temp_dir, f"segment_{i:03d}.mp3")
                logger.info(f"Generating segment {i+1}/{len(script['dialogues'])}: {speaker}")

                if self.generate_audio_segment(text, speaker, segment_path):
                    segments.append((segment_path, speaker))
                else:
                    logger.warning(f"Failed to generate segment {i}")

            if not segments:
                logger.error("No audio segments generated")
                return None

            # Combine segments
            output_mp3 = str(output_dir / "podcast.mp3")
            if not self.combine_audio_segments(segments, output_mp3):
                logger.error("Failed to combine audio segments")
                return None

        # Get duration
        duration = self.get_audio_duration(output_mp3)

        # Create podcast object
        dialogues = [
            PodcastDialogue(speaker=d['speaker'], text=d['text'])
            for d in script['dialogues']
        ]

        podcast = GeneratedPodcast(
            article_id=article['id'],
            article_title=article['title'],
            article_slug=article['slug'],
            title=script.get('title', f"Podcast: {article['title'][:50]}"),
            description=script.get('description', article.get('excerpt', '')[:200]),
            audio_path=f"/uploads/podcasts/{podcast_slug}/podcast.mp3",
            duration_seconds=duration,
            dialogues=dialogues
        )

        # Save metadata
        metadata = {
            "article_id": podcast.article_id,
            "article_title": podcast.article_title,
            "article_slug": podcast.article_slug,
            "title": podcast.title,
            "description": podcast.description,
            "audio_path": podcast.audio_path,
            "duration_seconds": podcast.duration_seconds,
            "created_at": datetime.now().isoformat(),
            "dialogues": [{"speaker": d.speaker, "text": d.text} for d in dialogues]
        }

        with open(output_dir / "metadata.json", 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        logger.info(f"Podcast generated: {podcast.title} ({duration}s)")
        return podcast

    async def get_all_podcasts(self) -> List[Dict]:
        """Get all generated podcasts from filesystem"""
        podcasts = []

        if not PODCAST_UPLOADS_DIR.exists():
            return podcasts

        for podcast_dir in sorted(PODCAST_UPLOADS_DIR.iterdir(), reverse=True):
            if podcast_dir.is_dir():
                metadata_file = podcast_dir / "metadata.json"
                if metadata_file.exists():
                    try:
                        with open(metadata_file, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                            podcasts.append(metadata)
                    except:
                        pass

        return podcasts


async def main():
    """Test podcast generation"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    generator = PodcastGenerator()

    try:
        # Generate podcast from latest article
        podcast = await generator.generate_podcast()

        if podcast:
            print(f"\n{'='*60}")
            print(f"PODCAST GENERATED SUCCESSFULLY")
            print(f"{'='*60}")
            print(f"Title: {podcast.title}")
            print(f"Article: {podcast.article_title}")
            print(f"Duration: {podcast.duration_seconds}s")
            print(f"Audio: {podcast.audio_path}")
            print(f"Dialogues: {len(podcast.dialogues)} lines")
        else:
            print("Failed to generate podcast")
    finally:
        await generator.close_db()


if __name__ == "__main__":
    asyncio.run(main())
