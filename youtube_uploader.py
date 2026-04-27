"""
YouTube Uploader Module
Carica video CyberLeo su YouTube usando Data API v3
"""
import asyncio
import logging
import json
import os
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass

from config import config

logger = logging.getLogger(__name__)

# YouTube API scopes
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']


@dataclass
class YouTubeVideoData:
    """Dati per upload video su YouTube"""
    file_path: Path
    title: str
    description: str
    tags: List[str]
    category_id: str = "22"  # People & Blogs (adatto per contenuti educativi)
    privacy_status: str = "public"
    made_for_kids: bool = True


class YouTubeUploader:
    """Gestisce upload video su YouTube via Data API v3"""

    def __init__(self):
        self.credentials_file = Path(config.YOUTUBE_CLIENT_SECRETS_FILE)
        self.token_file = Path(config.BASE_DIR) / "data" / "youtube_token.json"
        self.credentials = None
        self.youtube = None

    def is_configured(self) -> bool:
        """Verifica se le credenziali YouTube sono configurate"""
        return self.credentials_file.exists() and bool(config.YOUTUBE_CHANNEL_ID)

    def authenticate(self) -> bool:
        """Autentica con YouTube API usando OAuth2"""
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            # Carica token esistente
            if self.token_file.exists():
                self.credentials = Credentials.from_authorized_user_file(
                    str(self.token_file), SCOPES
                )

            # Refresh o ottieni nuove credenziali
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    logger.info("Refreshing YouTube token...")
                    self.credentials.refresh(Request())
                else:
                    if not self.credentials_file.exists():
                        logger.error(f"Client secrets file not found: {self.credentials_file}")
                        logger.error("Download from Google Cloud Console and save to data/client_secrets.json")
                        return False

                    logger.info("Starting OAuth2 flow for YouTube...")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), SCOPES
                    )
                    # Usa porta 8080 per OAuth callback
                    self.credentials = flow.run_local_server(
                        port=8080,
                        prompt='consent',
                        success_message='Autenticazione completata! Puoi chiudere questa finestra.'
                    )

                # Salva token per uso futuro
                self.token_file.parent.mkdir(exist_ok=True)
                with open(self.token_file, 'w') as f:
                    f.write(self.credentials.to_json())
                logger.info(f"YouTube token saved to {self.token_file}")

            # Costruisci servizio YouTube
            self.youtube = build('youtube', 'v3', credentials=self.credentials)
            logger.info("YouTube API authenticated successfully")
            return True

        except ImportError as e:
            logger.error(f"Missing Google API libraries: {e}")
            logger.error("Run: pip install google-api-python-client google-auth-oauthlib")
            return False
        except Exception as e:
            logger.error(f"YouTube authentication failed: {e}")
            return False

    async def upload_video(self, video_data: YouTubeVideoData) -> Optional[str]:
        """
        Carica video su YouTube

        Args:
            video_data: Oggetto YouTubeVideoData con tutti i metadata

        Returns:
            ID del video YouTube se upload riuscito, None altrimenti
        """
        if not self.youtube:
            if not self.authenticate():
                return None

        if not video_data.file_path.exists():
            logger.error(f"Video file not found: {video_data.file_path}")
            return None

        try:
            from googleapiclient.http import MediaFileUpload

            logger.info(f"Uploading video: {video_data.title}")
            logger.info(f"File: {video_data.file_path} ({video_data.file_path.stat().st_size / 1024 / 1024:.1f} MB)")

            # Costruisci body della richiesta
            body = {
                'snippet': {
                    'title': video_data.title[:100],  # Max 100 caratteri
                    'description': video_data.description[:5000],  # Max 5000 caratteri
                    'tags': video_data.tags[:500] if video_data.tags else [],
                    'categoryId': video_data.category_id,
                    'defaultLanguage': 'it',
                    'defaultAudioLanguage': 'it'
                },
                'status': {
                    'privacyStatus': video_data.privacy_status,
                    'selfDeclaredMadeForKids': video_data.made_for_kids,
                    'embeddable': True,
                    'publicStatsViewable': True
                }
            }

            # Crea media upload (resumable per file grandi)
            media = MediaFileUpload(
                str(video_data.file_path),
                mimetype='video/mp4',
                resumable=True,
                chunksize=1024 * 1024  # 1MB chunks
            )

            # Esegui upload in executor per non bloccare
            loop = asyncio.get_event_loop()
            request = self.youtube.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )

            # Upload con progress
            response = None
            while response is None:
                status, response = await loop.run_in_executor(
                    None,
                    lambda: request.next_chunk()
                )
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"Upload progress: {progress}%")

            video_id = response.get('id')
            youtube_url = f"https://www.youtube.com/watch?v={video_id}"

            logger.info(f"Video uploaded successfully!")
            logger.info(f"YouTube URL: {youtube_url}")

            return video_id

        except Exception as e:
            logger.error(f"Error uploading to YouTube: {e}")
            return None

    async def upload_with_retry(self, video_data: YouTubeVideoData, max_retries: int = 3) -> Optional[str]:
        """Upload con retry automatico in caso di errori temporanei"""
        for attempt in range(max_retries):
            try:
                result = await self.upload_video(video_data)
                if result:
                    return result

                logger.warning(f"Upload attempt {attempt + 1} failed, retrying...")
                await asyncio.sleep(2 ** attempt)  # Exponential backoff

            except Exception as e:
                logger.error(f"Upload attempt {attempt + 1} error: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)

        logger.error(f"Upload failed after {max_retries} attempts")
        return None

    def build_cyberleo_description(
        self,
        story_title: str,
        story_url: str,
        moral: str,
        topic_description: str = ""
    ) -> str:
        """Costruisce descrizione ottimizzata per video CyberLeo"""
        return f"""Una nuova avventura di CyberLeo, il leoncino digitale che insegna la sicurezza informatica ai bambini!

{topic_description}

Morale della storia: {moral}

Leggi la storia completa sul nostro sito:
{story_url}

---

CyberLeo e i suoi amici ti aspettano nella Citta' Digitale!
Iscriviti al canale per non perdere le nuove avventure!

#CyberLeo #SicurezzaBambini #FavoleDigitali #EducazioneDigitale #InternetSicuro

Visita il nostro sito: https://antoniopedoto.it
"""

    def build_cyberleo_tags(self, topic_id: str = "") -> List[str]:
        """Costruisce lista tag ottimizzati per CyberLeo"""
        base_tags = [
            "CyberLeo",
            "sicurezza informatica bambini",
            "storie per bambini",
            "favole digitali",
            "educazione digitale",
            "internet sicuro bambini",
            "cybersecurity kids",
            "video bambini italiano",
            "cartoni educativi",
            "leoncino digitale",
            "sicurezza online",
            "video educativi"
        ]

        topic_specific = {
            "password_sicure": ["password sicure", "protezione account"],
            "link_sospetti": ["link pericolosi", "phishing"],
            "privacy_dati": ["privacy bambini", "dati personali"],
            "cyberbullismo": ["cyberbullismo", "bullismo online"],
            "download_sicuri": ["download sicuri", "app sicure"],
            "email_strane": ["email phishing", "truffe email"],
            "social_sicuri": ["social network sicuri", "amici online"],
            "giochi_online": ["giochi online sicuri", "gaming sicuro"],
            "sconosciuti_online": ["sconosciuti internet", "pericoli online"]
        }

        all_tags = base_tags + topic_specific.get(topic_id, [])
        return all_tags[:30]  # YouTube accetta max ~500 caratteri di tag


async def test_auth():
    """Test autenticazione YouTube"""
    logging.basicConfig(level=logging.INFO)

    uploader = YouTubeUploader()

    if not uploader.is_configured():
        print("YouTube non configurato.")
        print(f"1. Scarica client_secrets.json da Google Cloud Console")
        print(f"2. Salvalo in: {uploader.credentials_file}")
        print(f"3. Imposta YOUTUBE_CHANNEL_ID nel file .env")
        return

    if uploader.authenticate():
        print("Autenticazione YouTube riuscita!")
    else:
        print("Autenticazione fallita")


if __name__ == "__main__":
    asyncio.run(test_auth())
