"""
Story Manifest Module
Gestisce il tracking preciso dell'allineamento tra pagine, audio e immagini.
Ogni storia ha un manifest.json che mappa esattamente il contenuto.
"""
import json
import hashlib
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
from datetime import datetime
from config import config

logger = logging.getLogger(__name__)


@dataclass
class PageManifest:
    """Manifest di una singola pagina"""
    page_number: int
    text: str
    text_hash: str  # Hash del testo per verifica rapida
    text_preview: str  # Prime 100 caratteri per debug
    audio_file: str  # Nome file audio (es: audio_1.mp3)
    image_file: str  # Nome file immagine (es: scene_1.jpg)
    image_prompt: str  # Prompt usato per generare l'immagine
    audio_generated: bool = False
    image_generated: bool = False


@dataclass
class StoryManifest:
    """Manifest completo di una storia"""
    slug: str
    title: str
    created_at: str
    total_pages: int
    pages: List[PageManifest] = field(default_factory=list)
    version: str = "1.0"

    def to_dict(self) -> dict:
        """Converte in dizionario per JSON"""
        return {
            "slug": self.slug,
            "title": self.title,
            "created_at": self.created_at,
            "total_pages": self.total_pages,
            "version": self.version,
            "pages": [asdict(p) for p in self.pages]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StoryManifest":
        """Crea da dizionario JSON"""
        pages = [PageManifest(**p) for p in data.get("pages", [])]
        return cls(
            slug=data["slug"],
            title=data["title"],
            created_at=data["created_at"],
            total_pages=data["total_pages"],
            pages=pages,
            version=data.get("version", "1.0")
        )


class ManifestManager:
    """Gestisce la creazione, salvataggio e verifica dei manifest"""

    @staticmethod
    def compute_text_hash(text: str) -> str:
        """Calcola hash MD5 del testo per verifica rapida"""
        # Normalizza il testo (rimuovi spazi extra, lowercase)
        normalized = " ".join(text.lower().split())
        return hashlib.md5(normalized.encode()).hexdigest()[:16]

    @staticmethod
    def get_text_preview(text: str, max_length: int = 100) -> str:
        """Estrae preview del testo per debug"""
        clean = " ".join(text.split())[:max_length]
        return clean + "..." if len(text) > max_length else clean

    def create_manifest(
        self,
        slug: str,
        title: str,
        pages: List[str],
        scenes: List = None
    ) -> StoryManifest:
        """
        Crea un manifest per una nuova storia.

        Args:
            slug: Slug della storia
            title: Titolo della storia
            pages: Lista dei testi delle pagine
            scenes: Lista delle scene con image_prompt (opzionale)
        """
        manifest = StoryManifest(
            slug=slug,
            title=title,
            created_at=datetime.now().isoformat(),
            total_pages=len(pages)
        )

        for i, text in enumerate(pages, 1):
            # Trova il prompt immagine corrispondente
            image_prompt = ""
            if scenes:
                for scene in scenes:
                    scene_num = scene.scene_number if hasattr(scene, 'scene_number') else scene.get('scene_number', 0)
                    if scene_num == i:
                        image_prompt = scene.image_prompt if hasattr(scene, 'image_prompt') else scene.get('image_prompt', '')
                        break

            page_manifest = PageManifest(
                page_number=i,
                text=text,
                text_hash=self.compute_text_hash(text),
                text_preview=self.get_text_preview(text),
                audio_file=f"audio_{i}.mp3",
                image_file=f"scene_{i}.jpg",
                image_prompt=image_prompt,
                audio_generated=False,
                image_generated=False
            )
            manifest.pages.append(page_manifest)

        return manifest

    def save_manifest(self, manifest: StoryManifest) -> Path:
        """Salva il manifest su disco"""
        story_dir = config.CYBERLEO_UPLOADS_DIR / manifest.slug
        story_dir.mkdir(parents=True, exist_ok=True)

        manifest_path = story_dir / "manifest.json"

        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest.to_dict(), f, ensure_ascii=False, indent=2)

        logger.info(f"📋 Manifest salvato: {manifest_path}")
        return manifest_path

    def load_manifest(self, slug: str) -> Optional[StoryManifest]:
        """Carica manifest da disco"""
        manifest_path = config.CYBERLEO_UPLOADS_DIR / slug / "manifest.json"

        if not manifest_path.exists():
            logger.warning(f"Manifest non trovato: {manifest_path}")
            return None

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return StoryManifest.from_dict(data)
        except Exception as e:
            logger.error(f"Errore caricamento manifest: {e}")
            return None

    def update_manifest_status(
        self,
        slug: str,
        page_number: int,
        audio_generated: bool = None,
        image_generated: bool = None
    ):
        """Aggiorna lo stato di generazione nel manifest"""
        manifest = self.load_manifest(slug)
        if not manifest:
            return

        for page in manifest.pages:
            if page.page_number == page_number:
                if audio_generated is not None:
                    page.audio_generated = audio_generated
                if image_generated is not None:
                    page.image_generated = image_generated
                break

        self.save_manifest(manifest)

    def verify_alignment(self, slug: str) -> Dict:
        """
        Verifica l'allineamento tra manifest e file su disco.

        Returns:
            Dict con risultati verifica:
            - aligned: bool
            - misaligned_pages: List[int]
            - missing_audio: List[int]
            - missing_images: List[int]
            - details: List[str]
        """
        result = {
            "aligned": True,
            "misaligned_pages": [],
            "missing_audio": [],
            "missing_images": [],
            "orphan_audio": [],
            "orphan_images": [],
            "details": []
        }

        manifest = self.load_manifest(slug)
        if not manifest:
            result["aligned"] = False
            result["details"].append("Manifest non trovato")
            return result

        story_dir = config.CYBERLEO_UPLOADS_DIR / slug

        # Trova tutti i file audio e immagini esistenti
        existing_audio = set()
        existing_images = set()

        for f in story_dir.glob("audio_*.mp3"):
            try:
                num = int(f.stem.replace("audio_", ""))
                existing_audio.add(num)
            except ValueError:
                pass

        for f in story_dir.glob("scene_*.jpg"):
            try:
                num = int(f.stem.replace("scene_", ""))
                existing_images.add(num)
            except ValueError:
                pass

        expected_pages = set(range(1, manifest.total_pages + 1))

        # Verifica audio mancanti
        missing_audio = expected_pages - existing_audio
        if missing_audio:
            result["missing_audio"] = sorted(missing_audio)
            result["aligned"] = False
            result["details"].append(f"Audio mancanti: {sorted(missing_audio)}")

        # Verifica immagini mancanti
        missing_images = expected_pages - existing_images
        if missing_images:
            result["missing_images"] = sorted(missing_images)
            result["aligned"] = False
            result["details"].append(f"Immagini mancanti: {sorted(missing_images)}")

        # Verifica file orfani (esistono ma non nel manifest)
        orphan_audio = existing_audio - expected_pages
        if orphan_audio:
            result["orphan_audio"] = sorted(orphan_audio)
            result["details"].append(f"Audio orfani: {sorted(orphan_audio)}")

        orphan_images = existing_images - expected_pages
        if orphan_images:
            result["orphan_images"] = sorted(orphan_images)
            result["details"].append(f"Immagini orfane: {sorted(orphan_images)}")

        # Log risultato
        if result["aligned"]:
            logger.info(f"✅ Allineamento verificato per {slug}")
        else:
            logger.warning(f"❌ Disallineamento rilevato per {slug}: {result['details']}")

        return result


class AlignmentRepairTool:
    """Strumento per riparare storie disallineate"""

    def __init__(self, audio_handler=None, image_handler=None):
        self.audio_handler = audio_handler
        self.image_handler = image_handler
        self.manifest_manager = ManifestManager()

    async def repair_story(self, slug: str) -> Dict:
        """
        Ripara una storia disallineata rigenerando i componenti mancanti.

        Returns:
            Dict con risultati riparazione
        """
        result = {
            "success": False,
            "audio_regenerated": [],
            "images_regenerated": [],
            "errors": []
        }

        manifest = self.manifest_manager.load_manifest(slug)
        if not manifest:
            result["errors"].append("Manifest non trovato - impossibile riparare")
            return result

        alignment = self.manifest_manager.verify_alignment(slug)

        # Rigenera audio mancanti
        if alignment["missing_audio"] and self.audio_handler:
            for page_num in alignment["missing_audio"]:
                page = next((p for p in manifest.pages if p.page_number == page_num), None)
                if page:
                    logger.info(f"🎤 Rigenerazione audio pagina {page_num}...")
                    try:
                        audio_path = await self.audio_handler.generate_single_audio(
                            slug, page_num, page.text
                        )
                        if audio_path:
                            result["audio_regenerated"].append(page_num)
                            self.manifest_manager.update_manifest_status(
                                slug, page_num, audio_generated=True
                            )
                    except Exception as e:
                        result["errors"].append(f"Errore audio pagina {page_num}: {e}")

        # Rigenera immagini mancanti
        if alignment["missing_images"] and self.image_handler:
            for page_num in alignment["missing_images"]:
                page = next((p for p in manifest.pages if p.page_number == page_num), None)
                if page and page.image_prompt:
                    logger.info(f"🎨 Rigenerazione immagine scena {page_num}...")
                    try:
                        # Crea oggetto scene-like
                        scene = {"scene_number": page_num, "image_prompt": page.image_prompt}
                        image_path = await self.image_handler.generate_single_scene_image(
                            slug, scene
                        )
                        if image_path:
                            result["images_regenerated"].append(page_num)
                            self.manifest_manager.update_manifest_status(
                                slug, page_num, image_generated=True
                            )
                    except Exception as e:
                        result["errors"].append(f"Errore immagine scena {page_num}: {e}")

        # Rimuovi file orfani
        story_dir = config.CYBERLEO_UPLOADS_DIR / slug

        for orphan_num in alignment.get("orphan_audio", []):
            orphan_path = story_dir / f"audio_{orphan_num}.mp3"
            if orphan_path.exists():
                orphan_path.unlink()
                logger.info(f"🗑️ Rimosso audio orfano: audio_{orphan_num}.mp3")

        for orphan_num in alignment.get("orphan_images", []):
            orphan_path = story_dir / f"scene_{orphan_num}.jpg"
            if orphan_path.exists():
                orphan_path.unlink()
                logger.info(f"🗑️ Rimossa immagine orfana: scene_{orphan_num}.jpg")

        # Verifica finale
        final_alignment = self.manifest_manager.verify_alignment(slug)
        result["success"] = final_alignment["aligned"]

        return result

    async def create_manifest_for_existing_story(
        self,
        slug: str,
        content: str,
        title: str,
        scenes: List = None
    ) -> Optional[StoryManifest]:
        """
        Crea un manifest per una storia esistente che non ne ha uno.
        Usa lo stesso algoritmo di splitting per garantire consistenza.
        """
        from story_validator import StoryValidator

        validator = StoryValidator()
        pages = validator.split_content_into_pages(content)

        manifest = self.manifest_manager.create_manifest(
            slug=slug,
            title=title,
            pages=pages,
            scenes=scenes
        )

        # Verifica quali file esistono già
        story_dir = config.CYBERLEO_UPLOADS_DIR / slug

        for page in manifest.pages:
            audio_path = story_dir / page.audio_file
            image_path = story_dir / page.image_file
            page.audio_generated = audio_path.exists()
            page.image_generated = image_path.exists()

        self.manifest_manager.save_manifest(manifest)
        return manifest


async def diagnose_story(slug: str):
    """Utility per diagnosticare una storia esistente"""
    print(f"\n{'='*60}")
    print(f"📋 DIAGNOSI STORIA: {slug}")
    print(f"{'='*60}\n")

    manager = ManifestManager()
    manifest = manager.load_manifest(slug)

    if not manifest:
        print("❌ Manifest non trovato!")
        print("   Esegui: python story_manifest.py --create <slug>")
        return

    print(f"📖 Titolo: {manifest.title}")
    print(f"📅 Creato: {manifest.created_at}")
    print(f"📄 Pagine: {manifest.total_pages}")
    print()

    # Verifica allineamento
    alignment = manager.verify_alignment(slug)

    if alignment["aligned"]:
        print("✅ ALLINEAMENTO: CORRETTO")
    else:
        print("❌ ALLINEAMENTO: PROBLEMI RILEVATI")
        for detail in alignment["details"]:
            print(f"   - {detail}")

    print()
    print("📄 DETTAGLIO PAGINE:")
    print("-" * 60)

    for page in manifest.pages:
        audio_icon = "🎤✓" if page.audio_generated else "🎤✗"
        image_icon = "🖼️✓" if page.image_generated else "🖼️✗"
        print(f"  Pag {page.page_number:2d}: {audio_icon} {image_icon} | {page.text_preview}")

    print()


if __name__ == "__main__":
    import asyncio
    import sys

    if len(sys.argv) > 1:
        slug = sys.argv[1]
        asyncio.run(diagnose_story(slug))
    else:
        print("Usage: python story_manifest.py <story-slug>")
        print("       python story_manifest.py --list")
