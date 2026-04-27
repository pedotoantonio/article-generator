"""
Voxtral TTS Module for CyberLeo Stories
========================================

Integrazione con Mistral AI Voxtral TTS per generare audio di alta qualità
in italiano per le storie di CyberLeo.

Caratteristiche:
- Voce naturale e espressiva in italiano
- Bassa latenza (90ms TTFA)
- Voice cloning opzionale con campione audio
- Ottimizzato per contenuti per bambini

Stack:
- Mistral AI Voxtral API (primario)
- Hugging Face Inference API (fallback)
- Conversione audio locale con ffmpeg

Autore: Article Generator Team
Data: Marzo 2026
"""

import asyncio
import aiohttp
import base64
import logging
import os
import tempfile
import json
import wave
import io
from pathlib import Path
from typing import Optional, Dict, Any, Union
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Configurazione API
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
HUGGINGFACE_TOKEN = os.getenv("HF_TOKEN", os.getenv("HUGGINGFACE_TOKEN", ""))
VOXTRAL_AVAILABLE = bool(MISTRAL_API_KEY or HUGGINGFACE_TOKEN)

# Modelli TTS disponibili
VOXTRAL_MODEL = "mistral-voxtral-tts-v1"  # Mistral AI API (quando disponibile)
# Modelli HuggingFace alternativi per italiano (in ordine di priorita)
HF_TTS_MODELS = [
    "facebook/mms-tts-ita",           # MMS TTS italiano - funzionante
    "espnet/kan-bayashi_ljspeech_vits",  # VITS fallback
]
VOXTRAL_HF_MODEL = HF_TTS_MODELS[0]  # Modello predefinito

# Directory per voice samples
VOICE_SAMPLES_DIR = Path("/home/sysadmin/article-generator/voice_samples")


@dataclass
class VoxtralConfig:
    """Configurazione per Voxtral TTS"""

    # Parametri voce
    speed: float = 0.9  # Velocità (0.5-2.0), 0.9 per bambini
    pitch: float = 1.0  # Tono (0.5-2.0)

    # Parametri audio output
    sample_rate: int = 24000  # Hz
    audio_format: str = "mp3"  # mp3, wav, pcm

    # Voice cloning
    voice_sample_path: Optional[str] = None  # Path a campione audio

    # Ottimizzazioni per bambini
    add_pauses: bool = True  # Aggiunge pause naturali
    expressive: bool = True  # Voce più espressiva

    # Lingua
    language: str = "it"  # Italiano


class VoxtralTTS:
    """
    Client per Voxtral TTS di Mistral AI

    Priorità:
    1. Mistral AI API (se MISTRAL_API_KEY configurata)
    2. Hugging Face Inference API (se HF_TOKEN configurato)
    """

    MISTRAL_API_URL = "https://api.mistral.ai/v1/audio/speech"
    # URL HuggingFace Inference API
    HF_API_URL = f"https://api-inference.huggingface.co/models/{VOXTRAL_HF_MODEL}"
    HF_ROUTER_URL = f"https://router.huggingface.co/hf-inference/models/{VOXTRAL_HF_MODEL}"

    def __init__(self, config: Optional[VoxtralConfig] = None):
        self.config = config or VoxtralConfig()
        self.session: Optional[aiohttp.ClientSession] = None
        self._voice_sample_cache: Optional[bytes] = None

        # Log disponibilità
        if MISTRAL_API_KEY:
            logger.info("Voxtral TTS: Mistral AI API disponibile")
        elif HUGGINGFACE_TOKEN:
            logger.info("Voxtral TTS: Hugging Face API disponibile")
        else:
            logger.warning("Voxtral TTS: Nessuna API configurata!")

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def ensure_session(self):
        """Assicura che la sessione HTTP sia attiva"""
        if not self.session:
            self.session = aiohttp.ClientSession()

    async def close(self):
        """Chiude la sessione HTTP"""
        if self.session:
            await self.session.close()
            self.session = None

    async def synthesize(
        self,
        text: str,
        output_path: Path,
        voice_sample: Optional[Union[str, bytes, Path]] = None
    ) -> bool:
        """
        Sintetizza testo in audio usando Voxtral.

        Args:
            text: Testo da sintetizzare (italiano)
            output_path: Path dove salvare l'audio MP3
            voice_sample: Campione voce per cloning (opzionale)

        Returns:
            True se successo, False altrimenti
        """
        await self.ensure_session()

        # Prepara il testo per la sintesi
        clean_text = self._prepare_text_for_synthesis(text)

        if len(clean_text) < 5:
            logger.warning("Testo troppo corto per sintesi")
            return False

        # Prova Mistral AI API
        if MISTRAL_API_KEY:
            success = await self._synthesize_mistral(
                clean_text, output_path, voice_sample
            )
            if success:
                return True
            logger.warning("Mistral API fallito, provo Hugging Face...")

        # Prova Hugging Face
        if HUGGINGFACE_TOKEN:
            success = await self._synthesize_huggingface(
                clean_text, output_path, voice_sample
            )
            if success:
                return True
            logger.warning("Hugging Face API fallito")

        logger.error("Tutte le API Voxtral hanno fallito")
        return False

    async def _synthesize_mistral(
        self,
        text: str,
        output_path: Path,
        voice_sample: Optional[Union[str, bytes, Path]] = None
    ) -> bool:
        """Sintetizza usando Mistral AI API"""
        try:
            headers = {
                "Authorization": f"Bearer {MISTRAL_API_KEY}",
                "Content-Type": "application/json"
            }

            payload = {
                "model": VOXTRAL_MODEL,
                "input": text,
                "voice": "leo-italian-expressive",  # Voce italiana espressiva
                "response_format": "mp3",
                "speed": self.config.speed
            }

            # Aggiungi voice sample per cloning se fornito
            if voice_sample:
                voice_data = await self._load_voice_sample(voice_sample)
                if voice_data:
                    payload["voice_sample"] = base64.b64encode(voice_data).decode()

            async with self.session.post(
                self.MISTRAL_API_URL,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120)
            ) as response:

                if response.status == 200:
                    audio_data = await response.read()

                    # Salva l'audio
                    with open(output_path, 'wb') as f:
                        f.write(audio_data)

                    file_size = output_path.stat().st_size
                    if file_size > 1000:
                        logger.info(
                            f"Voxtral (Mistral): Audio generato "
                            f"({file_size/1024:.1f} KB)"
                        )
                        return True
                    else:
                        logger.error("File audio troppo piccolo")
                        return False

                else:
                    error_text = await response.text()
                    logger.error(
                        f"Mistral API errore {response.status}: {error_text}"
                    )
                    return False

        except asyncio.TimeoutError:
            logger.error("Mistral API timeout")
            return False
        except Exception as e:
            logger.error(f"Errore Mistral API: {e}")
            return False

    async def _synthesize_huggingface(
        self,
        text: str,
        output_path: Path,
        voice_sample: Optional[Union[str, bytes, Path]] = None
    ) -> bool:
        """Sintetizza usando Hugging Face Inference API"""
        # Prova entrambi gli URL (router e api-inference)
        urls_to_try = [self.HF_ROUTER_URL, self.HF_API_URL]
        last_error = None

        for api_url in urls_to_try:
            try:
                headers = {
                    "Authorization": f"Bearer {HUGGINGFACE_TOKEN}",
                    "Content-Type": "application/json"
                }

                # Payload semplificato per MMS-TTS
                payload = {"inputs": text}

                async with self.session.post(
                    api_url,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=120)
                ) as response:

                    if response.status == 200:
                        content_type = response.headers.get('Content-Type', '')

                        if 'audio' in content_type:
                            audio_data = await response.read()

                            # HuggingFace restituisce FLAC, convertiamo in MP3
                            if 'flac' in content_type or 'wav' in content_type:
                                audio_data = await self._convert_audio_to_mp3(
                                    audio_data, output_path
                                )
                                if not audio_data:
                                    continue  # Prova prossimo URL

                            with open(output_path, 'wb') as f:
                                f.write(audio_data)

                            file_size = output_path.stat().st_size
                            if file_size > 1000:
                                logger.info(
                                    f"HuggingFace TTS: Audio generato "
                                    f"({file_size/1024:.1f} KB)"
                                )
                                return True

                        else:
                            # Potrebbe essere JSON con audio base64
                            try:
                                result = await response.json()
                                if isinstance(result, dict) and 'audio' in result:
                                    audio_data = base64.b64decode(result['audio'])
                                    with open(output_path, 'wb') as f:
                                        f.write(audio_data)
                                    return True
                            except:
                                pass
                            continue  # Prova prossimo URL

                    elif response.status == 503:
                        # Modello in caricamento
                        try:
                            result = await response.json()
                            wait_time = result.get('estimated_time', 30)
                            logger.info(
                                f"Modello HF in caricamento, attendo {wait_time}s..."
                            )
                            await asyncio.sleep(min(wait_time, 60))
                            # Riprova stesso URL
                            return await self._synthesize_huggingface(
                                text, output_path, voice_sample
                            )
                        except:
                            continue

                    else:
                        error_text = await response.text()
                        last_error = f"HF errore {response.status}: {error_text[:100]}"
                        continue  # Prova prossimo URL

            except asyncio.TimeoutError:
                last_error = "HuggingFace API timeout"
                continue
            except Exception as e:
                last_error = str(e)
                continue

        # Tutti gli URL hanno fallito
        if last_error:
            logger.error(f"HuggingFace API fallito: {last_error}")
        return False

    async def _convert_audio_to_mp3(
        self,
        audio_data: bytes,
        output_path: Path
    ) -> Optional[bytes]:
        """Converte audio (FLAC/WAV) in MP3 usando ffmpeg"""
        try:
            with tempfile.NamedTemporaryFile(
                suffix='.audio', delete=False
            ) as tmp_in:
                tmp_in.write(audio_data)
                tmp_in_path = tmp_in.name

            process = await asyncio.create_subprocess_exec(
                'ffmpeg', '-y', '-i', tmp_in_path,
                '-acodec', 'libmp3lame', '-ab', '128k',
                '-ar', '24000',
                str(output_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()

            # Cleanup
            if os.path.exists(tmp_in_path):
                os.unlink(tmp_in_path)

            if output_path.exists():
                with open(output_path, 'rb') as f:
                    return f.read()

            return None

        except Exception as e:
            logger.error(f"Errore conversione audio->MP3: {e}")
            return None

    async def _load_voice_sample(
        self,
        voice_sample: Union[str, bytes, Path]
    ) -> Optional[bytes]:
        """Carica un campione voce per voice cloning"""
        try:
            if isinstance(voice_sample, bytes):
                return voice_sample

            path = Path(voice_sample)
            if path.exists():
                with open(path, 'rb') as f:
                    return f.read()

            # Prova nella directory voice_samples
            sample_path = VOICE_SAMPLES_DIR / path.name
            if sample_path.exists():
                with open(sample_path, 'rb') as f:
                    return f.read()

            logger.warning(f"Voice sample non trovato: {voice_sample}")
            return None

        except Exception as e:
            logger.error(f"Errore caricamento voice sample: {e}")
            return None

    def _prepare_text_for_synthesis(self, text: str) -> str:
        """
        Prepara il testo per la sintesi vocale ottimizzata per bambini.

        Ottimizzazioni:
        - Rimuove markdown
        - Converte emoji in pause/parole
        - Normalizza punteggiatura
        - Aggiunge pause naturali
        - Adatta nomi personaggi per pronuncia italiana
        """
        import re

        clean = text

        # Rimuovi markdown
        clean = re.sub(r'#{1,6}\s*', '', clean)
        clean = re.sub(r'\*\*(.+?)\*\*', r'\1', clean)
        clean = re.sub(r'\*(.+?)\*', r'\1', clean)
        clean = re.sub(r'`(.+?)`', r'\1', clean)
        clean = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', clean)
        clean = re.sub(r'---+', '', clean)

        # Nomi personaggi con pronuncia italiana
        character_phonetic = {
            'CyberLeo': 'Saiberlio',
            'Cyberleo': 'Saiberlio',
            'cyberleo': 'Saiberlio',
            'Bitty': 'Bitti',
            'Spammy': 'Spammi',
            'Firewall Fred': 'Fred il Guardiano',
            'Firewall': 'Faiervol',
            'Password Penny': 'Penni la Fatina',
            'Penny': 'Penni',
            'Cloud Clara': 'Clara la Nuvola',
            'Virus Vic': 'Vic il Vermetto',
            'Hacker Hugo': 'Ugo il Furbo',
            'Hugo': 'Ugo',
        }
        for eng, ita in character_phonetic.items():
            clean = clean.replace(eng, ita)

        # Parole inglesi comuni -> italiano
        english_to_italian = {
            'password': 'passvord',
            'download': 'scaricamento',
            'upload': 'caricamento',
            'email': 'imeil',
            'online': 'onlain',
            'computer': 'compiuter',
            'click': 'clic',
            'link': 'collegamento',
            'WiFi': 'uaifai',
            'wifi': 'uaifai',
            'ok': 'va bene',
            'cool': 'fantastico',
        }
        for eng, ita in english_to_italian.items():
            clean = re.sub(
                rf'\b{eng}\b', ita, clean, flags=re.IGNORECASE
            )

        # Onomatopee
        onomatopoeia = {
            'SWISH!': 'Svuush!',
            'ZAP!': 'Zap!',
            'DING!': 'Din don!',
            'WHOOSH!': 'Fruush!',
            'CLICK!': 'Clic!',
            'BEEP!': 'Bip!',
            'YAY!': 'Evviva!',
        }
        for eng, ita in onomatopoeia.items():
            clean = clean.replace(eng, ita)
            clean = clean.replace(eng.lower(), ita.lower())

        # Emoji -> pause o parole
        emoji_map = {
            '🦁': '',
            '✨': '',
            '🌟': '',
            '💫': '',
            '🎉': 'Evviva!',
            '💪': '',
            '🎯': 'Ricorda bene:',
        }
        for emoji, replacement in emoji_map.items():
            clean = clean.replace(emoji, replacement)

        # Rimuovi emoji rimanenti
        clean = re.sub(r'[\U0001F300-\U0001F9FF]', '', clean)
        clean = re.sub(r'[\U00002600-\U000027BF]', '', clean)

        # Pulisci dialoghi
        clean = re.sub(
            r'\b(CyberLeo|Bitty|Spammy|Fred|Penny|Clara|Hugo|Vic):\s*',
            '', clean, flags=re.IGNORECASE
        )

        # Aggiungi pause naturali se configurato
        if self.config.add_pauses:
            # Pause più lunghe dopo punti esclamativi/interrogativi
            clean = re.sub(r'([!?])', r'\1 ', clean)
            # Breve pausa dopo virgole
            clean = re.sub(r',', ', ', clean)

        # Normalizza whitespace
        clean = re.sub(r'\n+', '. ', clean)
        clean = re.sub(r'\s+', ' ', clean)
        clean = re.sub(r'\.+', '.', clean)
        clean = clean.strip()

        # Assicura spazio dopo punteggiatura
        clean = re.sub(r'([.!?])([A-Z])', r'\1 \2', clean)

        # Limita lunghezza
        max_length = 4000
        if len(clean) > max_length:
            # Tronca a una frase completa
            clean = clean[:max_length]
            last_period = clean.rfind('.')
            if last_period > max_length * 0.8:
                clean = clean[:last_period + 1]

        return clean

    async def generate_story_audio(
        self,
        story_slug: str,
        pages: list,
        output_dir: Path,
        voice_sample: Optional[str] = None
    ) -> list:
        """
        Genera audio per tutte le pagine di una storia.

        Args:
            story_slug: Slug della storia
            pages: Lista di testi delle pagine
            output_dir: Directory output
            voice_sample: Path opzionale a campione voce

        Returns:
            Lista di dict con info audio generati
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        generated = []

        await self.ensure_session()

        try:
            for i, page_text in enumerate(pages, 1):
                if not page_text or len(page_text.strip()) < 10:
                    continue

                audio_path = output_dir / f"audio_{i}.mp3"

                logger.info(
                    f"Voxtral: Generazione audio pagina {i}/{len(pages)}..."
                )

                success = await self.synthesize(
                    page_text, audio_path, voice_sample
                )

                if success:
                    relative_path = f"/uploads/stories/{story_slug}/audio_{i}.mp3"
                    generated.append({
                        'page_number': i,
                        'path': relative_path,
                        'engine': 'voxtral'
                    })
                    logger.info(f"Audio {i} generato: {relative_path}")
                else:
                    logger.warning(f"Fallito audio pagina {i}")

        finally:
            await self.close()

        return generated


# Voice Sample Manager per CyberLeo
class LeoVoiceManager:
    """
    Gestisce il campione voce per il personaggio Leo.

    Usa un campione audio di riferimento (<5 secondi) per
    mantenere una voce consistente in tutte le storie.
    """

    DEFAULT_SAMPLE = VOICE_SAMPLES_DIR / "leo_voice_sample.wav"

    @classmethod
    def get_leo_voice_sample(cls) -> Optional[Path]:
        """Restituisce il path al campione voce di Leo se esiste"""
        if cls.DEFAULT_SAMPLE.exists():
            return cls.DEFAULT_SAMPLE
        return None

    @classmethod
    async def create_leo_voice_sample(
        cls,
        text: str = "Ciao piccoli amici! Sono CyberLeo, il leoncino digitale!",
        tts_engine: str = "piper"
    ) -> Optional[Path]:
        """
        Crea un campione voce di riferimento per Leo.

        Usa Piper TTS per generare un campione di alta qualità
        che verrà poi usato per voice cloning con Voxtral.
        """
        VOICE_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

        if tts_engine == "piper":
            # Usa Piper per creare il campione
            from audio_handler import PIPER_MODEL_PATH, PIPER_AVAILABLE

            if not PIPER_AVAILABLE:
                logger.error("Piper TTS non disponibile per creare campione")
                return None

            try:
                with tempfile.NamedTemporaryFile(
                    suffix='.wav', delete=False
                ) as tmp:
                    tmp_path = tmp.name

                process = await asyncio.create_subprocess_exec(
                    'piper',
                    '--model', str(PIPER_MODEL_PATH),
                    '--output_file', tmp_path,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )

                await process.communicate(input=text.encode('utf-8'))

                if process.returncode == 0:
                    # Copia il file nella directory voice_samples
                    import shutil
                    shutil.move(tmp_path, cls.DEFAULT_SAMPLE)
                    logger.info(
                        f"Campione voce Leo creato: {cls.DEFAULT_SAMPLE}"
                    )
                    return cls.DEFAULT_SAMPLE

            except Exception as e:
                logger.error(f"Errore creazione campione voce: {e}")

        return None


# Funzione helper per uso rapido
async def generate_audio_voxtral(
    text: str,
    output_path: Path,
    voice_sample: Optional[str] = None,
    speed: float = 0.9
) -> bool:
    """
    Helper function per generare audio con Voxtral.

    Args:
        text: Testo italiano da sintetizzare
        output_path: Path dove salvare l'audio MP3
        voice_sample: Path opzionale a campione voce
        speed: Velocità (0.5-2.0), default 0.9 per bambini

    Returns:
        True se successo

    Esempio:
        await generate_audio_voxtral(
            "Ciao bambini! Oggi vi racconto una storia...",
            Path("/tmp/test.mp3"),
            speed=0.9
        )
    """
    config = VoxtralConfig(speed=speed)
    tts = VoxtralTTS(config)

    try:
        return await tts.synthesize(text, output_path, voice_sample)
    finally:
        await tts.close()


# Test module
async def main():
    """Test Voxtral TTS"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("\n" + "=" * 60)
    print("VOXTRAL TTS - Test Modulo CyberLeo")
    print("=" * 60)

    # Verifica configurazione
    print(f"\nConfigurazione API:")
    print(f"  Mistral API: {'Configurata' if MISTRAL_API_KEY else 'Non configurata'}")
    print(f"  HuggingFace: {'Configurata' if HUGGINGFACE_TOKEN else 'Non configurata'}")

    if not MISTRAL_API_KEY and not HUGGINGFACE_TOKEN:
        print("\n Nessuna API configurata!")
        print("Configura MISTRAL_API_KEY o HF_TOKEN nel file .env")
        return

    # Testo di test italiano
    test_text = """
    Ciao piccoli amici! Sono Saiberlio, il leoncino digitale!
    Oggi vi racconto una storia molto speciale sulla sicurezza online.
    Nella Citta Digitale, dove le strade brillano di mille colori,
    viveva un coraggioso leoncino con una criniera fatta di fibre ottiche.
    Siete pronti per questa avventura? Andiamo insieme! Evviva!
    """

    output_path = Path("/tmp/test_voxtral_cyberleo.mp3")

    print(f"\nGenerazione audio di test...")
    print(f"Output: {output_path}")

    success = await generate_audio_voxtral(test_text, output_path)

    if success:
        file_size = output_path.stat().st_size
        print(f"\n Audio generato con successo!")
        print(f"  File: {output_path}")
        print(f"  Dimensione: {file_size/1024:.1f} KB")
        print(f"\nRiproduci il file per verificare la qualita!")
    else:
        print(f"\n Errore nella generazione audio")


if __name__ == "__main__":
    asyncio.run(main())
