"""
Audio Handler Module
Generates natural Italian female voice narration for CyberLeo stories

TTS Priority:
0. Voxtral TTS (Mistral AI) - Alta qualità, bassa latenza, voice cloning
1. Piper TTS (LOCAL) - Italiano perfetto, nessuna quota, veloce
2. ElevenLabs - Alta qualità ma con quota limitata
3. OpenAI TTS - Fallback se gli altri falliscono

Configurazione:
- MISTRAL_API_KEY o HF_TOKEN per Voxtral
- ELEVENLABS_API_KEY per ElevenLabs
- Piper TTS locale sempre disponibile
"""
import asyncio
import aiohttp
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, List
from openai import AsyncOpenAI
from config import config

logger = logging.getLogger(__name__)

# Voxtral TTS (Mistral AI - PRIORITÀ 0)
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
HUGGINGFACE_TOKEN = os.getenv("HF_TOKEN", os.getenv("HUGGINGFACE_TOKEN", ""))
VOXTRAL_AVAILABLE = bool(MISTRAL_API_KEY or HUGGINGFACE_TOKEN)

# Piper TTS (LOCAL - PRIORITÀ 1)
PIPER_MODEL_PATH = Path("/home/sysadmin/article-generator/models/piper/it_IT-paola-medium.onnx")
PIPER_AVAILABLE = PIPER_MODEL_PATH.exists()

# ElevenLabs API (PRIORITÀ 2)
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = "EXAVITQu4vr4xnSDxMaL"  # Sara - warm Italian female voice

# Voice sample per Voxtral voice cloning
VOICE_SAMPLES_DIR = Path("/home/sysadmin/article-generator/voice_samples")
LEO_VOICE_SAMPLE = VOICE_SAMPLES_DIR / "leo_voice_sample.wav"


class AudioHandler:
    """Generates audio narration for CyberLeo stories"""

    # OpenAI TTS voice (fallback)
    OPENAI_VOICE = "shimmer"

    def __init__(self, prefer_voxtral: bool = True):
        """
        Inizializza AudioHandler.

        Args:
            prefer_voxtral: Se True, usa Voxtral come priorità massima
        """
        self.client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
        self.session: Optional[aiohttp.ClientSession] = None
        self.prefer_voxtral = prefer_voxtral
        self._voxtral_tts = None

        # Log TTS availability
        if VOXTRAL_AVAILABLE and prefer_voxtral:
            logger.info("🎤 Voxtral TTS (Mistral AI) disponibile - PRIORITÀ 0")
        if PIPER_AVAILABLE:
            logger.info("🎤 Piper TTS (italiano locale) disponibile - PRIORITÀ 1")
        if not PIPER_AVAILABLE and not VOXTRAL_AVAILABLE:
            logger.warning("⚠️ TTS locali non disponibili, usando cloud")

    def _get_voxtral_tts(self):
        """Lazy loading del modulo Voxtral TTS"""
        if self._voxtral_tts is None and VOXTRAL_AVAILABLE:
            try:
                from voxtral_tts import VoxtralTTS, VoxtralConfig, LeoVoiceManager
                config = VoxtralConfig(speed=0.9, add_pauses=True)
                self._voxtral_tts = VoxtralTTS(config)
                self._leo_voice = LeoVoiceManager.get_leo_voice_sample()
            except ImportError as e:
                logger.warning(f"Voxtral TTS non importabile: {e}")
                self._voxtral_tts = False
        return self._voxtral_tts if self._voxtral_tts else None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def generate_story_audio(self, story_slug: str, pages: List[str]) -> List[dict]:
        """
        Generate Italian audio narration for each page of a story.
        Uses ElevenLabs for high-quality Italian voice if available,
        otherwise falls back to OpenAI TTS.
        """
        # Create audio directory for this story
        audio_dir = config.CYBERLEO_UPLOADS_DIR / story_slug
        audio_dir.mkdir(parents=True, exist_ok=True)

        generated_audio = []

        # Ensure we have a session for ElevenLabs
        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            for i, page_content in enumerate(pages, 1):
                if not page_content or len(page_content.strip()) < 10:
                    continue

                audio_path = audio_dir / f"audio_{i}.mp3"

                logger.info(f"Generating Italian audio for page {i} of {story_slug}")

                success = await self._generate_page_audio(page_content, audio_path)

                if success:
                    relative_path = f"/uploads/stories/{story_slug}/audio_{i}.mp3"
                    generated_audio.append({
                        'page_number': i,
                        'path': relative_path
                    })
                    logger.info(f"Audio {i} generated: {relative_path}")
                else:
                    logger.warning(f"Failed to generate audio for page {i}")

        finally:
            # Clean up session
            if self.session:
                await self.session.close()
                self.session = None

        return generated_audio

    async def _generate_page_audio(self, text: str, save_path: Path) -> bool:
        """
        Generate audio for a single page.

        Priority order:
        0. Voxtral TTS (Mistral AI) - Alta qualità, bassa latenza
        1. Piper TTS (LOCAL) - Italiano perfetto, gratuito, veloce
        2. ElevenLabs - Alta qualità cloud (se quota disponibile)
        3. OpenAI TTS - Fallback finale
        """
        # Clean the text for better narration
        clean_text = self._clean_text_for_narration(text)

        if len(clean_text) < 10:
            logger.warning("Text too short for audio generation")
            return False

        # PRIORITÀ 0: Voxtral TTS (Mistral AI, alta qualità)
        if self.prefer_voxtral and VOXTRAL_AVAILABLE:
            voxtral = self._get_voxtral_tts()
            if voxtral:
                success = await self._generate_with_voxtral(clean_text, save_path)
                if success:
                    return True
                logger.warning("Voxtral TTS fallito, provo Piper...")

        # PRIORITÀ 1: Piper TTS (locale, italiano perfetto)
        if PIPER_AVAILABLE:
            success = await self._generate_with_piper(clean_text, save_path)
            if success:
                return True
            logger.warning("Piper TTS fallito, provo ElevenLabs...")

        # PRIORITÀ 2: ElevenLabs (cloud, alta qualità)
        if ELEVENLABS_API_KEY:
            success = await self._generate_with_elevenlabs(clean_text, save_path)
            if success:
                return True
            logger.warning("ElevenLabs fallito, provo OpenAI TTS...")

        # PRIORITÀ 3: OpenAI TTS (fallback finale)
        return await self._generate_with_openai(clean_text, save_path)

    async def _generate_with_voxtral(self, text: str, save_path: Path) -> bool:
        """
        Generate audio using Voxtral TTS (Mistral AI).
        Alta qualità, bassa latenza (90ms TTFA), voice cloning supportato.
        """
        try:
            voxtral = self._get_voxtral_tts()
            if not voxtral:
                return False

            # Usa voice sample di Leo se disponibile
            voice_sample = getattr(self, '_leo_voice', None)

            # Voxtral ha già il proprio text cleaning, ma passiamo comunque il testo
            success = await voxtral.synthesize(text, save_path, voice_sample)

            if success and save_path.exists() and save_path.stat().st_size > 1000:
                file_size = save_path.stat().st_size
                logger.info(
                    f"🎤 Voxtral TTS (Mistral AI): {save_path} ({file_size} bytes)"
                )
                return True
            else:
                return False

        except Exception as e:
            logger.error(f"Errore Voxtral TTS: {e}")
            return False

    async def _generate_with_piper(self, text: str, save_path: Path) -> bool:
        """
        Generate audio using Piper TTS (LOCAL italiano perfetto).
        Nessuna quota, nessun costo, italiano nativo.
        """
        try:
            # Piper genera WAV, poi convertiamo in MP3
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_wav:
                tmp_wav_path = tmp_wav.name

            # Esegui Piper (sincrono, ma veloce)
            process = await asyncio.create_subprocess_exec(
                'piper',
                '--model', str(PIPER_MODEL_PATH),
                '--output_file', tmp_wav_path,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate(input=text.encode('utf-8'))

            if process.returncode != 0:
                logger.error(f"Piper TTS errore: {stderr.decode()}")
                return False

            # Converti WAV -> MP3 usando ffmpeg
            mp3_process = await asyncio.create_subprocess_exec(
                'ffmpeg', '-y', '-i', tmp_wav_path,
                '-acodec', 'libmp3lame', '-ab', '128k',
                str(save_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await mp3_process.communicate()

            # Cleanup WAV temporaneo
            if os.path.exists(tmp_wav_path):
                os.unlink(tmp_wav_path)

            if save_path.exists() and save_path.stat().st_size > 1000:
                file_size = save_path.stat().st_size
                logger.info(f"🎤 Piper TTS (italiano locale): {save_path} ({file_size} bytes)")
                return True
            else:
                logger.error("Piper TTS: file output non valido")
                return False

        except Exception as e:
            logger.error(f"Errore Piper TTS: {e}")
            return False

    async def _generate_with_elevenlabs(self, text: str, save_path: Path) -> bool:
        """Generate audio using ElevenLabs (high-quality Italian voice)"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()

            url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": ELEVENLABS_API_KEY
            }
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75,
                    "style": 0.4,  # More expressive for children's stories
                    "use_speaker_boost": True
                }
            }

            async with self.session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    content = await response.read()
                    with open(save_path, 'wb') as f:
                        f.write(content)
                    file_size = save_path.stat().st_size
                    logger.info(f"ElevenLabs audio saved to {save_path} ({file_size} bytes)")
                    return file_size > 1000
                else:
                    error_text = await response.text()
                    logger.error(f"ElevenLabs error {response.status}: {error_text}")
                    return False

        except Exception as e:
            logger.error(f"Error with ElevenLabs: {e}")
            return False

    async def _generate_with_openai(self, text: str, save_path: Path) -> bool:
        """Generate audio using OpenAI TTS with Italian optimization"""
        try:
            # IMPORTANTE: OpenAI TTS auto-rileva la lingua dal testo
            # Il testo è già stato pulito con nomi fonetici italiani
            italian_text = text

            # Generate speech using OpenAI TTS HD (better quality for languages)
            # Nota: 'shimmer' ha una pronuncia italiana migliore di 'nova'
            response = await self.client.audio.speech.create(
                model="tts-1-hd",  # HD quality for better multilingual support
                voice="shimmer",  # Migliore per italiano (femminile, chiara)
                input=italian_text,
                speed=0.9  # Velocità naturale per storytelling bambini
            )

            # Save the audio file
            with open(save_path, 'wb') as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)

            file_size = save_path.stat().st_size
            logger.info(f"OpenAI TTS audio saved to {save_path} ({file_size} bytes)")

            return file_size > 1000

        except Exception as e:
            logger.error(f"Error generating OpenAI audio: {e}")
            return False

    def _clean_text_for_narration(self, text: str) -> str:
        """
        Clean and prepare Italian text for natural narration.
        Optimized for Italian pronunciation.
        IMPORTANTE: Garantisce che il testo sia completamente in italiano
        per evitare che OpenAI TTS alterni tra italiano e inglese.
        """
        import re

        # Remove markdown formatting
        clean = text
        clean = re.sub(r'#{1,6}\s*', '', clean)  # Remove headers
        clean = re.sub(r'\*\*(.+?)\*\*', r'\1', clean)  # Remove bold
        clean = re.sub(r'\*(.+?)\*', r'\1', clean)  # Remove italic
        clean = re.sub(r'`(.+?)`', r'\1', clean)  # Remove code
        clean = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', clean)  # Remove links
        clean = re.sub(r'---+', '', clean)  # Remove horizontal rules

        # IMPORTANTE: Sostituisci NOMI PERSONAGGI con versioni fonetiche italiane
        # Questo è CRITICO per evitare che OpenAI TTS passi all'inglese
        # I nomi inglesi sono la causa principale del cambio di pronuncia
        character_names_phonetic = {
            # Nomi personaggi -> pronuncia fonetica italiana
            'CyberLeo': 'Sàiberlio',
            'Cyberleo': 'Sàiberlio',
            'cyberleo': 'Sàiberlio',
            'Bitty': 'Bitti',
            'bitty': 'Bitti',
            'Spammy': 'Spammi',
            'spammy': 'Spammi',
            'Firewall Fred': 'Fred il Guardiano',
            'firewall fred': 'Fred il Guardiano',
            'Firewall': 'Fàiervol',
            'firewall': 'fàiervol',
            'Password Penny': 'Penni la Fatina',
            'password penny': 'Penni la Fatina',
            'Penny': 'Penni',
            'penny': 'Penni',
            'Cloud Clara': 'Clara la Nuvola',
            'cloud clara': 'Clara la Nuvola',
            'Virus Vic': 'Vic il Vermetto',
            'virus vic': 'Vic il Vermetto',
            'Hacker Hugo': 'Ugo il Furbo',
            'hacker hugo': 'Ugo il Furbo',
            'Hugo': 'Ugo',
            'hugo': 'Ugo',
        }
        for eng_name, ita_name in character_names_phonetic.items():
            clean = clean.replace(eng_name, ita_name)

        # Sostituisci parole inglesi comuni con equivalenti italiani
        # Questo previene che OpenAI TTS passi all'inglese
        english_to_italian = {
            # Termini tech comuni nelle storie - usa pronuncia italiana
            'password': 'passvord',
            'backup': 'bècap',
            'download': 'scaricamento',
            'upload': 'caricamento',
            'email': 'imeil',
            'online': 'onlàin',
            'offline': 'oflàin',
            'computer': 'compiùter',
            'tablet': 'tàblet',
            'smartphone': 'telefono',
            'click': 'clic',
            'link': 'collegamento',
            'web': 'ueb',
            'internet': 'internet',
            'virus': 'virus',
            'hacker': 'àcher',
            'cloud': 'clàud',
            'WiFi': 'uài-fài',
            'wifi': 'uài-fài',
            'Wi-Fi': 'uài-fài',
            # Onomatopee e interiezioni inglesi
            'wow': 'uau',
            'yeah': 'sì',
            'yes': 'sì',
            'ok': 'va bene',
            'okay': 'va bene',
            'cool': 'fantastico',
            'great': 'fantastico',
            'amazing': 'incredibile',
            'awesome': 'fantastico',
            'yay': 'evviva',
            'oops': 'ops',
            'uh oh': 'oh oh',
        }
        for eng, ita in english_to_italian.items():
            # Case-insensitive replacement
            clean = re.sub(rf'\b{eng}\b', ita, clean, flags=re.IGNORECASE)

        # Replace onomatopoeia with Italian equivalents for better pronunciation
        onomatopoeia_map = {
            'SWISH!': 'Svuuush!',
            'ZAP!': 'Zap!',
            'DING!': 'Din don!',
            'WHOOSH!': 'Fruuush!',
            'POP!': 'Pop!',
            'CLICK!': 'Clic!',
            'BEEP!': 'Bip!',
            'SPLASH!': 'Splash!',
            'BOOM!': 'Bum!',
            'CRASH!': 'Crash!',
            'BUZZ!': 'Bzzz!',
            'BZZZ!': 'Bzzz!',
            'YAY!': 'Evviva!',
        }
        for eng, ita in onomatopoeia_map.items():
            clean = clean.replace(eng, ita)
            clean = clean.replace(eng.lower(), ita.lower())

        # Replace emoji with Italian words/pauses for natural reading
        emoji_replacements = {
            '🦁': '',  # Just remove, context is clear
            '✨': '',
            '🌟': '',
            '💫': '',
            '⭐': '',
            '🎉': 'Evviva!',
            '💪': '',
            '😊': '',
            '🎯': 'Ricorda bene:',
            '💡': '',
            '🔐': '',
            '🛡️': '',
            '❤️': '',
            '👨‍👩‍👧‍👦': '',
            '🏠': '',
            '💻': '',
            '📱': '',
            '🎮': '',
            '🌈': '',
            '🗺️': '',
            '👀': '',
            '🐛': '',
            '🐦': '',
            '🐻': '',
        }

        for emoji, replacement in emoji_replacements.items():
            clean = clean.replace(emoji, replacement)

        # Remove any remaining emojis
        clean = re.sub(r'[\U0001F300-\U0001F9FF]', '', clean)
        clean = re.sub(r'[\U00002600-\U000027BF]', '', clean)

        # Clean up quotation marks for natural speech
        clean = re.sub(r'["""]', '"', clean)
        clean = re.sub(r"[''']", "'", clean)

        # Remove character name prefixes from dialogue (e.g., "CyberLeo:" -> just the text)
        clean = re.sub(r'\b(CyberLeo|Bitty|Spammy|Fred|Penny|Clara|Hugo|Vic):\s*', '', clean, flags=re.IGNORECASE)

        # Clean up whitespace
        clean = re.sub(r'\n+', '. ', clean)  # Newlines become sentence breaks
        clean = re.sub(r'\s+', ' ', clean)  # Multiple spaces to single
        clean = re.sub(r'\.+', '.', clean)  # Multiple periods to single
        clean = re.sub(r'\.\s*\.', '.', clean)  # Remove double periods
        clean = clean.strip()

        # Ensure proper spacing after punctuation
        clean = re.sub(r'([.!?])([A-Z])', r'\1 \2', clean)

        # Limit length (TTS has char limits)
        if len(clean) > 4000:
            clean = clean[:4000] + '.'

        return clean

    async def generate_single_audio(
        self,
        slug: str,
        page_number: int,
        text: str
    ) -> Optional[str]:
        """
        Generate a single audio file for a specific page.
        Used by StoryValidator to regenerate missing audio.

        Args:
            slug: Story slug
            page_number: Page number
            text: Text content to convert to speech

        Returns:
            Relative path to generated audio file, or None if failed
        """
        # Create audio directory for this story
        audio_dir = config.CYBERLEO_UPLOADS_DIR / slug
        audio_dir.mkdir(parents=True, exist_ok=True)

        audio_path = audio_dir / f"audio_{page_number}.mp3"

        # Ensure we have a session for ElevenLabs
        session_created = False
        if not self.session:
            self.session = aiohttp.ClientSession()
            session_created = True

        try:
            logger.info(f"🎤 Generating audio for page {page_number} of {slug}")
            success = await self._generate_page_audio(text, audio_path)

            if success:
                relative_path = f"/uploads/stories/{slug}/audio_{page_number}.mp3"
                logger.info(f"✅ Audio generated: {relative_path}")
                return relative_path
            else:
                logger.error(f"❌ Failed to generate audio for page {page_number}")
                return None

        except Exception as e:
            logger.error(f"❌ Error generating audio: {e}")
            return None

        finally:
            if session_created and self.session:
                await self.session.close()
                self.session = None


async def main():
    """Test the audio handler with Italian text"""
    logging.basicConfig(level=logging.INFO)

    handler = AudioHandler()

    test_text = """
    Ciao piccoli amici! Sono CyberLeo, il leoncino digitale!
    Oggi vi racconterò una storia molto speciale sulla sicurezza online.
    Nella Città Digitale, dove le strade brillano di mille colori,
    viveva un coraggioso leoncino con una criniera fatta di fibre ottiche.
    Siete pronti per questa avventura? Andiamo insieme!
    """

    print("\n🎤 Test Generazione Audio Italiano")
    print("=" * 50)
    print(f"ElevenLabs API: {'Configurato' if ELEVENLABS_API_KEY else 'Non configurato (usando OpenAI)'}")
    print("=" * 50)

    test_path = Path("/tmp/test_cyberleo_italiano.mp3")

    # Initialize session for ElevenLabs
    handler.session = aiohttp.ClientSession()

    try:
        success = await handler._generate_page_audio(test_text, test_path)

        if success:
            print(f"✅ Audio generato: {test_path}")
            print(f"📁 Dimensione: {test_path.stat().st_size / 1024:.1f} KB")
            print("\nRiproduci il file per verificare la pronuncia italiana!")
        else:
            print("❌ Errore nella generazione audio")
    finally:
        if handler.session:
            await handler.session.close()


if __name__ == "__main__":
    asyncio.run(main())
