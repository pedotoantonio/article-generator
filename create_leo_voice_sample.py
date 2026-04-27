#!/usr/bin/env python3
"""
Script per creare il campione voce di CyberLeo.

Genera un file WAV di ~5 secondi usando Piper TTS con la voce italiana.
Questo campione viene usato per voice cloning con Voxtral TTS.

Utilizzo:
    python create_leo_voice_sample.py

Output:
    voice_samples/leo_voice_sample.wav
"""

import asyncio
import subprocess
import sys
from pathlib import Path

# Configurazione
PIPER_MODEL = Path("/home/sysadmin/article-generator/models/piper/it_IT-paola-medium.onnx")
OUTPUT_DIR = Path("/home/sysadmin/article-generator/voice_samples")
OUTPUT_FILE = OUTPUT_DIR / "leo_voice_sample.wav"

# Testo per il campione voce (~5 secondi)
# Questo testo cattura il tono allegro e rassicurante di CyberLeo
SAMPLE_TEXT = """
Ciao piccoli amici! Sono Saiberlio, il leoncino digitale della Citta Digitale!
Oggi vi raccontero una storia fantastica sulla sicurezza online. Siete pronti?
"""


async def main():
    print("\n" + "=" * 60)
    print("GENERAZIONE CAMPIONE VOCE CYBERLEO")
    print("=" * 60)

    # Verifica Piper
    if not PIPER_MODEL.exists():
        print(f"\n Modello Piper non trovato: {PIPER_MODEL}")
        print("Scarica il modello con:")
        print("  wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/it/it_IT/paola/medium/it_IT-paola-medium.onnx")
        sys.exit(1)

    # Crea directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"\nModello Piper: {PIPER_MODEL}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"\nTesto campione:")
    print(f"  \"{SAMPLE_TEXT.strip()[:80]}...\"")

    # Genera audio con Piper
    print("\nGenerazione in corso...")

    try:
        process = await asyncio.create_subprocess_exec(
            'piper',
            '--model', str(PIPER_MODEL),
            '--output_file', str(OUTPUT_FILE),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await process.communicate(
            input=SAMPLE_TEXT.strip().encode('utf-8')
        )

        if process.returncode != 0:
            print(f"\n Errore Piper: {stderr.decode()}")
            sys.exit(1)

        # Verifica output
        if OUTPUT_FILE.exists():
            file_size = OUTPUT_FILE.stat().st_size
            duration_estimate = file_size / (16000 * 2)  # 16kHz, 16-bit

            print(f"\n Campione voce creato con successo!")
            print(f"  File: {OUTPUT_FILE}")
            print(f"  Dimensione: {file_size / 1024:.1f} KB")
            print(f"  Durata stimata: {duration_estimate:.1f} secondi")
            print("\nQuesto campione verra usato per voice cloning con Voxtral TTS.")
        else:
            print("\n File output non creato")
            sys.exit(1)

    except FileNotFoundError:
        print("\n Piper TTS non installato")
        print("Installa con: pip install piper-tts")
        sys.exit(1)
    except Exception as e:
        print(f"\n Errore: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
