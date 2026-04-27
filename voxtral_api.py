"""
Voxtral TTS API Service
========================

API REST per sintesi vocale con Voxtral TTS (Mistral AI).
Progettato per CyberLeo.it - storie interattive per bambini.

Endpoint:
- POST /api/tts/synthesize - Genera audio da testo
- POST /api/tts/stream - Stream audio in tempo reale
- GET /api/tts/status - Stato del servizio

Utilizzo:
    uvicorn voxtral_api:app --host 0.0.0.0 --port 8005

Oppure con systemd:
    sudo systemctl start voxtral-tts

Autore: Article Generator Team
"""

import asyncio
import base64
import hashlib
import json
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from pydantic import BaseModel, Field

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import Voxtral TTS
from voxtral_tts import (
    VoxtralTTS,
    VoxtralConfig,
    LeoVoiceManager,
    MISTRAL_API_KEY,
    HUGGINGFACE_TOKEN,
    VOXTRAL_AVAILABLE
)

# Configurazione
CACHE_DIR = Path("/home/sysadmin/article-generator/cache/tts")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Limiti
MAX_TEXT_LENGTH = 5000
MAX_REQUESTS_PER_MINUTE = 30

# Rate limiting semplice (in produzione usare Redis)
request_counts = {}


# FastAPI app
app = FastAPI(
    title="Voxtral TTS API",
    description="API per sintesi vocale italiana di alta qualità",
    version="1.0.0",
    docs_url="/api/tts/docs",
    redoc_url="/api/tts/redoc"
)

# CORS - permetti chiamate dal frontend CyberLeo
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cyberleo.it",
        "https://www.cyberleo.it",
        "http://localhost:3001",
        "http://localhost:5173",
        "https://antoniopedoto.it"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# Pydantic Models
class SynthesizeRequest(BaseModel):
    """Richiesta sintesi vocale"""
    text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_TEXT_LENGTH,
        description="Testo italiano da sintetizzare"
    )
    speed: float = Field(
        default=0.9,
        ge=0.5,
        le=2.0,
        description="Velocità (0.5-2.0), default 0.9 per bambini"
    )
    use_voice_cloning: bool = Field(
        default=True,
        description="Usa voice cloning con voce Leo"
    )
    format: str = Field(
        default="mp3",
        description="Formato output: mp3, wav"
    )
    cache: bool = Field(
        default=True,
        description="Usa cache per testi identici"
    )


class SynthesizeResponse(BaseModel):
    """Risposta sintesi vocale"""
    success: bool
    audio_url: Optional[str] = None
    audio_base64: Optional[str] = None
    duration_ms: Optional[int] = None
    engine: str = "voxtral"
    cached: bool = False
    error: Optional[str] = None


class StatusResponse(BaseModel):
    """Stato del servizio TTS"""
    status: str
    voxtral_available: bool
    mistral_api: bool
    huggingface_api: bool
    piper_available: bool
    voice_sample_available: bool
    cache_size_mb: float
    uptime_seconds: int


# Stato servizio
SERVICE_START_TIME = datetime.now()


def get_cache_key(text: str, speed: float, use_cloning: bool) -> str:
    """Genera chiave cache univoca"""
    content = f"{text}:{speed}:{use_cloning}"
    return hashlib.md5(content.encode()).hexdigest()


def check_rate_limit(client_ip: str) -> bool:
    """Rate limiting semplice"""
    current_minute = datetime.now().strftime("%Y%m%d%H%M")
    key = f"{client_ip}:{current_minute}"

    if key not in request_counts:
        request_counts[key] = 0
        # Pulisci vecchie entries
        old_keys = [k for k in request_counts if not k.endswith(current_minute)]
        for k in old_keys:
            del request_counts[k]

    request_counts[key] += 1
    return request_counts[key] <= MAX_REQUESTS_PER_MINUTE


def get_cache_size_mb() -> float:
    """Calcola dimensione cache in MB"""
    total = sum(f.stat().st_size for f in CACHE_DIR.glob("*.mp3"))
    return total / (1024 * 1024)


@app.get("/api/tts/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "voxtral-tts"}


@app.get("/api/tts/status", response_model=StatusResponse)
async def get_status():
    """Stato dettagliato del servizio TTS"""
    from audio_handler import PIPER_AVAILABLE

    uptime = (datetime.now() - SERVICE_START_TIME).total_seconds()
    voice_sample = LeoVoiceManager.get_leo_voice_sample()

    return StatusResponse(
        status="online",
        voxtral_available=VOXTRAL_AVAILABLE,
        mistral_api=bool(MISTRAL_API_KEY),
        huggingface_api=bool(HUGGINGFACE_TOKEN),
        piper_available=PIPER_AVAILABLE,
        voice_sample_available=voice_sample is not None,
        cache_size_mb=round(get_cache_size_mb(), 2),
        uptime_seconds=int(uptime)
    )


@app.post("/api/tts/synthesize", response_model=SynthesizeResponse)
async def synthesize_text(request: SynthesizeRequest):
    """
    Sintetizza testo in audio usando Voxtral TTS.

    Esempio:
    ```
    curl -X POST https://cyberleo.it/api/tts/synthesize \
      -H "Content-Type: application/json" \
      -d '{"text": "Ciao piccoli amici!", "speed": 0.9}'
    ```
    """
    try:
        # Verifica disponibilità
        if not VOXTRAL_AVAILABLE:
            from audio_handler import PIPER_AVAILABLE
            if not PIPER_AVAILABLE:
                raise HTTPException(
                    status_code=503,
                    detail="Servizio TTS non disponibile"
                )
            # Fallback a Piper
            return await _synthesize_with_piper(request)

        # Controlla cache
        cache_key = get_cache_key(
            request.text, request.speed, request.use_voice_cloning
        )
        cache_file = CACHE_DIR / f"{cache_key}.mp3"

        if request.cache and cache_file.exists():
            logger.info(f"Cache hit: {cache_key}")
            with open(cache_file, 'rb') as f:
                audio_data = f.read()
            return SynthesizeResponse(
                success=True,
                audio_base64=base64.b64encode(audio_data).decode(),
                cached=True,
                engine="voxtral"
            )

        # Genera audio con Voxtral
        config = VoxtralConfig(
            speed=request.speed,
            add_pauses=True,
            expressive=True
        )
        tts = VoxtralTTS(config)

        # Voice sample per cloning
        voice_sample = None
        if request.use_voice_cloning:
            voice_sample = LeoVoiceManager.get_leo_voice_sample()

        # Genera audio
        with tempfile.NamedTemporaryFile(
            suffix='.mp3', delete=False
        ) as tmp:
            tmp_path = Path(tmp.name)

        try:
            success = await tts.synthesize(
                request.text, tmp_path, voice_sample
            )

            if not success:
                raise HTTPException(
                    status_code=500,
                    detail="Errore generazione audio"
                )

            # Leggi audio
            with open(tmp_path, 'rb') as f:
                audio_data = f.read()

            # Salva in cache
            if request.cache:
                with open(cache_file, 'wb') as f:
                    f.write(audio_data)

            return SynthesizeResponse(
                success=True,
                audio_base64=base64.b64encode(audio_data).decode(),
                engine="voxtral",
                cached=False
            )

        finally:
            if tmp_path.exists():
                tmp_path.unlink()
            await tts.close()

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Errore sintesi: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _synthesize_with_piper(request: SynthesizeRequest):
    """Fallback a Piper TTS"""
    from audio_handler import AudioHandler

    handler = AudioHandler(prefer_voxtral=False)

    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        success = await handler._generate_with_piper(request.text, tmp_path)

        if not success:
            raise HTTPException(
                status_code=500,
                detail="Errore generazione audio Piper"
            )

        with open(tmp_path, 'rb') as f:
            audio_data = f.read()

        return SynthesizeResponse(
            success=True,
            audio_base64=base64.b64encode(audio_data).decode(),
            engine="piper",
            cached=False
        )

    finally:
        if tmp_path.exists():
            tmp_path.unlink()


@app.post("/api/tts/stream")
async def stream_audio(request: SynthesizeRequest):
    """
    Stream audio in tempo reale (chunk by chunk).

    Utile per testi lunghi dove non si vuole attendere
    la generazione completa.

    Nota: Streaming supportato solo con Mistral API.
    """
    # Per ora, genera e invia come singolo chunk
    # In futuro: implementare vero streaming con Mistral API
    response = await synthesize_text(request)

    if not response.success:
        raise HTTPException(status_code=500, detail=response.error)

    audio_data = base64.b64decode(response.audio_base64)

    async def generate():
        yield audio_data

    return StreamingResponse(
        generate(),
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": "attachment; filename=speech.mp3"
        }
    )


@app.post("/api/tts/generate-voice-sample")
async def generate_voice_sample(background_tasks: BackgroundTasks):
    """
    Genera un nuovo campione voce per Leo.

    Usa Piper TTS per creare un campione di alta qualità
    che viene poi usato per voice cloning con Voxtral.
    """
    async def _generate():
        sample_path = await LeoVoiceManager.create_leo_voice_sample()
        if sample_path:
            logger.info(f"Voice sample generato: {sample_path}")
        else:
            logger.error("Errore generazione voice sample")

    background_tasks.add_task(_generate)

    return {
        "status": "generating",
        "message": "Generazione campione voce in corso..."
    }


@app.delete("/api/tts/cache")
async def clear_cache():
    """Svuota la cache TTS"""
    count = 0
    for f in CACHE_DIR.glob("*.mp3"):
        f.unlink()
        count += 1

    return {
        "status": "cleared",
        "files_deleted": count
    }


# Entry point per uvicorn
if __name__ == "__main__":
    import uvicorn

    print("\n" + "=" * 60)
    print("VOXTRAL TTS API SERVICE")
    print("=" * 60)
    print(f"Voxtral disponibile: {VOXTRAL_AVAILABLE}")
    print(f"Mistral API: {'Configurata' if MISTRAL_API_KEY else 'Non configurata'}")
    print(f"HuggingFace: {'Configurata' if HUGGINGFACE_TOKEN else 'Non configurata'}")
    print("=" * 60 + "\n")

    uvicorn.run(
        "voxtral_api:app",
        host="0.0.0.0",
        port=8005,
        reload=False,
        log_level="info"
    )
