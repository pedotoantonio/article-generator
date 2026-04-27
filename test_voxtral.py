#!/usr/bin/env python3
"""
Test Voxtral TTS Integration
=============================

Script per testare l'integrazione Voxtral TTS per CyberLeo.it

Test eseguiti:
1. Verifica configurazione API
2. Verifica disponibilita Piper TTS
3. Verifica campione voce Leo
4. Test sintesi con Voxtral
5. Test sintesi con Piper (fallback)
6. Test API endpoint

Utilizzo:
    python test_voxtral.py

Output: Report di test con risultati
"""

import asyncio
import os
import sys
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).parent))

# Colori per output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def ok(msg):
    print(f"  {Colors.GREEN}[OK]{Colors.RESET} {msg}")

def fail(msg):
    print(f"  {Colors.RED}[FAIL]{Colors.RESET} {msg}")

def warn(msg):
    print(f"  {Colors.YELLOW}[WARN]{Colors.RESET} {msg}")

def info(msg):
    print(f"  {Colors.BLUE}[INFO]{Colors.RESET} {msg}")


async def test_configuration():
    """Test 1: Verifica configurazione"""
    print("\n1. CONFIGURAZIONE API")
    print("-" * 40)

    from voxtral_tts import MISTRAL_API_KEY, HUGGINGFACE_TOKEN, VOXTRAL_AVAILABLE

    if MISTRAL_API_KEY:
        ok("MISTRAL_API_KEY configurata")
    else:
        warn("MISTRAL_API_KEY non configurata")

    if HUGGINGFACE_TOKEN:
        ok("HF_TOKEN/HUGGINGFACE_TOKEN configurata")
    else:
        warn("HF_TOKEN non configurato")

    if VOXTRAL_AVAILABLE:
        ok("Voxtral TTS disponibile")
        return True
    else:
        fail("Nessuna API Voxtral configurata")
        return False


async def test_piper():
    """Test 2: Verifica Piper TTS"""
    print("\n2. PIPER TTS (FALLBACK)")
    print("-" * 40)

    from audio_handler import PIPER_AVAILABLE, PIPER_MODEL_PATH

    if PIPER_AVAILABLE:
        ok(f"Modello Piper trovato: {PIPER_MODEL_PATH}")
        return True
    else:
        warn(f"Modello Piper non trovato: {PIPER_MODEL_PATH}")
        return False


async def test_voice_sample():
    """Test 3: Verifica campione voce Leo"""
    print("\n3. CAMPIONE VOCE LEO")
    print("-" * 40)

    from voxtral_tts import LeoVoiceManager

    sample = LeoVoiceManager.get_leo_voice_sample()

    if sample and sample.exists():
        size_kb = sample.stat().st_size / 1024
        ok(f"Campione voce Leo trovato ({size_kb:.1f} KB)")
        return True
    else:
        warn("Campione voce Leo non trovato")
        info("Esegui: python create_leo_voice_sample.py")
        return False


async def test_voxtral_synthesis():
    """Test 4: Test sintesi Voxtral"""
    print("\n4. SINTESI VOXTRAL")
    print("-" * 40)

    from voxtral_tts import VoxtralTTS, VoxtralConfig, VOXTRAL_AVAILABLE

    if not VOXTRAL_AVAILABLE:
        warn("Voxtral non disponibile, skip test")
        return None

    test_text = "Ciao piccoli amici! Questo e un test di Saiberlio."
    output_path = Path("/tmp/test_voxtral_synthesis.mp3")

    config = VoxtralConfig(speed=0.9)
    tts = VoxtralTTS(config)

    try:
        info(f"Generazione audio...")
        success = await tts.synthesize(test_text, output_path)

        if success and output_path.exists():
            size_kb = output_path.stat().st_size / 1024
            ok(f"Audio generato con successo ({size_kb:.1f} KB)")
            ok(f"File: {output_path}")
            return True
        else:
            fail("Generazione audio fallita")
            return False

    except Exception as e:
        fail(f"Errore: {e}")
        return False

    finally:
        await tts.close()


async def test_piper_synthesis():
    """Test 5: Test sintesi Piper"""
    print("\n5. SINTESI PIPER (FALLBACK)")
    print("-" * 40)

    from audio_handler import AudioHandler, PIPER_AVAILABLE

    if not PIPER_AVAILABLE:
        warn("Piper non disponibile, skip test")
        return None

    test_text = "Ciao piccoli amici! Questo e un test di Saiberlio con Piper."
    output_path = Path("/tmp/test_piper_synthesis.mp3")

    handler = AudioHandler(prefer_voxtral=False)

    try:
        info(f"Generazione audio con Piper...")
        success = await handler._generate_with_piper(test_text, output_path)

        if success and output_path.exists():
            size_kb = output_path.stat().st_size / 1024
            ok(f"Audio generato con successo ({size_kb:.1f} KB)")
            ok(f"File: {output_path}")
            return True
        else:
            fail("Generazione audio fallita")
            return False

    except Exception as e:
        fail(f"Errore: {e}")
        return False


async def test_api_endpoint():
    """Test 6: Test API endpoint"""
    print("\n6. API ENDPOINT")
    print("-" * 40)

    import aiohttp

    api_url = "http://127.0.0.1:8005/api/tts"

    try:
        async with aiohttp.ClientSession() as session:
            # Test health
            async with session.get(f"{api_url}/health", timeout=5) as resp:
                if resp.status == 200:
                    ok("API /health raggiungibile")
                else:
                    fail(f"API /health errore: {resp.status}")
                    return False

            # Test status
            async with session.get(f"{api_url}/status", timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    ok(f"API /status: voxtral={data.get('voxtral_available')}")
                else:
                    warn("API /status non disponibile")

            # Test synthesis
            info("Test sintesi via API...")
            async with session.post(
                f"{api_url}/synthesize",
                json={"text": "Test API", "speed": 1.0, "cache": False},
                timeout=60
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get('success'):
                        ok(f"Sintesi API: engine={data.get('engine')}")
                        return True
                    else:
                        fail(f"Sintesi fallita: {data.get('error')}")
                        return False
                else:
                    fail(f"API errore: {resp.status}")
                    return False

    except aiohttp.ClientConnectorError:
        warn("API non raggiungibile su localhost:8005")
        info("Avvia il servizio: python voxtral_api.py")
        return None

    except Exception as e:
        fail(f"Errore: {e}")
        return False


async def main():
    print("\n" + "=" * 60)
    print("TEST INTEGRAZIONE VOXTRAL TTS - CYBERLEO.IT")
    print("=" * 60)

    results = {
        "config": await test_configuration(),
        "piper": await test_piper(),
        "voice_sample": await test_voice_sample(),
        "voxtral": await test_voxtral_synthesis(),
        "piper_synth": await test_piper_synthesis(),
        "api": await test_api_endpoint()
    }

    # Riepilogo
    print("\n" + "=" * 60)
    print("RIEPILOGO")
    print("=" * 60)

    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)

    print(f"\n  {Colors.GREEN}Passati: {passed}{Colors.RESET}")
    print(f"  {Colors.RED}Falliti: {failed}{Colors.RESET}")
    print(f"  {Colors.YELLOW}Skippati: {skipped}{Colors.RESET}")

    # Raccomandazioni
    if not results["config"]:
        print(f"\n{Colors.YELLOW}RACCOMANDAZIONE:{Colors.RESET}")
        print("  Configura almeno una API in .env:")
        print("    MISTRAL_API_KEY=xxx (consigliato)")
        print("    HF_TOKEN=xxx (alternativa gratuita)")

    if not results["voice_sample"]:
        print(f"\n{Colors.YELLOW}RACCOMANDAZIONE:{Colors.RESET}")
        print("  Genera il campione voce Leo:")
        print("    python create_leo_voice_sample.py")

    if results["api"] is None:
        print(f"\n{Colors.YELLOW}RACCOMANDAZIONE:{Colors.RESET}")
        print("  Avvia il servizio API:")
        print("    python voxtral_api.py")

    print("\n" + "=" * 60)

    # Exit code
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
