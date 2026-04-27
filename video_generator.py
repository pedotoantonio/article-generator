"""
CyberLeo Video Generator
Genera video narrativi per bambini dalle storie di CyberLeo
"""
import asyncio
import os
import json
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List
from openai import AsyncOpenAI
from dotenv import load_dotenv
from config import config

load_dotenv()

@dataclass
class Scene:
    """Una scena del video"""
    id: int
    narration: str  # Testo da narrare
    image_prompt: str  # Prompt per DALL-E
    duration: float = 0  # Calcolata dall'audio

class CyberLeoVideoGenerator:
    """Genera video narrativi dalle storie di CyberLeo"""

    # Stile base per tutte le immagini (coerenza visiva)
    BASE_STYLE = """PIXAR STYLE 3D ANIMATION, Disney quality rendering.
MAIN CHARACTER - CyberLeo: An adorable cartoon lion cub with big expressive eyes,
soft golden fur, and a magical glowing mane made of blue and orange fiber optic strands
that shimmer like LED lights. He wears a cute high-tech backpack shaped like a tablet
with glowing buttons, and stylish digital goggles on his forehead.

STYLE: Pixar/Disney 3D animation, soft volumetric lighting, warm golden glow,
vibrant colors, magical sparkles, futuristic cute "Digital City" background,
child-friendly, high detail CGI, depth of field with bokeh.
MOOD: Adventurous, magical, safe, inviting."""

    def __init__(self, include_subtitles: bool = True):
        self.client = AsyncOpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        # Use CyberLeo portal video directory
        self.output_dir = config.CYBERLEO_VIDEO_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.include_subtitles = include_subtitles

    def create_scenes_from_story(self) -> List[Scene]:
        """Crea le scene dalla storia 'La Maschera Virtuale'"""
        scenes = [
            Scene(
                id=1,
                narration="Era un'altra giornata luminosa nella Città Digitale. CyberLeo si svegliò con la sua criniera di fibre ottiche blu e arancio che brillava come piccole stelle. È ora di esplorare! esclamò allegramente.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo waking up in his cozy digital bedroom, stretching happily, his fiber optic mane glowing bright blue and orange, morning light streaming through a window showing the Digital City skyline. Expression: happy, excited, ready for adventure."
            ),
            Scene(
                id=2,
                narration="Mentre camminava per le strade scintillanti della città, salutò tutti i suoi amici digitali. Buongiorno, CyberLeo! gridò Cloud Clara, la nuvoletta che custodiva i ricordi digitali.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo walking on sparkling digital streets waving hello. Next to him floats Cloud Clara, a cute fluffy cloud character with a sweet face and sparkles. Background shows colorful rounded buildings of Digital City. Both characters smiling warmly."
            ),
            Scene(
                id=3,
                narration="Mentre CyberLeo e Cloud Clara esploravano la città, notarono qualcosa di strano. Una maschera fluttuava nell'aria, scintillando di mille colori. Cos'è quella? chiese curioso CyberLeo.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo and Cloud Clara looking up curiously at a beautiful floating virtual mask that shimmers with rainbow colors. The mask is mysterious but not scary, glowing with magical sparkles. CyberLeo's expression is curious and intrigued."
            ),
            Scene(
                id=4,
                narration="È una Maschera Virtuale, si dice che possa cambiare come appari online! rispose Clara. CyberLeo si fermò a riflettere. Ma se usiamo una maschera, come possiamo sapere chi siamo davvero?",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: Close-up of CyberLeo with a thoughtful, questioning expression, one paw on his chin, thinking deeply. Cloud Clara floats beside him explaining. The virtual mask hovers in the background, still shimmering."
            ),
            Scene(
                id=5,
                narration="Proprio in quel momento, un corvo buffo con un cappello esagerato apparve. Era Hacker Hugo, il corvo furbo. Con questa maschera, nessuno saprà chi sono! gracchiò Hugo cercando di afferrarla.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: Hacker Hugo, a funny-looking cartoon crow wearing an oversized silly hat, flying towards the mask with a mischievous grin. He looks comical and silly, not scary. CyberLeo watches with a surprised but amused expression."
            ),
            Scene(
                id=6,
                narration="CyberLeo e Cloud Clara si misero subito al lavoro per fermare Hugo. Dobbiamo usare il Firewall Arcobaleno! esclamò Clara. Una barriera colorata esplose davanti a Hugo, bloccando il suo volo.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: An amazing rainbow-colored firewall barrier made of beautiful light beams blocking Hugo the crow. CyberLeo stands heroically, Cloud Clara beside him. The barrier sparkles with magical energy. Action scene but still child-friendly and colorful."
            ),
            Scene(
                id=7,
                narration="Accidenti! si lamentò Hugo. CyberLeo sorrise e disse: Essere te stesso è la tua forza più grande, Hugo! Non hai bisogno di una maschera.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo speaking kindly to Hugo who looks disappointed but listening. CyberLeo has a warm, encouraging smile. Hugo the crow sits on the ground looking thoughtful, his silly hat askew. Soft lighting, friendly atmosphere."
            ),
            Scene(
                id=8,
                narration="Hugo ci pensò su e annuì. Forse hai ragione, CyberLeo. È più divertente essere me stesso, dopotutto! Cloud Clara aggiunse: È bello sapere chi sei veramente, senza maschere!",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: Hugo the crow now smiling genuinely, standing next to CyberLeo and Cloud Clara. All three characters are happy together. The virtual mask in the background has faded, becoming transparent. Warm golden lighting, friendship scene."
            ),
            Scene(
                id=9,
                narration="Ricorda sempre: Online sei sempre tu, comportati come nella vita reale. Non usare maschere per nascondere chi sei. La tua vera forza è essere autentico!",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo facing the camera with a warm smile, his paw raised giving a thumbs up. Behind him, Cloud Clara and Hugo wave goodbye. The Digital City glows beautifully in the background. Educational moment, direct eye contact with viewer."
            ),
            Scene(
                id=10,
                narration="CyberLeo salutò tutti con un grande sorriso. Alla prossima avventura! disse, pronto per un altro giorno di avventure nella Città Digitale.",
                image_prompt=f"{self.BASE_STYLE}\nSCENE: CyberLeo waving goodbye to the viewer with a big cheerful smile, his fiber optic mane glowing brightly. The Digital City sunset behind him with beautiful orange and purple sky. Ending scene, warm and inviting, makes viewer want to see more adventures."
            )
        ]
        return scenes

    async def generate_image(self, scene: Scene, output_path: Path) -> bool:
        """Genera un'immagine per una scena con DALL-E"""
        try:
            print(f"  Generando immagine scena {scene.id}...")
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=scene.image_prompt,
                size="1792x1024",  # 16:9 landscape per video
                quality="hd",
                n=1
            )

            image_url = response.data[0].url

            # Scarica l'immagine
            import httpx
            async with httpx.AsyncClient() as client:
                img_response = await client.get(image_url)
                with open(output_path, 'wb') as f:
                    f.write(img_response.content)

            print(f"  ✅ Immagine scena {scene.id} salvata")
            return True

        except Exception as e:
            print(f"  ❌ Errore immagine scena {scene.id}: {e}")
            return False

    async def generate_audio(self, scene: Scene, output_path: Path) -> float:
        """Genera audio narrazione con OpenAI TTS"""
        try:
            print(f"  Generando audio scena {scene.id}...")
            response = await self.client.audio.speech.create(
                model="tts-1-hd",
                voice="alloy",  # Voce neutra, migliore per italiano
                input=scene.narration,
                speed=0.85  # Più lento per bambini, migliore pronuncia italiana
            )

            response.stream_to_file(str(output_path))

            # Calcola durata audio con ffprobe
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'default=noprint_wrappers=1:nokey=1', str(output_path)],
                capture_output=True, text=True
            )
            duration = float(result.stdout.strip())

            print(f"  ✅ Audio scena {scene.id} ({duration:.1f}s)")
            return duration

        except Exception as e:
            print(f"  ❌ Errore audio scena {scene.id}: {e}")
            return 5.0  # Default duration

    def create_subtitle_file(self, scenes: List[Scene], output_path: Path):
        """Crea file sottotitoli SRT"""
        srt_content = []
        current_time = 0.0

        for i, scene in enumerate(scenes, 1):
            start_time = current_time
            end_time = current_time + scene.duration

            # Formatta tempo SRT (HH:MM:SS,mmm)
            start_str = self._format_srt_time(start_time)
            end_str = self._format_srt_time(end_time)

            # Dividi narrazione in righe da max 50 caratteri
            text = self._wrap_text(scene.narration, 50)

            srt_content.append(f"{i}")
            srt_content.append(f"{start_str} --> {end_str}")
            srt_content.append(text)
            srt_content.append("")

            current_time = end_time

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(srt_content))

        print(f"✅ Sottotitoli creati: {output_path}")

    def _format_srt_time(self, seconds: float) -> str:
        """Formatta secondi in formato SRT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _wrap_text(self, text: str, max_width: int) -> str:
        """Divide testo in righe"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0

        for word in words:
            if current_length + len(word) + 1 <= max_width:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)

        if current_line:
            lines.append(' '.join(current_line))

        return '\n'.join(lines)

    def assemble_video(self, scenes: List[Scene], output_path: Path):
        """Assembla il video finale con ffmpeg"""
        print("\n🎬 Assemblando video finale...")

        # Crea file lista per concat
        concat_file = self.output_dir / "concat_list.txt"

        # Crea video per ogni scena (immagine + audio)
        scene_videos = []
        for scene in scenes:
            scene_video = self.output_dir / f"scene_{scene.id:02d}.mp4"
            scene_videos.append(scene_video)

            img_path = self.output_dir / f"image_{scene.id:02d}.png"
            audio_path = self.output_dir / f"audio_{scene.id:02d}.mp3"

            # Crea video da immagine + audio con Ken Burns effect (zoom lento)
            cmd = [
                'ffmpeg', '-y',
                '-loop', '1',
                '-i', str(img_path),
                '-i', str(audio_path),
                '-c:v', 'libx264',
                '-tune', 'stillimage',
                '-c:a', 'aac',
                '-b:a', '192k',
                '-pix_fmt', 'yuv420p',
                '-vf', f'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,zoompan=z=\'min(zoom+0.0005,1.15)\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d={int(scene.duration*30)}:s=1920x1080:fps=30',
                '-shortest',
                str(scene_video)
            ]

            print(f"  Creando video scena {scene.id}...")
            subprocess.run(cmd, capture_output=True)

        # Crea file concat
        with open(concat_file, 'w') as f:
            for video in scene_videos:
                f.write(f"file '{video}'\n")

        # Concat tutti i video
        temp_video = self.output_dir / "temp_concat.mp4"
        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(concat_file),
            '-c', 'copy',
            str(temp_video)
        ]
        subprocess.run(cmd, capture_output=True)

        if self.include_subtitles:
            # Aggiungi sottotitoli
            srt_path = self.output_dir / "subtitles.srt"
            cmd = [
                'ffmpeg', '-y',
                '-i', str(temp_video),
                '-vf', f"subtitles={srt_path}:force_style='FontName=Arial,FontSize=24,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=3,Outline=2,Shadow=1'",
                '-c:a', 'copy',
                str(output_path)
            ]
            subprocess.run(cmd, capture_output=True)
        else:
            # Senza sottotitoli - usa direttamente il video concatenato
            import shutil
            shutil.move(str(temp_video), str(output_path))
            temp_video = None  # Evita pulizia doppia

        # Pulizia file temporanei
        for video in scene_videos:
            video.unlink(missing_ok=True)
        if temp_video:
            temp_video.unlink(missing_ok=True)
        concat_file.unlink(missing_ok=True)

        print(f"✅ Video finale: {output_path}")

    async def generate_video(self) -> Path:
        """Genera il video completo"""
        print("\n" + "="*60)
        print("🦁 CyberLeo Video Generator 🎬")
        print("="*60)

        # 1. Crea scene
        print("\n📖 Creazione scene...")
        scenes = self.create_scenes_from_story()
        print(f"   {len(scenes)} scene create")

        # 2. Genera immagini (in parallelo)
        print("\n🎨 Generazione immagini DALL-E...")
        image_tasks = []
        for scene in scenes:
            img_path = self.output_dir / f"image_{scene.id:02d}.png"
            image_tasks.append(self.generate_image(scene, img_path))
        await asyncio.gather(*image_tasks)

        # 3. Genera audio (in parallelo)
        print("\n🎙️ Generazione audio TTS...")
        for scene in scenes:
            audio_path = self.output_dir / f"audio_{scene.id:02d}.mp3"
            duration = await self.generate_audio(scene, audio_path)
            scene.duration = duration + 0.5  # Aggiungi pausa tra scene

        # 4. Crea sottotitoli (se abilitati)
        if self.include_subtitles:
            print("\n📝 Creazione sottotitoli...")
            srt_path = self.output_dir / "subtitles.srt"
            self.create_subtitle_file(scenes, srt_path)
        else:
            print("\n📝 Sottotitoli disabilitati")

        # 5. Assembla video
        output_path = self.output_dir / "cyberleo_maschera_virtuale.mp4"
        self.assemble_video(scenes, output_path)

        # Calcola durata totale
        total_duration = sum(s.duration for s in scenes)
        print(f"\n{'='*60}")
        print(f"✅ VIDEO COMPLETATO!")
        print(f"📍 File: {output_path}")
        print(f"⏱️ Durata: {total_duration:.0f} secondi ({total_duration/60:.1f} minuti)")
        print(f"{'='*60}\n")

        return output_path

    async def generate_video_from_story(self, video_story) -> Path:
        """
        Genera video da una VideoStory dinamica

        Args:
            video_story: Oggetto con attributi scenes (lista di dict con narration e image_prompt)
                        e slug per il nome del file

        Returns:
            Path al video generato
        """
        print("\n" + "="*60)
        print("🦁 CyberLeo Video Generator 🎬")
        print(f"📖 Storia: {video_story.title}")
        print("="*60)

        # 1. Converti scene da VideoStory a oggetti Scene
        print("\n📖 Preparazione scene...")
        scenes = []
        for i, scene_data in enumerate(video_story.scenes, 1):
            # Usa il prompt direttamente se già contiene lo stile Pixar, altrimenti aggiungi BASE_STYLE
            image_prompt = scene_data['image_prompt']
            if not image_prompt.upper().startswith("PIXAR"):
                image_prompt = f"{self.BASE_STYLE}\nSCENE: {image_prompt}"

            scene = Scene(
                id=i,
                narration=scene_data['narration'],
                image_prompt=image_prompt
            )
            scenes.append(scene)
        print(f"   {len(scenes)} scene preparate")

        # 2. Genera immagini (in parallelo)
        print("\n🎨 Generazione immagini DALL-E...")
        image_tasks = []
        for scene in scenes:
            img_path = self.output_dir / f"image_{scene.id:02d}.png"
            image_tasks.append(self.generate_image(scene, img_path))
        await asyncio.gather(*image_tasks)

        # 3. Genera audio
        print("\n🎙️ Generazione audio TTS...")
        for scene in scenes:
            audio_path = self.output_dir / f"audio_{scene.id:02d}.mp3"
            duration = await self.generate_audio(scene, audio_path)
            scene.duration = duration + 0.5

        # 4. Crea sottotitoli (se abilitati)
        if self.include_subtitles:
            print("\n📝 Creazione sottotitoli...")
            srt_path = self.output_dir / "subtitles.srt"
            self.create_subtitle_file(scenes, srt_path)
        else:
            print("\n📝 Sottotitoli disabilitati")

        # 5. Assembla video
        output_path = self.output_dir / f"cyberleo_{video_story.slug}.mp4"
        self.assemble_video(scenes, output_path)

        # Calcola durata totale
        total_duration = sum(s.duration for s in scenes)
        print(f"\n{'='*60}")
        print(f"✅ VIDEO COMPLETATO!")
        print(f"📍 File: {output_path}")
        print(f"⏱️ Durata: {total_duration:.0f} secondi ({total_duration/60:.1f} minuti)")
        print(f"{'='*60}\n")

        return output_path


async def main():
    generator = CyberLeoVideoGenerator()
    await generator.generate_video()


# ============================================================
# NUOVO: Generazione video da storie esistenti
# ============================================================

import re
import tempfile

# Path base per le storie CyberLeo
STORIES_BASE_PATH = Path("/home/sysadmin/cyberleo-website/frontend/public/uploads/stories")


def get_audio_duration(audio_path: Path) -> float:
    """Get duration of an audio file in seconds using ffprobe."""
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(audio_path)
        ], capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"Error getting duration for {audio_path}: {e}")
        return 0.0


def clean_text_for_subtitles(text: str) -> str:
    """Clean markdown and emojis from text for subtitles."""
    # Remove markdown headers
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    # Remove bullet points
    text = re.sub(r'^\s*[\*\-]\s*', '', text, flags=re.MULTILINE)
    # Remove emojis
    emoji_pattern = re.compile("["
        u"\U0001F600-\U0001F64F"
        u"\U0001F300-\U0001F5FF"
        u"\U0001F680-\U0001F6FF"
        u"\U0001F1E0-\U0001F1FF"
        u"\U00002702-\U000027B0"
        u"\U000024C2-\U0001F251"
        u"\U0001f926-\U0001f937"
        u"\U00010000-\U0010ffff"
        u"\u2640-\u2642"
        u"\u2600-\u2B55"
        u"\u200d"
        u"\u23cf"
        u"\u23e9"
        u"\u231a"
        u"\ufe0f"
        u"\u3030"
        "]+", flags=re.UNICODE)
    text = emoji_pattern.sub('', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def format_srt_time(seconds: float) -> str:
    """Format seconds to SRT time format: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt_from_story(pages: List, durations: List[float], output_path: Path) -> None:
    """Generate SRT subtitle file from pages and durations."""
    srt_content = []
    current_time = 0.0

    for i, (page, duration) in enumerate(zip(pages, durations), 1):
        text = clean_text_for_subtitles(page['text'])

        # Split into max 2 lines of 80 chars
        words = text.split()
        if len(words) > 0:
            mid = len(words) // 2
            line1 = ' '.join(words[:mid]) if mid > 0 else ' '.join(words)
            line2 = ' '.join(words[mid:]) if mid > 0 and mid < len(words) else ''

            # Truncate if too long
            if len(line1) > 80:
                line1 = line1[:77] + '...'
            if len(line2) > 80:
                line2 = line2[:77] + '...'

            subtitle_text = line1 + ('\n' + line2 if line2 else '')
        else:
            subtitle_text = text

        start_time = format_srt_time(current_time)
        end_time = format_srt_time(current_time + duration)

        srt_content.append(f"{i}\n{start_time} --> {end_time}\n{subtitle_text}\n")
        current_time += duration

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(srt_content))

    print(f"✅ SRT generato: {output_path}")


def generate_video_from_existing_story(story_slug: str, include_subtitles: bool = True) -> Path:
    """
    Genera un video da una storia CyberLeo esistente.
    Usa le immagini e gli audio già generati.

    Args:
        story_slug: Lo slug della storia (nome cartella)
        include_subtitles: Se includere i sottotitoli nel video

    Returns:
        Path al video generato
    """
    story_path = STORIES_BASE_PATH / story_slug
    manifest_path = story_path / "manifest.json"

    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest non trovato: {manifest_path}")

    print("\n" + "="*60)
    print("🦁 CyberLeo Video Generator (da Storia Esistente) 🎬")
    print("="*60)
    print(f"📂 Storia: {story_slug}")

    # Load manifest
    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    pages = manifest['pages']
    total_pages = len(pages)
    print(f"📖 Pagine: {total_pages}")

    # Get audio durations
    print("\n⏱️ Analisi durate audio...")
    durations = []
    for page in pages:
        audio_path = story_path / page['audio_file']
        if audio_path.exists():
            duration = get_audio_duration(audio_path)
            durations.append(duration)
            print(f"   Pagina {page['page_number']}: {duration:.2f}s")
        else:
            print(f"   ⚠️ Audio mancante: {audio_path}")
            durations.append(5.0)

    total_duration = sum(durations)
    print(f"\n📊 Durata totale: {total_duration:.1f}s ({total_duration/60:.1f} minuti)")

    # Create temp directory
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Generate SRT subtitles
        if include_subtitles:
            print("\n📝 Generazione sottotitoli...")
            srt_path = tmpdir / "subtitles.srt"
            generate_srt_from_story(pages, durations, srt_path)

        # Create audio concat list
        print("\n🎵 Concatenazione audio...")
        audio_list_path = tmpdir / "audio_list.txt"
        with open(audio_list_path, 'w') as f:
            for page in pages:
                audio_path = story_path / page['audio_file']
                f.write(f"file '{audio_path}'\n")

        # Concatenate audio
        combined_audio_path = tmpdir / "combined_audio.mp3"
        subprocess.run([
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(audio_list_path),
            '-c', 'copy', str(combined_audio_path)
        ], check=True, capture_output=True)
        print(f"✅ Audio combinato: {combined_audio_path}")

        # Build ffmpeg command for video
        print("\n🎬 Generazione video...")

        # Create input list for images with durations
        filter_parts = []
        input_parts = []

        for i, (page, duration) in enumerate(zip(pages, durations)):
            image_path = story_path / page['image_file']
            if not image_path.exists():
                image_path = story_path / "cover.jpg"

            input_parts.extend(['-loop', '1', '-t', str(duration), '-i', str(image_path)])
            # Scale and pad to 1920x1080, add slight zoom effect
            filter_parts.append(
                f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
                f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,"
                f"setsar=1[v{i}]"
            )

        # Concatenate all video streams
        concat_inputs = ''.join([f"[v{i}]" for i in range(total_pages)])
        filter_parts.append(f"{concat_inputs}concat=n={total_pages}:v=1:a=0[outv]")

        filter_complex = ';'.join(filter_parts)

        # Output path
        output_path = story_path / "video.mp4"

        # Build ffmpeg command
        ffmpeg_cmd = ['ffmpeg', '-y']
        ffmpeg_cmd.extend(input_parts)
        ffmpeg_cmd.extend(['-i', str(combined_audio_path)])

        if include_subtitles:
            # Burn subtitles with better styling
            srt_escaped = str(srt_path).replace("'", r"\'").replace(":", r"\:")
            subtitle_style = (
                "FontSize=28,FontName=Arial,PrimaryColour=&HFFFFFF,"
                "OutlineColour=&H000000,BackColour=&H80000000,"
                "Outline=2,Shadow=1,MarginV=40"
            )
            filter_complex_with_subs = filter_complex.replace(
                '[outv]',
                f"[tempv];[tempv]subtitles='{srt_escaped}':force_style='{subtitle_style}'[outv]"
            )
            ffmpeg_cmd.extend(['-filter_complex', filter_complex_with_subs])
        else:
            ffmpeg_cmd.extend(['-filter_complex', filter_complex])

        ffmpeg_cmd.extend([
            '-map', '[outv]',
            '-map', f'{total_pages}:a',
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',
            str(output_path)
        ])

        print("   Esecuzione ffmpeg...")
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print(f"❌ Errore ffmpeg: {result.stderr[-1000:]}")
            raise RuntimeError(f"FFmpeg fallito")

        # Get video size
        video_size = output_path.stat().st_size / (1024 * 1024)

        print(f"\n{'='*60}")
        print(f"✅ VIDEO GENERATO CON SUCCESSO!")
        print(f"{'='*60}")
        print(f"📍 File: {output_path}")
        print(f"📊 Dimensione: {video_size:.1f} MB")
        print(f"⏱️ Durata: {total_duration:.0f}s ({total_duration/60:.1f} minuti)")
        print(f"{'='*60}\n")

        return output_path


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Se viene passato uno slug, genera video da storia esistente
        story_slug = sys.argv[1]
        no_subs = '--no-subtitles' in sys.argv
        generate_video_from_existing_story(story_slug, include_subtitles=not no_subs)
    else:
        # Altrimenti usa il generatore originale (richiede OpenAI)
        asyncio.run(main())
