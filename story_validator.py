"""
Story Validator Module
Sistema di validazione, correzione e pubblicazione per le storie CyberLeo.
Garantisce allineamento tra pagine, audio e immagini prima della pubblicazione.
Include sistema di manifest per tracciare esattamente il contenuto di ogni pagina.
"""
import asyncio
import logging
import re
import shutil
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from config import config
from story_manifest import ManifestManager, StoryManifest, AlignmentRepairTool

logger = logging.getLogger(__name__)


@dataclass
class PageContent:
    """Rappresenta una singola pagina della storia con i suoi componenti"""
    page_number: int
    text: str
    audio_path: Optional[str] = None
    image_path: Optional[str] = None
    audio_exists: bool = False
    image_exists: bool = False


@dataclass
class ValidationResult:
    """Risultato della validazione"""
    valid: bool = False
    can_publish: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    corrections_made: List[str] = field(default_factory=list)
    stats: Dict = field(default_factory=dict)
    pages: List[PageContent] = field(default_factory=list)


class StoryValidator:
    """
    Validatore e correttore per storie CyberLeo.

    Workflow:
    1. Divide il contenuto in pagine
    2. Crea manifest per tracciare esattamente ogni pagina
    3. Verifica che ogni pagina abbia:
       - Testo del racconto
       - Immagine contestuale
       - Audio della narrazione
    4. Se mancano componenti, tenta di rigenerarli
    5. Solo se tutto è allineato, permette la pubblicazione
    """

    # Threshold minimo caratteri per considerare una pagina valida
    MIN_PAGE_LENGTH = 50
    # Massimo tentativi di rigenerazione
    MAX_RETRY_ATTEMPTS = 3

    def __init__(self, audio_handler=None, image_handler=None):
        self.audio_handler = audio_handler
        self.image_handler = image_handler
        self.manifest_manager = ManifestManager()

    def split_content_into_pages(self, content: str) -> List[str]:
        """
        Divide il contenuto della storia in pagine.

        IMPORTANTE: Questo metodo definisce lo standard di divisione che
        DEVE essere usato sia per le immagini che per l'audio.
        """
        if not content:
            return []

        # Dividi per sezioni markdown o paragrafi significativi
        sections = re.split(r'(?=##\s)|(?=\n\n(?=[A-Z"🦁✨]))', content)
        sections = [s.strip() for s in sections if s.strip() and len(s.strip()) > self.MIN_PAGE_LENGTH]

        final_pages = []
        for section in sections:
            # Se la sezione è troppo lunga, dividila ulteriormente
            if len(section) > 800:
                paragraphs = section.split('\n\n')
                current_page = ''
                for para in paragraphs:
                    if len(current_page) + len(para) > 600:
                        if current_page.strip() and len(current_page.strip()) > self.MIN_PAGE_LENGTH:
                            final_pages.append(current_page.strip())
                        current_page = para
                    else:
                        current_page += ('\n\n' if current_page else '') + para
                if current_page.strip() and len(current_page.strip()) > self.MIN_PAGE_LENGTH:
                    final_pages.append(current_page.strip())
            else:
                final_pages.append(section)

        # Fallback: se troppo poche pagine, dividi per parole
        if len(final_pages) < 3 and content:
            words = content.split()
            words_per_page = max(100, len(words) // 5)
            final_pages = []
            for i in range(0, len(words), words_per_page):
                page = ' '.join(words[i:i + words_per_page])
                if page.strip() and len(page.strip()) > self.MIN_PAGE_LENGTH:
                    final_pages.append(page.strip())

        return final_pages

    async def validate_story(
        self,
        story,
        slug: str,
        cover_image_path: Optional[str],
        scene_images: List[str],
        audio_files: List[str],
        auto_correct: bool = True
    ) -> ValidationResult:
        """
        Valida una storia CyberLeo e opzionalmente corregge i problemi.

        Args:
            story: CyberLeoStory object
            slug: Slug della storia
            cover_image_path: Path dell'immagine di copertina
            scene_images: Lista dei path delle immagini delle scene
            audio_files: Lista dei path dei file audio
            auto_correct: Se True, tenta di correggere automaticamente i problemi

        Returns:
            ValidationResult con stato validazione e dettagli
        """
        result = ValidationResult()

        # 1. Dividi il contenuto in pagine (standard definitivo)
        pages_text = self.split_content_into_pages(story.content)
        num_pages = len(pages_text)

        logger.info(f"📖 Storia divisa in {num_pages} pagine")

        # 1.5 Crea e salva il manifest per tracciare l'allineamento
        manifest = self.manifest_manager.create_manifest(
            slug=slug,
            title=story.title,
            pages=pages_text,
            scenes=story.scenes if hasattr(story, 'scenes') else None
        )
        self.manifest_manager.save_manifest(manifest)
        logger.info(f"📋 Manifest creato per {slug}")

        # 2. Crea struttura PageContent per ogni pagina
        for i, text in enumerate(pages_text, 1):
            page = PageContent(
                page_number=i,
                text=text,
                audio_path=f"/uploads/stories/{slug}/audio_{i}.mp3",
                image_path=f"/uploads/stories/{slug}/scene_{i}.jpg"
            )
            result.pages.append(page)

        # 3. Verifica esistenza file su disco
        story_dir = config.CYBERLEO_UPLOADS_DIR / slug

        for page in result.pages:
            # Verifica audio
            audio_file = story_dir / f"audio_{page.page_number}.mp3"
            page.audio_exists = audio_file.exists()

            # Verifica immagine
            image_file = story_dir / f"scene_{page.page_number}.jpg"
            page.image_exists = image_file.exists()

        # 4. Verifica copertina
        cover_exists = False
        if cover_image_path:
            cover_file = story_dir / "cover.jpg"
            cover_exists = cover_file.exists()

        # 5. Raccogli statistiche
        pages_with_audio = sum(1 for p in result.pages if p.audio_exists)
        pages_with_image = sum(1 for p in result.pages if p.image_exists)

        result.stats = {
            'total_pages': num_pages,
            'pages_with_audio': pages_with_audio,
            'pages_with_image': pages_with_image,
            'cover_exists': cover_exists,
            'audio_complete': pages_with_audio == num_pages,
            'images_complete': pages_with_image == num_pages
        }

        # 6. Identifica problemi
        missing_audio = [p.page_number for p in result.pages if not p.audio_exists]
        missing_images = [p.page_number for p in result.pages if not p.image_exists]

        if not cover_exists:
            result.errors.append("Cover image mancante")

        if missing_audio:
            result.errors.append(f"Audio mancante per pagine: {missing_audio}")

        if missing_images:
            result.warnings.append(f"Immagini mancanti per pagine: {missing_images}")

        # 7. Tentativo di auto-correzione
        if auto_correct and (missing_audio or missing_images or not cover_exists):
            logger.info("🔧 Avvio auto-correzione...")

            # Correggi audio mancanti
            if missing_audio and self.audio_handler:
                corrected_audio = await self._regenerate_missing_audio(
                    slug, result.pages, missing_audio
                )
                if corrected_audio:
                    result.corrections_made.append(
                        f"Rigenerati {len(corrected_audio)} file audio: pagine {corrected_audio}"
                    )
                    # Aggiorna stato
                    for page_num in corrected_audio:
                        for p in result.pages:
                            if p.page_number == page_num:
                                p.audio_exists = True

            # Correggi immagini mancanti
            if missing_images and self.image_handler and story.scenes:
                corrected_images = await self._regenerate_missing_images(
                    slug, story.scenes, missing_images
                )
                if corrected_images:
                    result.corrections_made.append(
                        f"Rigenerate {len(corrected_images)} immagini: scene {corrected_images}"
                    )
                    for page_num in corrected_images:
                        for p in result.pages:
                            if p.page_number == page_num:
                                p.image_exists = True

            # Correggi cover mancante
            if not cover_exists:
                cover_corrected = await self._fix_cover_image(slug, story_dir)
                if cover_corrected:
                    result.corrections_made.append("Cover image ripristinata da scene_1")
                    cover_exists = True

        # 8. Ricalcola statistiche dopo correzioni
        pages_with_audio = sum(1 for p in result.pages if p.audio_exists)
        pages_with_image = sum(1 for p in result.pages if p.image_exists)

        result.stats.update({
            'pages_with_audio': pages_with_audio,
            'pages_with_image': pages_with_image,
            'cover_exists': cover_exists,
            'audio_complete': pages_with_audio == num_pages,
            'images_complete': pages_with_image == num_pages
        })

        # 9. Determina se la storia può essere pubblicata
        # Requisiti minimi:
        # - Cover presente
        # - TUTTI gli audio presenti (obbligatorio per l'esperienza utente)
        # - Almeno 80% delle immagini presenti (tolleranza per errori DALL-E)

        audio_ok = pages_with_audio == num_pages
        images_ok = pages_with_image >= (num_pages * 0.8)  # 80% tolleranza

        result.valid = audio_ok and cover_exists
        result.can_publish = result.valid and images_ok

        if not result.can_publish:
            if not audio_ok:
                result.errors.append(
                    f"Audio incompleto: {pages_with_audio}/{num_pages} - pubblicazione bloccata"
                )
            if not cover_exists:
                result.errors.append("Cover mancante - pubblicazione bloccata")
            if not images_ok:
                result.warnings.append(
                    f"Immagini incomplete: {pages_with_image}/{num_pages} (minimo 80%)"
                )

        # Log riepilogo
        status = "✅ VALIDA" if result.can_publish else "❌ NON VALIDA"
        logger.info(
            f"📊 Validazione {slug}: {status} | "
            f"cover={'✓' if cover_exists else '✗'}, "
            f"audio={pages_with_audio}/{num_pages}, "
            f"images={pages_with_image}/{num_pages}"
        )

        return result

    async def _regenerate_missing_audio(
        self,
        slug: str,
        pages: List[PageContent],
        missing_pages: List[int]
    ) -> List[int]:
        """Rigenera i file audio mancanti"""
        if not self.audio_handler:
            logger.warning("AudioHandler non disponibile per rigenerazione")
            return []

        regenerated = []
        story_dir = config.CYBERLEO_UPLOADS_DIR / slug
        story_dir.mkdir(parents=True, exist_ok=True)

        for page_num in missing_pages:
            # Trova il testo della pagina
            page = next((p for p in pages if p.page_number == page_num), None)
            if not page:
                continue

            logger.info(f"🎤 Rigenerazione audio pagina {page_num}...")

            try:
                # Genera audio singolo per questa pagina
                audio_path = await self.audio_handler.generate_single_audio(
                    slug, page_num, page.text
                )

                if audio_path:
                    regenerated.append(page_num)
                    logger.info(f"✅ Audio pagina {page_num} rigenerato")
                    # Aggiorna manifest
                    self.manifest_manager.update_manifest_status(
                        slug, page_num, audio_generated=True
                    )
                else:
                    logger.error(f"❌ Fallito audio pagina {page_num}")

            except Exception as e:
                logger.error(f"❌ Errore rigenerazione audio pagina {page_num}: {e}")

            # Rate limiting
            await asyncio.sleep(1)

        return regenerated

    async def _regenerate_missing_images(
        self,
        slug: str,
        scenes: list,
        missing_pages: List[int]
    ) -> List[int]:
        """Rigenera le immagini mancanti"""
        if not self.image_handler:
            logger.warning("ImageHandler non disponibile per rigenerazione")
            return []

        regenerated = []

        for page_num in missing_pages:
            # Trova la scena corrispondente
            scene = next(
                (s for s in scenes if s.scene_number == page_num),
                None
            )

            if not scene:
                logger.warning(f"Scena {page_num} non trovata per rigenerazione immagine")
                continue

            logger.info(f"🎨 Rigenerazione immagine scena {page_num}...")

            try:
                # Rigenera singola immagine
                image_path = await self.image_handler.generate_single_scene_image(
                    slug, scene
                )

                if image_path:
                    regenerated.append(page_num)
                    logger.info(f"✅ Immagine scena {page_num} rigenerata")
                    # Aggiorna manifest
                    self.manifest_manager.update_manifest_status(
                        slug, page_num, image_generated=True
                    )
                else:
                    logger.error(f"❌ Fallita immagine scena {page_num}")

            except Exception as e:
                logger.error(f"❌ Errore rigenerazione immagine scena {page_num}: {e}")

            # Rate limiting (DALL-E)
            await asyncio.sleep(2)

        return regenerated

    async def _fix_cover_image(self, slug: str, story_dir: Path) -> bool:
        """Tenta di ripristinare la cover image usando scene_1"""
        scene1_path = story_dir / "scene_1.jpg"
        cover_path = story_dir / "cover.jpg"

        if scene1_path.exists() and not cover_path.exists():
            try:
                shutil.copy(scene1_path, cover_path)
                logger.info(f"✅ Cover ripristinata da scene_1.jpg")
                return True
            except Exception as e:
                logger.error(f"❌ Errore copia cover: {e}")

        return False

    def generate_validation_report(self, result: ValidationResult, slug: str) -> str:
        """Genera un report dettagliato della validazione"""
        lines = [
            "=" * 60,
            f"📋 REPORT VALIDAZIONE STORIA: {slug}",
            "=" * 60,
            "",
            f"Stato: {'✅ PRONTA PER PUBBLICAZIONE' if result.can_publish else '❌ NON PUBBLICABILE'}",
            "",
            "📊 STATISTICHE:",
            f"   Pagine totali: {result.stats.get('total_pages', 0)}",
            f"   Audio presenti: {result.stats.get('pages_with_audio', 0)}/{result.stats.get('total_pages', 0)}",
            f"   Immagini presenti: {result.stats.get('pages_with_image', 0)}/{result.stats.get('total_pages', 0)}",
            f"   Cover: {'✓' if result.stats.get('cover_exists') else '✗'}",
            "",
        ]

        if result.errors:
            lines.append("❌ ERRORI CRITICI:")
            for error in result.errors:
                lines.append(f"   - {error}")
            lines.append("")

        if result.warnings:
            lines.append("⚠️ AVVISI:")
            for warning in result.warnings:
                lines.append(f"   - {warning}")
            lines.append("")

        if result.corrections_made:
            lines.append("🔧 CORREZIONI APPLICATE:")
            for correction in result.corrections_made:
                lines.append(f"   - {correction}")
            lines.append("")

        # Dettaglio pagine
        lines.append("📄 DETTAGLIO PAGINE:")
        for page in result.pages:
            audio_icon = "🎤✓" if page.audio_exists else "🎤✗"
            image_icon = "🖼️✓" if page.image_exists else "🖼️✗"
            text_preview = page.text[:50].replace('\n', ' ') + "..."
            lines.append(f"   Pagina {page.page_number}: {audio_icon} {image_icon} | {text_preview}")

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)


async def validate_existing_story(slug: str) -> ValidationResult:
    """
    Utility per validare una storia già esistente.
    Utile per debug e correzione manuale.
    """
    story_dir = config.CYBERLEO_UPLOADS_DIR / slug

    if not story_dir.exists():
        result = ValidationResult()
        result.errors.append(f"Directory storia non trovata: {story_dir}")
        return result

    validator = StoryValidator()
    manager = ManifestManager()

    # Verifica se esiste un manifest
    manifest = manager.load_manifest(slug)

    # Conta file esistenti
    audio_files = list(story_dir.glob("audio_*.mp3"))
    scene_images = list(story_dir.glob("scene_*.jpg"))
    cover_exists = (story_dir / "cover.jpg").exists()

    print(f"\n📁 Analisi directory: {story_dir}")
    print(f"   Manifest: {'✓' if manifest else '✗'}")
    print(f"   Audio files: {len(audio_files)}")
    print(f"   Scene images: {len(scene_images)}")
    print(f"   Cover: {'✓' if cover_exists else '✗'}")

    if manifest:
        print(f"\n📋 Dettagli Manifest:")
        print(f"   Titolo: {manifest.title}")
        print(f"   Pagine: {manifest.total_pages}")

        # Verifica allineamento
        alignment = manager.verify_alignment(slug)
        if alignment["aligned"]:
            print(f"   Allineamento: ✅ CORRETTO")
        else:
            print(f"   Allineamento: ❌ PROBLEMI")
            for detail in alignment["details"]:
                print(f"      - {detail}")

    return ValidationResult(
        stats={
            'audio_files': len(audio_files),
            'scene_images': len(scene_images),
            'cover_exists': cover_exists,
            'has_manifest': manifest is not None
        }
    )


async def repair_existing_story(slug: str) -> Dict:
    """
    Ripara una storia esistente rigenerando componenti mancanti.
    """
    from audio_handler import AudioHandler
    from image_handler import ImageHandler

    print(f"\n🔧 RIPARAZIONE STORIA: {slug}")
    print("=" * 60)

    manager = ManifestManager()
    manifest = manager.load_manifest(slug)

    if not manifest:
        print("❌ Manifest non trovato!")
        print("   Prima crea il manifest con --create-manifest")
        return {"success": False, "error": "No manifest"}

    # Verifica allineamento attuale
    alignment = manager.verify_alignment(slug)

    if alignment["aligned"]:
        print("✅ Storia già allineata, nessuna riparazione necessaria")
        return {"success": True, "repairs": []}

    print(f"🔍 Problemi rilevati:")
    for detail in alignment["details"]:
        print(f"   - {detail}")

    # Crea repair tool
    async with ImageHandler() as img_handler:
        audio_handler = AudioHandler()

        repair_tool = AlignmentRepairTool(
            audio_handler=audio_handler,
            image_handler=img_handler
        )

        result = await repair_tool.repair_story(slug)

        print(f"\n📊 Risultato riparazione:")
        if result["audio_regenerated"]:
            print(f"   🎤 Audio rigenerati: {result['audio_regenerated']}")
        if result["images_regenerated"]:
            print(f"   🖼️ Immagini rigenerate: {result['images_regenerated']}")
        if result["errors"]:
            print(f"   ❌ Errori: {result['errors']}")

        if result["success"]:
            print(f"\n✅ RIPARAZIONE COMPLETATA CON SUCCESSO")
        else:
            print(f"\n❌ RIPARAZIONE INCOMPLETA")

        return result


async def create_manifest_for_story(slug: str, content: str, title: str) -> bool:
    """
    Crea un manifest per una storia esistente che non ne ha uno.
    """
    print(f"\n📋 Creazione manifest per: {slug}")

    manager = ManifestManager()
    repair_tool = AlignmentRepairTool()

    manifest = await repair_tool.create_manifest_for_existing_story(
        slug=slug,
        content=content,
        title=title
    )

    if manifest:
        print(f"✅ Manifest creato: {manifest.total_pages} pagine")
        return True
    else:
        print(f"❌ Errore creazione manifest")
        return False


async def diagnose_all_stories():
    """Diagnostica tutte le storie CyberLeo"""
    print("\n" + "=" * 70)
    print("📊 DIAGNOSI COMPLETA STORIE CYBERLEO")
    print("=" * 70)

    story_dirs = list(config.CYBERLEO_UPLOADS_DIR.glob("cyberleo-*"))
    manager = ManifestManager()

    aligned_count = 0
    misaligned_count = 0
    no_manifest_count = 0

    for story_dir in sorted(story_dirs)[-10:]:  # Ultime 10
        slug = story_dir.name
        manifest = manager.load_manifest(slug)

        audio_count = len(list(story_dir.glob("audio_*.mp3")))
        scene_count = len(list(story_dir.glob("scene_*.jpg")))
        cover_exists = (story_dir / "cover.jpg").exists()

        if manifest:
            alignment = manager.verify_alignment(slug)
            if alignment["aligned"]:
                status = "✅"
                aligned_count += 1
            else:
                status = "❌"
                misaligned_count += 1
        else:
            status = "⚠️"
            no_manifest_count += 1

        print(f"{status} {slug[:50]:50s} | A:{audio_count:2d} I:{scene_count:2d} C:{'✓' if cover_exists else '✗'} M:{'✓' if manifest else '✗'}")

    print("\n" + "-" * 70)
    print(f"Totale: {len(story_dirs)} storie")
    print(f"  ✅ Allineate: {aligned_count}")
    print(f"  ❌ Disallineate: {misaligned_count}")
    print(f"  ⚠️ Senza manifest: {no_manifest_count}")


if __name__ == "__main__":
    import asyncio
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--diagnose-all":
            asyncio.run(diagnose_all_stories())
        elif command == "--repair" and len(sys.argv) > 2:
            slug = sys.argv[2]
            asyncio.run(repair_existing_story(slug))
        elif command == "--validate" and len(sys.argv) > 2:
            slug = sys.argv[2]
            asyncio.run(validate_existing_story(slug))
        else:
            # Assume it's a slug for validation
            asyncio.run(validate_existing_story(command))
    else:
        print("Usage:")
        print("  python story_validator.py <story-slug>          # Valida una storia")
        print("  python story_validator.py --validate <slug>     # Valida una storia")
        print("  python story_validator.py --repair <slug>       # Ripara una storia")
        print("  python story_validator.py --diagnose-all        # Diagnostica tutte")
