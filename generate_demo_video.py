#!/usr/bin/env python3
"""
CyberLeo Demo Video Generator
Genera un video demo di 5 minuti con storia predefinita e personaggi ufficiali CyberLeo.
Stack 100% gratuito: Groq + Pollinations + Piper TTS + FFmpeg
"""

import asyncio
import json
import os
import subprocess
import tempfile
import re
from pathlib import Path
from datetime import datetime
from groq import Groq
from dotenv import load_dotenv
import aiohttp
import urllib.parse

load_dotenv()

# Configurazione
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.3-70b-versatile"
PIPER_MODEL = Path("/home/sysadmin/article-generator/models/piper/it_IT-paola-medium.onnx")
OUTPUT_BASE = Path("/home/sysadmin/cyberleo-website/frontend/public/uploads/stories")

# Storia Demo Predefinita: "CyberLeo e il Concerto Digitale"
DEMO_STORY = {
    "title": "CyberLeo e il Concerto Digitale",
    "title_en": "CyberLeo and the Digital Concert",
    "topic": "amicizia_collaborazione",
    "moral": "Insieme siamo più forti! La collaborazione rende tutto possibile.",
    "target_duration_minutes": 5,
    "scenes": [
        # INTRO (0:00 - 0:30)
        {
            "text": "Era una mattina speciale nella Città Digitale. CyberLeo si svegliò con la sua criniera di fibre ottiche che brillava più del solito. Oggi era il giorno del Grande Concerto Digitale!",
            "characters": ["CyberLeo"],
            "setting": "CyberLeo's bedroom in Digital City, morning light"
        },
        {
            "text": "Password Penny, la fatina delle chiavi segrete, volò dalla finestra. 'CyberLeo! Oggi tutti i tuoi amici si esibiranno al concerto. Ma c'è un problema...'",
            "characters": ["CyberLeo", "Password Penny"],
            "setting": "CyberLeo's room with Penny flying in"
        },
        # PROBLEMA (0:30 - 1:30)
        {
            "text": "'Il palco del concerto è stato bloccato da un firewall troppo forte!' spiegò Penny preoccupata. 'Solo lavorando insieme potremo aprirlo in tempo!'",
            "characters": ["Password Penny"],
            "setting": "Close-up of worried Penny"
        },
        {
            "text": "CyberLeo non si scoraggiò. 'Allora riuniamo tutti i nostri amici! Insieme troveremo una soluzione!' Prese il suo tablet-zaino e uscì di corsa.",
            "characters": ["CyberLeo"],
            "setting": "CyberLeo running out of his house into Digital City"
        },
        {
            "text": "Il primo amico che incontrò fu Firewall Fred, il grande orso guardiano. 'Fred! Abbiamo bisogno del tuo aiuto per il concerto!'",
            "characters": ["CyberLeo", "Firewall Fred"],
            "setting": "Digital City street with Fred standing guard"
        },
        {
            "text": "'Certo, piccolo amico!' rispose Fred con la sua voce profonda. 'Ma prima dobbiamo trovare Cloud Clara. Lei conosce tutti i segreti della rete!'",
            "characters": ["Firewall Fred", "CyberLeo"],
            "setting": "Fred and CyberLeo talking"
        },
        # VIAGGIO (1:30 - 2:30)
        {
            "text": "Insieme, CyberLeo e Fred attraversarono il Ponte dei Dati. Il ponte era fatto di luci colorate che danzavano sotto i loro piedi.",
            "characters": ["CyberLeo", "Firewall Fred"],
            "setting": "A beautiful bridge made of colorful data streams"
        },
        {
            "text": "Dall'altra parte trovarono Cloud Clara, la nuvoletta che custodiva i ricordi digitali. 'Amici miei! Stavo proprio pensando a voi!'",
            "characters": ["Cloud Clara", "CyberLeo", "Firewall Fred"],
            "setting": "Cloud Clara floating in a park of data flowers"
        },
        {
            "text": "'Clara, il palco del concerto è bloccato!' disse CyberLeo. 'Puoi aiutarci?' Clara sorrise. 'Conosco qualcuno che può aiutare: Bitty!'",
            "characters": ["Cloud Clara", "CyberLeo"],
            "setting": "Clara pointing towards a direction"
        },
        {
            "text": "Bitty, la coccinella dei dati, stava volando tra i fiori digitali. 'Bitty!' chiamò CyberLeo. 'Abbiamo bisogno delle tue piccole antenne magiche!'",
            "characters": ["Bitty", "CyberLeo"],
            "setting": "Bitty flying among glowing digital flowers"
        },
        # SFIDA (2:30 - 3:30)
        {
            "text": "Finalmente arrivarono al grande palco. Era circondato da un muro di luce arancione: il firewall bloccato! 'È enorme!' esclamò Bitty.",
            "characters": ["CyberLeo", "Firewall Fred", "Cloud Clara", "Bitty", "Password Penny"],
            "setting": "All characters facing a giant glowing firewall barrier"
        },
        {
            "text": "'Non preoccupatevi!' disse Password Penny. 'Se lavoriamo insieme, possiamo trovare la password giusta. Fred, usa il tuo scudo!'",
            "characters": ["Password Penny", "Firewall Fred"],
            "setting": "Penny directing Fred"
        },
        {
            "text": "Fred alzò il suo scudo dorato. Cloud Clara soffiò una nuvola di codici. Bitty fece brillare le sue antenne. E CyberLeo... pensò con tutto il cuore.",
            "characters": ["Firewall Fred", "Cloud Clara", "Bitty", "CyberLeo"],
            "setting": "All characters using their powers together"
        },
        {
            "text": "'La password è... AMICIZIA!' gridò CyberLeo. In quel momento, il firewall si illuminò di mille colori e si aprì lentamente.",
            "characters": ["CyberLeo"],
            "setting": "CyberLeo shouting triumphantly, firewall opening"
        },
        # CONCERTO (3:30 - 4:30)
        {
            "text": "Il palco era bellissimo! Luci di ogni colore, schermi giganti, e al centro un grande cuore digitale che pulsava di luce.",
            "characters": [],
            "setting": "Beautiful digital concert stage with lights and screens"
        },
        {
            "text": "Tutti gli abitanti della Città Digitale arrivarono per il concerto. C'erano robot, folletti digitali, e persino qualche virus buono che voleva divertirsi!",
            "characters": ["CyberLeo", "crowd"],
            "setting": "Digital City citizens gathering at the concert"
        },
        {
            "text": "CyberLeo salì sul palco con i suoi amici. 'Questa canzone è per tutti voi!' disse. E insieme iniziarono a cantare la Canzone dell'Amicizia Digitale.",
            "characters": ["CyberLeo", "Firewall Fred", "Cloud Clara", "Bitty", "Password Penny"],
            "setting": "All main characters on stage, singing"
        },
        {
            "text": "'Insieme siamo forti, insieme siamo magici! Nel mondo digitale, l'amicizia è fantastica!' Le luci danzavano al ritmo della musica.",
            "characters": ["CyberLeo", "friends"],
            "setting": "Concert in full swing, lights dancing"
        },
        # CONCLUSIONE (4:30 - 5:00)
        {
            "text": "Quando la canzone finì, tutti applaudirono. Era stato il concerto più bello di sempre! CyberLeo guardò i suoi amici con gli occhi lucidi di felicità.",
            "characters": ["CyberLeo", "friends", "crowd"],
            "setting": "Crowd applauding, confetti falling"
        },
        {
            "text": "'Grazie amici,' disse CyberLeo. 'Oggi ho imparato che insieme possiamo fare qualsiasi cosa. L'amicizia è la magia più potente!'",
            "characters": ["CyberLeo"],
            "setting": "CyberLeo speaking to audience"
        },
        {
            "text": "E così, nella Città Digitale, quella notte tutti andarono a dormire felici, sapendo che insieme avrebbero affrontato qualsiasi avventura. Alla prossima, amici!",
            "characters": ["CyberLeo"],
            "setting": "Digital City at night with stars, CyberLeo waving goodbye"
        }
    ]
}

# Descrizioni personaggi per prompt immagini
CHARACTER_PROMPTS = {
    "CyberLeo": """CyberLeo - Cartoon lion CUB (baby lion):
- Small rounded body, BIG head, golden-yellow fur (#FFD700)
- VERY BIG round amber eyes (#FFBF00), sparkly, friendly smile
- SMALL cub mane made of GLOWING FIBER OPTIC STRANDS in ELECTRIC BLUE (#00D4FF) and BRIGHT ORANGE (#FF6B00)
- Wears silver tablet-backpack with green LED dots and blue digital goggles on forehead""",

    "Firewall Fred": """Firewall Fred - Large cartoon BEAR guard:
- Big sturdy body, ROYAL BLUE fur (#4169E1), muscular but friendly
- Kind small warm brown eyes, big black bear nose
- Has subtle ORANGE GLOW around him like a firewall
- Wears golden shield with flame icon and small golden helmet with blue plume""",

    "Password Penny": """Password Penny - Cute cartoon FAIRY:
- Tiny humanoid with SPARKLING WINGS in GOLD and SILVER
- Wears PURPLE dress with KEY patterns
- Has GOLDEN HAIR in pigtails with small key hairpins
- Carries a magical GOLDEN KEY wand that sparkles""",

    "Cloud Clara": """Cloud Clara - Friendly cartoon CLOUD character:
- Soft fluffy WHITE cloud body with gentle curves
- Sweet BLUE eyes and rosy cheeks
- Has small rainbow-colored sparkles floating around her
- Can change shape slightly, always looks gentle and caring""",

    "Bitty": """Bitty - Tiny cartoon LADYBUG:
- Small round body, BRIGHT RED with BLACK spots
- BIG friendly green eyes with long eyelashes
- Tiny transparent wings that shimmer
- Has cute antennae that glow when detecting data"""
}

WORLD_STYLE = """STYLE: Pixar/Disney 3D animation quality, soft volumetric lighting,
vibrant cheerful colors, magical sparkles and digital particles floating,
child-friendly, warm atmosphere, high detail CGI.
WORLD: "Digital City" - futuristic friendly city with rounded glowing buildings,
floating colorful data streams, rainbow bridges, blinking lights everywhere."""


async def generate_image(session: aiohttp.ClientSession, prompt: str, save_path: Path) -> bool:
    """Generate image using Pollinations.ai"""
    try:
        # Truncate and simplify prompt
        simple_prompt = prompt[:400].replace('\n', ' ').replace('"', '').replace("'", '')

        encoded_prompt = urllib.parse.quote(simple_prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=576&nologo=true"

        print(f"  📷 Fetching image...")

        # Use longer timeout and allow redirects
        timeout = aiohttp.ClientTimeout(total=120)
        async with session.get(url, timeout=timeout, allow_redirects=True) as response:
            print(f"  📷 Response status: {response.status}")
            if response.status == 200:
                content = await response.read()
                print(f"  📷 Content size: {len(content)} bytes")
                if len(content) > 5000:  # Valid image should be > 5KB
                    with open(save_path, 'wb') as f:
                        f.write(content)
                    print(f"  ✅ Image saved: {save_path.name} ({len(content)} bytes)")
                    return True
                else:
                    print(f"  ⚠️ Image too small, might be error")
            else:
                print(f"  ⚠️ HTTP {response.status}")
    except asyncio.TimeoutError:
        print(f"  ⏱️ Timeout - retrying with simpler prompt...")
        # Retry with very simple prompt
        try:
            simple = "cute cartoon lion cub Pixar style colorful digital city"
            encoded = urllib.parse.quote(simple)
            url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=576"
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    content = await resp.read()
                    if len(content) > 5000:
                        with open(save_path, 'wb') as f:
                            f.write(content)
                        print(f"  ✅ Fallback image saved: {save_path.name}")
                        return True
        except Exception as e2:
            print(f"  ❌ Fallback also failed: {e2}")
    except Exception as e:
        print(f"  ❌ Image error: {e}")
    return False


async def generate_audio(text: str, save_path: Path) -> float:
    """Generate audio using Piper TTS"""
    try:
        # Clean text for TTS
        clean_text = re.sub(r'[#*_\[\]]', '', text)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()

        # Phonetic replacements for Italian TTS
        replacements = {
            'CyberLeo': 'Sàiberlio',
            'Bitty': 'Bitti',
            'Firewall Fred': 'Fred il Guardiano',
            'Password Penny': 'Penni la Fatina',
            'Cloud Clara': 'Clara la Nuvola',
        }
        for eng, ita in replacements.items():
            clean_text = clean_text.replace(eng, ita)

        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_wav:
            tmp_wav_path = tmp_wav.name

        # Generate with Piper
        process = await asyncio.create_subprocess_exec(
            'piper',
            '--model', str(PIPER_MODEL),
            '--output_file', tmp_wav_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.communicate(input=clean_text.encode('utf-8'))

        # Convert to MP3
        subprocess.run([
            'ffmpeg', '-y', '-i', tmp_wav_path,
            '-acodec', 'libmp3lame', '-ab', '128k',
            str(save_path)
        ], capture_output=True)

        os.unlink(tmp_wav_path)

        # Get duration
        result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(save_path)
        ], capture_output=True, text=True)
        duration = float(result.stdout.strip())

        print(f"  ✅ Audio saved: {save_path.name} ({duration:.1f}s)")
        return duration

    except Exception as e:
        print(f"  ❌ Audio error: {e}")
        return 5.0


def build_image_prompt(scene: dict) -> str:
    """Build detailed image prompt for a scene"""
    chars = scene.get("characters", [])
    setting = scene.get("setting", "Digital City")
    text = scene.get("text", "")

    # Add character descriptions
    char_descs = []
    for char in chars:
        if char in CHARACTER_PROMPTS:
            char_descs.append(CHARACTER_PROMPTS[char])

    prompt = f"""{WORLD_STYLE}

CHARACTERS IN SCENE:
{chr(10).join(char_descs) if char_descs else "Background scene, no main characters"}

SCENE SETTING: {setting}

ACTION: {text[:200]}

REQUIREMENTS: Pixar quality, child-friendly, warm colors, magical sparkles."""

    return prompt


async def generate_demo_video():
    """Generate complete 5-minute demo video"""
    print("\n" + "="*60)
    print("🦁 CyberLeo Demo Video Generator (5 minuti)")
    print("="*60)
    print(f"📖 Storia: {DEMO_STORY['title']}")
    print(f"🎯 Morale: {DEMO_STORY['moral']}")
    print(f"📊 Scene: {len(DEMO_STORY['scenes'])}")
    print("="*60)

    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")
    slug = f"cyberleo-demo-concerto-digitale-{timestamp}"
    output_dir = OUTPUT_BASE / slug
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📁 Output: {output_dir}")

    scenes = DEMO_STORY['scenes']
    durations = []

    async with aiohttp.ClientSession() as session:
        # Generate cover image
        print("\n🎨 Generating cover image...")
        cover_prompt = f"""{WORLD_STYLE}
SCENE: Epic group shot of CyberLeo and all his friends (Firewall Fred, Password Penny,
Cloud Clara, Bitty) standing together on a beautiful digital concert stage.
Title: "CyberLeo e il Concerto Digitale"
STYLE: Movie poster, dramatic lighting, all characters smiling heroically."""

        await generate_image(session, cover_prompt, output_dir / "cover.jpg")

        # Generate scene images and audio
        print(f"\n🎬 Generating {len(scenes)} scenes...")

        for i, scene in enumerate(scenes, 1):
            print(f"\n--- Scene {i}/{len(scenes)} ---")

            # Generate image with retry
            img_path = output_dir / f"scene_{i}.jpg"
            img_prompt = build_image_prompt(scene)

            success = await generate_image(session, img_prompt, img_path)
            if not success:
                # Second attempt with simpler prompt
                print(f"  🔄 Retrying image {i}...")
                await asyncio.sleep(3)
                chars = ', '.join(scene.get('characters', ['CyberLeo']))
                simple_prompt = f"Pixar 3D cartoon {chars} in Digital City, colorful, child-friendly, magical sparkles"
                success = await generate_image(session, simple_prompt, img_path)

            if not success:
                # Create placeholder - copy cover if exists or use first available
                print(f"  ⚠️ Using fallback for scene {i}")
                cover = output_dir / "cover.jpg"
                if cover.exists():
                    import shutil
                    shutil.copy(cover, img_path)

            # Generate audio
            duration = await generate_audio(scene['text'], output_dir / f"audio_{i}.mp3")
            durations.append(duration)

            # Delay to avoid rate limiting
            await asyncio.sleep(2)

    total_duration = sum(durations)
    print(f"\n📊 Total audio duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")

    # Create manifest
    manifest = {
        "slug": slug,
        "title": DEMO_STORY['title'],
        "title_en": DEMO_STORY['title_en'],
        "topic": DEMO_STORY['topic'],
        "moral": DEMO_STORY['moral'],
        "created_at": datetime.now().isoformat(),
        "total_pages": len(scenes),
        "total_duration_seconds": total_duration,
        "pages": []
    }

    for i, (scene, duration) in enumerate(zip(scenes, durations), 1):
        manifest['pages'].append({
            "page_number": i,
            "text": scene['text'],
            "audio_file": f"audio_{i}.mp3",
            "image_file": f"scene_{i}.jpg",
            "duration_seconds": duration
        })

    with open(output_dir / "manifest.json", 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("\n📋 Manifest created")

    # Generate video with FFmpeg
    print("\n🎬 Assembling final video...")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Concatenate audio
        audio_list = tmpdir / "audio_list.txt"
        with open(audio_list, 'w') as f:
            for i in range(1, len(scenes) + 1):
                f.write(f"file '{output_dir / f'audio_{i}.mp3'}'\n")

        combined_audio = tmpdir / "combined.mp3"
        subprocess.run([
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(audio_list), '-c', 'copy', str(combined_audio)
        ], capture_output=True)

        # Generate SRT subtitles
        srt_path = tmpdir / "subtitles.srt"
        current_time = 0.0
        srt_content = []

        for i, (scene, duration) in enumerate(zip(scenes, durations), 1):
            text = re.sub(r'[#*_]', '', scene['text'])
            text = re.sub(r'\s+', ' ', text).strip()

            # Split into 2 lines max
            words = text.split()
            mid = len(words) // 2
            line1 = ' '.join(words[:mid])
            line2 = ' '.join(words[mid:])

            start = f"{int(current_time//3600):02d}:{int((current_time%3600)//60):02d}:{int(current_time%60):02d},{int((current_time%1)*1000):03d}"
            end_time = current_time + duration
            end = f"{int(end_time//3600):02d}:{int((end_time%3600)//60):02d}:{int(end_time%60):02d},{int((end_time%1)*1000):03d}"

            srt_content.append(f"{i}\n{start} --> {end}\n{line1}\n{line2}\n")
            current_time = end_time

        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(srt_content))

        # Build FFmpeg command for video
        filter_parts = []
        input_parts = []

        for i, duration in enumerate(durations, 1):
            img_path = output_dir / f"scene_{i}.jpg"
            input_parts.extend(['-loop', '1', '-t', str(duration), '-i', str(img_path)])
            filter_parts.append(
                f"[{i-1}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
                f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,setsar=1[v{i-1}]"
            )

        concat_inputs = ''.join([f"[v{i}]" for i in range(len(scenes))])
        filter_parts.append(f"{concat_inputs}concat=n={len(scenes)}:v=1:a=0[outv]")

        # Add subtitles
        srt_escaped = str(srt_path).replace("'", r"\'").replace(":", r"\:")
        subtitle_style = "FontSize=26,FontName=Arial,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2,Shadow=1,MarginV=50"
        filter_complex = ';'.join(filter_parts).replace(
            '[outv]',
            f"[tempv];[tempv]subtitles='{srt_escaped}':force_style='{subtitle_style}'[outv]"
        )

        output_video = output_dir / "video.mp4"

        ffmpeg_cmd = ['ffmpeg', '-y']
        ffmpeg_cmd.extend(input_parts)
        ffmpeg_cmd.extend(['-i', str(combined_audio)])
        ffmpeg_cmd.extend(['-filter_complex', filter_complex])
        ffmpeg_cmd.extend([
            '-map', '[outv]',
            '-map', f'{len(scenes)}:a',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23',
            '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart',
            str(output_video)
        ])

        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print(f"❌ FFmpeg error: {result.stderr[-500:]}")
            return None

    video_size = output_video.stat().st_size / (1024 * 1024)

    print("\n" + "="*60)
    print("✅ VIDEO DEMO GENERATO CON SUCCESSO!")
    print("="*60)
    print(f"📍 File: {output_video}")
    print(f"📊 Dimensione: {video_size:.1f} MB")
    print(f"⏱️ Durata: {total_duration:.0f}s ({total_duration/60:.1f} minuti)")
    print(f"🎬 Scene: {len(scenes)}")
    print("="*60)

    return output_video


if __name__ == "__main__":
    video_path = asyncio.run(generate_demo_video())
    if video_path:
        print(f"\n🎉 Video pronto: {video_path}")
