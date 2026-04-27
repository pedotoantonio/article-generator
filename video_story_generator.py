"""
CyberLeo Video Story Generator
Genera storie ottimizzate per video YouTube con scene strutturate
"""
import asyncio
import logging
import json
import re
import random
from typing import Dict, Optional, List
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime
from openai import AsyncOpenAI
from config import config

logger = logging.getLogger(__name__)


@dataclass
class VideoStory:
    """Una storia CyberLeo ottimizzata per video"""
    title: str
    title_en: str
    slug: str
    topic_id: str
    scenes: List[Dict]  # Lista di {narration, image_prompt}
    moral: str
    moral_en: str
    excerpt: str
    excerpt_en: str
    youtube_title: str
    youtube_description: str
    youtube_tags: List[str]


class VideoStoryGenerator:
    """Genera storie CyberLeo ottimizzate per formato video"""

    # Personaggi del mondo di CyberLeo (riuso da cyberleo_generator)
    CHARACTERS = {
        "cyberleo": "CyberLeo, il leoncino digitale con la criniera di fibre ottiche blu e arancio",
        "bitty": "Bitty, la coccinella dei dati che aiuta a correggere gli errori",
        "spammy": "Spammy, il pipistrello curioso che combina guai cliccando ovunque",
        "firewall_fred": "Firewall Fred, il grande orso guardiano delle porte digitali",
        "virus_vic": "Virus Vic, il vermetto dispettoso (buffo, non spaventoso)",
        "password_penny": "Password Penny, la fatina delle chiavi segrete",
        "cloud_clara": "Cloud Clara, la nuvoletta che custodisce i ricordi digitali",
        "hacker_hugo": "Hacker Hugo, il corvo furbo (sempre sconfitto in modo comico)"
    }

    # Stessi argomenti di sicurezza, ma tracciati separatamente per i video
    SAFETY_TOPICS = [
        {"id": "password_sicure", "title": "Le Password Magiche", "description": "Come creare password forti", "helper": "password_penny", "villain": "hacker_hugo", "moral": "Una password forte e' come una chiave magica!"},
        {"id": "link_sospetti", "title": "Il Link Misterioso", "description": "Non cliccare su link sconosciuti", "helper": "bitty", "villain": "virus_vic", "moral": "Prima di cliccare, chiedi a un adulto!"},
        {"id": "privacy_dati", "title": "I Segreti Personali", "description": "Proteggere le informazioni personali", "helper": "firewall_fred", "villain": "hacker_hugo", "moral": "Nome e indirizzo sono tesori da proteggere!"},
        {"id": "cyberbullismo", "title": "Le Parole Gentili", "description": "Essere gentili online", "helper": "bitty", "villain": None, "moral": "Le parole gentili fanno sorridere!"},
        {"id": "download_sicuri", "title": "I Regali Pericolosi", "description": "Scaricare solo da fonti sicure", "helper": "firewall_fred", "villain": "virus_vic", "moral": "Scarica solo con il permesso dei genitori!"},
        {"id": "email_strane", "title": "La Lettera Fantasma", "description": "Riconoscere email di phishing", "helper": "spammy", "villain": "hacker_hugo", "moral": "Se un'email sembra strana, probabilmente lo e'!"},
        {"id": "social_sicuri", "title": "Gli Amici Veri", "description": "Riconoscere gli amici veri online", "helper": "cloud_clara", "villain": "hacker_hugo", "moral": "Gli amici veri si conoscono nella vita reale!"},
        {"id": "tempo_schermo", "title": "L'Orologio Magico", "description": "Gestire il tempo davanti agli schermi", "helper": "bitty", "villain": None, "moral": "Il mondo fuori dallo schermo e' pieno di avventure!"},
        {"id": "backup_dati", "title": "La Nuvoletta dei Ricordi", "description": "Salvare i propri lavori", "helper": "cloud_clara", "villain": "virus_vic", "moral": "Salva sempre i tuoi lavori!"},
        {"id": "aggiornamenti", "title": "La Medicina del Computer", "description": "Importanza degli aggiornamenti", "helper": "firewall_fred", "villain": "virus_vic", "moral": "Gli aggiornamenti rendono il computer forte!"},
        {"id": "wifi_pubblico", "title": "La Rete Sconosciuta", "description": "Pericoli del WiFi pubblico", "helper": "firewall_fred", "villain": "hacker_hugo", "moral": "Usa solo le reti che conosci!"},
        {"id": "giochi_online", "title": "Il Gioco delle Regole", "description": "Giocare online in sicurezza", "helper": "spammy", "villain": "hacker_hugo", "moral": "Anche nei giochi ci sono regole!"},
        {"id": "foto_video", "title": "Le Immagini Volanti", "description": "Attenzione a foto e video condivisi", "helper": "cloud_clara", "villain": "hacker_hugo", "moral": "Una foto condivisa vola lontano!"},
        {"id": "sconosciuti_online", "title": "L'Ombra Misteriosa", "description": "Non parlare con sconosciuti online", "helper": "firewall_fred", "villain": "hacker_hugo", "moral": "Parla solo con chi conosci davvero!"},
        {"id": "acquisti_online", "title": "Il Negozio Incantato", "description": "Acquisti online sicuri", "helper": "password_penny", "villain": "hacker_hugo", "moral": "Compra online solo con mamma e papa'!"},
        {"id": "fake_news", "title": "Le Notizie Bugiarde", "description": "Riconoscere informazioni false", "helper": "bitty", "villain": None, "moral": "Controlla sempre le fonti!"},
        {"id": "webcam_sicura", "title": "L'Occhio che Vede", "description": "Proteggere la webcam", "helper": "firewall_fred", "villain": "hacker_hugo", "moral": "Copri la webcam quando non la usi!"},
        {"id": "antivirus", "title": "Lo Scudo Protettivo", "description": "Come funziona l'antivirus", "helper": "firewall_fred", "villain": "virus_vic", "moral": "L'antivirus e' il supereroe del computer!"},
        {"id": "cookie_tracker", "title": "Le Briciole Digitali", "description": "Cosa sono i cookie", "helper": "bitty", "villain": "hacker_hugo", "moral": "I cookie lasciano tracce: impara a gestirli!"},
        {"id": "codice_segreto", "title": "Il Linguaggio dei Robot", "description": "Introduzione alla programmazione", "helper": "bitty", "villain": None, "moral": "Programmare e' una lingua magica!"},
        {"id": "aiuto_adulti", "title": "I Supereroi di Casa", "description": "Chiedere aiuto agli adulti", "helper": "cyberleo", "villain": None, "moral": "Mamma e papa' sono i tuoi supereroi!"},
        {"id": "identita_digitale", "title": "La Maschera Virtuale", "description": "L'identita' digitale", "helper": "cloud_clara", "villain": "hacker_hugo", "moral": "Online sei sempre tu!"},
        {"id": "notifiche", "title": "I Campanelli Fastidiosi", "description": "Gestire le notifiche", "helper": "spammy", "villain": None, "moral": "Scegli quali notifiche ascoltare!"},
        {"id": "geolocalizzazione", "title": "La Mappa Segreta", "description": "Proteggere la posizione", "helper": "firewall_fred", "villain": "hacker_hugo", "moral": "La tua posizione e' un segreto prezioso!"}
    ]

    # Stile visivo base per DALL-E
    BASE_VISUAL_STYLE = """PIXAR STYLE 3D ANIMATION, Disney quality rendering.
MAIN CHARACTER - CyberLeo: An adorable cartoon lion cub with big expressive eyes,
soft golden fur, and a magical glowing mane made of blue and orange fiber optic strands.
He wears a cute high-tech backpack shaped like a tablet with glowing buttons.

STYLE: Pixar/Disney 3D animation, soft volumetric lighting, warm golden glow,
vibrant colors, magical sparkles, futuristic cute "Digital City" background.
MOOD: Adventurous, magical, safe, inviting, child-friendly."""

    USED_TOPICS_FILE = "data/cyberleo_video_used_topics.json"

    def __init__(self):
        self.client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
        self.used_topics = []
        self._load_used_topics()

    def _load_used_topics(self):
        """Carica gli argomenti gia' usati per i video"""
        try:
            topics_file = Path(__file__).parent / self.USED_TOPICS_FILE
            if topics_file.exists():
                with open(topics_file, 'r') as f:
                    self.used_topics = json.load(f)
        except Exception as e:
            logger.error(f"Error loading video used topics: {e}")
            self.used_topics = []

    def _save_used_topics(self):
        """Salva gli argomenti usati per i video"""
        try:
            topics_file = Path(__file__).parent / self.USED_TOPICS_FILE
            topics_file.parent.mkdir(exist_ok=True)
            with open(topics_file, 'w') as f:
                json.dump(self.used_topics, f)
        except Exception as e:
            logger.error(f"Error saving video used topics: {e}")

    def get_next_topic(self) -> Dict:
        """Ottiene il prossimo argomento non ancora usato per i video"""
        available = [t for t in self.SAFETY_TOPICS if t['id'] not in self.used_topics]

        if not available:
            logger.info("All video topics used, resetting...")
            self.used_topics = []
            available = self.SAFETY_TOPICS.copy()

        topic = random.choice(available)
        self.used_topics.append(topic['id'])
        self._save_used_topics()

        return topic

    async def generate_video_story(self, topic: Optional[Dict] = None) -> Optional[VideoStory]:
        """Genera una storia completa ottimizzata per video"""
        if topic is None:
            topic = self.get_next_topic()

        logger.info(f"Generating video story: {topic['title']}")

        try:
            # 1. Genera scene strutturate
            scenes_data = await self._generate_scenes(topic)
            if not scenes_data:
                return None

            # 2. Genera versione inglese della morale
            moral_en = await self._translate_moral(topic['moral'])

            # 3. Crea slug e metadata
            slug = self._create_slug(f"video-{scenes_data['title']}")

            # 4. Genera metadata YouTube
            youtube_meta = self._generate_youtube_metadata(scenes_data, topic, slug)

            return VideoStory(
                title=scenes_data['title'],
                title_en=scenes_data.get('title_en', scenes_data['title']),
                slug=slug,
                topic_id=topic['id'],
                scenes=scenes_data['scenes'],
                moral=topic['moral'],
                moral_en=moral_en,
                excerpt=scenes_data.get('excerpt', f"Un'avventura di CyberLeo: {topic['description']}"),
                excerpt_en=scenes_data.get('excerpt_en', f"A CyberLeo adventure: {topic['description']}"),
                youtube_title=youtube_meta['title'],
                youtube_description=youtube_meta['description'],
                youtube_tags=youtube_meta['tags']
            )

        except Exception as e:
            logger.error(f"Error generating video story: {e}")
            return None

    async def _generate_scenes(self, topic: Dict) -> Optional[Dict]:
        """Genera le scene strutturate per il video"""

        helper_info = ""
        if topic.get('helper') and topic['helper'] in self.CHARACTERS:
            helper_info = f"Aiutante: {self.CHARACTERS[topic['helper']]}"

        villain_info = ""
        if topic.get('villain') and topic['villain'] in self.CHARACTERS:
            villain_info = f"Antagonista buffo: {self.CHARACTERS[topic['villain']]}"

        prompt = f"""Genera una storia per video di CyberLeo (2-3 minuti, 10 scene).

ARGOMENTO: {topic['title']}
DESCRIZIONE: {topic['description']}
MORALE: {topic['moral']}
{helper_info}
{villain_info}

PERSONAGGI PRINCIPALI (descrizioni visive per le immagini):
- CyberLeo: Adorable cartoon lion cub with big expressive eyes, soft golden fur, magical glowing mane made of blue and orange fiber optic strands, wears a cute tablet-shaped backpack with glowing buttons, digital goggles on forehead
- Bitty: Cute small red ladybug with big friendly eyes, tiny digital antenna, sparkles around her
- Spammy: Funny purple bat with oversized ears, curious expression, slightly clumsy looking
- Firewall Fred: Big friendly brown bear wearing a security guard uniform, protective stance
- Virus Vic: Small silly green worm with spiral eyes, harmless goofy appearance
- Password Penny: Tiny fairy with golden key-shaped wand, sparkly wings, kind smile
- Cloud Clara: Fluffy white cloud with sweet face, soft glow, floating gently
- Hacker Hugo: Comical black crow with oversized hat, sneaky but silly expression

GENERA UN JSON con questa struttura:
{{
    "title": "Titolo accattivante (es: CyberLeo e la Password Magica)",
    "title_en": "English title",
    "excerpt": "Breve descrizione (100 caratteri)",
    "excerpt_en": "Brief description (100 chars)",
    "scenes": [
        {{
            "narration": "Testo narrazione scena (40-60 parole, italiano)",
            "image_prompt": "SCENE DESCRIPTION for DALL-E (English, very detailed)"
        }}
    ]
}}

REQUISITI CRITICI PER IMAGE_PROMPT (MOLTO IMPORTANTE):
Ogni image_prompt DEVE:
1. Iniziare con: "PIXAR STYLE 3D ANIMATION, Disney quality. "
2. Descrivere ESATTAMENTE l'azione che succede in quella specifica scena
3. Includere i personaggi presenti CON le loro descrizioni visive complete
4. Specificare: ambientazione, posizioni dei personaggi, espressioni facciali, azione in corso
5. Essere unico e diverso per ogni scena - NON generico!
6. Terminare con: "Warm lighting, vibrant colors, child-friendly, magical sparkles."

ESEMPIO di image_prompt CORRETTO per una scena dove CyberLeo incontra un link sospetto:
"PIXAR STYLE 3D ANIMATION, Disney quality. CyberLeo (adorable lion cub with golden fur and blue-orange fiber optic glowing mane, tablet backpack) standing in a colorful digital street, looking suspiciously at a floating glowing suspicious link that looks like a trap with sharp teeth trying to look friendly. CyberLeo has one eyebrow raised, cautious expression, one paw raised in warning. Background shows the Digital City with rounded neon buildings. Warm lighting, vibrant colors, child-friendly, magical sparkles."

ESEMPIO di image_prompt SBAGLIATO (troppo generico):
"CyberLeo in the digital city with friends" - NO! Troppo vago!

STRUTTURA DELLE 10 SCENE:
1. CyberLeo si sveglia nella sua cameretta digitale
2. Esce e incontra l'aiutante
3. Scoprono insieme il problema/pericolo
4. Appare il cattivo (se presente) in modo buffo
5. Prima sfida da superare
6. Momento di difficolta' (ma non spaventoso)
7. Trovano la soluzione insieme
8. Sconfiggono il problema/cattivo
9. Celebrazione e morale
10. Saluto finale verso la camera

REQUISITI PER LA NARRAZIONE:
- Italiano semplice per bambini 5-10 anni
- Frasi brevi, tono caldo e rassicurante
- Usa onomatopee (ZAP! SWISH! DING! WHOOSH!)
- MAI contenuti spaventosi"""

        try:
            response = await self.client.chat.completions.create(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "Sei uno sceneggiatore per video animati per bambini. Scrivi storie educative sulla sicurezza informatica in tono allegro e rassicurante."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=4000,
                response_format={"type": "json_object"}
            )

            result = json.loads(response.choices[0].message.content)
            logger.info(f"Generated {len(result.get('scenes', []))} scenes for video")
            return result

        except Exception as e:
            logger.error(f"Error generating scenes: {e}")
            return None

    async def _translate_moral(self, moral_it: str) -> str:
        """Traduce la morale in inglese"""
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Translate to English, keeping the warm tone for children."},
                    {"role": "user", "content": moral_it}
                ],
                temperature=0.3,
                max_tokens=100
            )
            return response.choices[0].message.content.strip()
        except:
            return moral_it

    def _generate_youtube_metadata(self, scenes_data: Dict, topic: Dict, slug: str) -> Dict:
        """Genera i metadata ottimizzati per YouTube"""

        # Titolo YouTube (max 100 caratteri)
        youtube_title = f"CyberLeo - {scenes_data['title']} | Sicurezza per Bambini"
        if len(youtube_title) > 100:
            youtube_title = f"CyberLeo - {topic['title']}"[:100]

        # URL della storia sul sito
        story_url = f"https://antoniopedoto.it/articles/{slug}"

        # Descrizione YouTube
        youtube_description = f"""Una nuova avventura di CyberLeo, il leoncino digitale che insegna la sicurezza informatica ai bambini!

{scenes_data.get('excerpt', topic['description'])}

Morale: {topic['moral']}

Leggi la storia completa: {story_url}

---
CyberLeo e i suoi amici ti aspettano nella Citta' Digitale!
Iscriviti al canale per non perdere le nuove avventure!

#CyberLeo #SicurezzaBambini #FavoleDigitali #EducazioneDigitale

Visita il nostro sito: https://antoniopedoto.it
Categoria: {topic['title']}"""

        # Tag YouTube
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
            "sicurezza online bambini",
            "video educativi bambini"
        ]

        # Tag specifici per topic
        topic_tags = {
            "password_sicure": ["password sicure bambini", "protezione account"],
            "link_sospetti": ["link pericolosi", "phishing bambini", "truffe online"],
            "privacy_dati": ["privacy bambini", "dati personali sicurezza"],
            "cyberbullismo": ["cyberbullismo bambini", "bullismo online"],
            "download_sicuri": ["download sicuri", "app sicure bambini"],
            "email_strane": ["email phishing", "truffe email bambini"],
            "social_sicuri": ["social network bambini", "amici online"],
            "tempo_schermo": ["tempo schermo bambini", "screen time"],
            "backup_dati": ["backup dati", "salvare dati"],
            "aggiornamenti": ["aggiornamenti software", "sicurezza computer"],
            "wifi_pubblico": ["wifi pubblico sicurezza", "rete sicura"],
            "giochi_online": ["giochi online sicuri", "gaming bambini"],
            "foto_video": ["condivisione foto", "privacy immagini"],
            "sconosciuti_online": ["sconosciuti internet", "pericoli online"],
            "acquisti_online": ["acquisti online sicuri", "shopping sicuro"],
            "fake_news": ["fake news bambini", "notizie false"],
            "webcam_sicura": ["webcam sicurezza", "privacy webcam"],
            "antivirus": ["antivirus bambini", "protezione computer"],
            "cookie_tracker": ["cookie privacy", "tracciamento online"],
            "codice_segreto": ["programmazione bambini", "coding kids"],
            "aiuto_adulti": ["aiuto genitori", "sicurezza famiglia"],
            "identita_digitale": ["identita digitale", "profilo online"],
            "notifiche": ["gestire notifiche", "concentrazione bambini"],
            "geolocalizzazione": ["localizzazione privacy", "GPS sicurezza"]
        }

        all_tags = base_tags + topic_tags.get(topic['id'], [])

        return {
            "title": youtube_title,
            "description": youtube_description,
            "tags": all_tags
        }

    def _create_slug(self, title: str) -> str:
        """Crea uno slug URL-friendly con timestamp"""
        slug = title.lower()
        slug = re.sub(r'[àáâãäå]', 'a', slug)
        slug = re.sub(r'[èéêë]', 'e', slug)
        slug = re.sub(r'[ìíîï]', 'i', slug)
        slug = re.sub(r'[òóôõö]', 'o', slug)
        slug = re.sub(r'[ùúûü]', 'u', slug)
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'[\s_]+', '-', slug)
        slug = re.sub(r'-+', '-', slug)
        slug = slug.strip('-')

        timestamp = datetime.now().strftime('%Y%m%d-%H%M')
        return f"{slug[:60]}-{timestamp}"


async def main():
    """Test del generatore video storie"""
    logging.basicConfig(level=logging.INFO)

    generator = VideoStoryGenerator()

    print("\nTesting Video Story Generator\n")

    topic = generator.get_next_topic()
    print(f"Selected topic: {topic['title']}")

    story = await generator.generate_video_story(topic)

    if story:
        print(f"\nStory generated!")
        print(f"Title: {story.title}")
        print(f"Slug: {story.slug}")
        print(f"Scenes: {len(story.scenes)}")
        print(f"\nYouTube Title: {story.youtube_title}")
        print(f"\nFirst scene narration: {story.scenes[0]['narration'][:200]}...")
    else:
        print("Failed to generate story")


if __name__ == "__main__":
    asyncio.run(main())
