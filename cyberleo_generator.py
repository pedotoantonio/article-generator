"""
CyberLeo Story Generator
Genera storie per bambini sulla sicurezza informatica con CyberLeo il leoncino digitale

Stack 100% Gratuito:
- Testo: Groq (Llama 3.3 70B) - gratuito
- Immagini: Hugging Face FLUX - gratuito
- Audio: Piper TTS locale - gratuito
"""
import asyncio
import logging
import json
import re
import random
import os
from typing import Dict, Optional, List
from dataclasses import dataclass
from groq import Groq
from config import config

# Groq API (gratuito)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.3-70b-versatile"  # Modello gratuito, ottimo per italiano
from characters import (
    CHARACTERS as CHARACTER_CATALOG,
    get_character_visual_prompt,
    get_story_character_description,
    CHARACTER_IDS
)

logger = logging.getLogger(__name__)

@dataclass
class StoryScene:
    """Una scena illustrata della storia"""
    scene_number: int
    description: str
    characters: List[str]
    image_prompt: str

@dataclass
class CyberLeoStory:
    """Una storia di CyberLeo"""
    title: str
    title_en: str
    slug: str
    excerpt: str
    excerpt_en: str
    content: str
    content_en: str
    cover_image_prompt: str
    topic: str
    moral: str
    tags: List[str]
    scenes: List[StoryScene] = None  # Scene illustrate della storia


class CyberLeoGenerator:
    """Generatore di storie CyberLeo per bambini"""

    # ============================================================
    # CHARACTER DEFINITIONS - Imported from characters.py
    # Ensures visual consistency across all generated images
    # ============================================================

    # Build CHARACTER_BIBLE from centralized characters.py
    CHARACTER_BIBLE = {char_id: get_character_visual_prompt(char_id) for char_id in CHARACTER_IDS}

    # Build CHARACTERS (story descriptions) from characters.py
    CHARACTERS = {char_id: get_story_character_description(char_id) for char_id in CHARACTER_IDS}

    # Argomenti di sicurezza informatica per bambini
    SAFETY_TOPICS = [
        {
            "id": "password_sicure",
            "title": "Le Password Magiche",
            "description": "Come creare password forti e tenerle segrete",
            "villain": "hacker_hugo",
            "helper": "password_penny",
            "moral": "Una password forte è come una chiave magica: non la diamo mai a nessuno!"
        },
        {
            "id": "link_sospetti",
            "title": "Il Link Misterioso",
            "description": "Non cliccare su link sconosciuti",
            "villain": "virus_vic",
            "helper": "bitty",
            "moral": "Prima di cliccare, chiedi sempre a un adulto!"
        },
        {
            "id": "privacy_dati",
            "title": "I Segreti Personali",
            "description": "Non condividere informazioni personali online",
            "villain": "hacker_hugo",
            "helper": "firewall_fred",
            "moral": "Il tuo nome, indirizzo e telefono sono tesori da proteggere!"
        },
        {
            "id": "cyberbullismo",
            "title": "Le Parole Gentili",
            "description": "Essere gentili online e cosa fare se qualcuno è cattivo",
            "villain": None,
            "helper": "bitty",
            "moral": "Online come nella vita: le parole gentili fanno sorridere, quelle cattive fanno male."
        },
        {
            "id": "download_sicuri",
            "title": "I Regali Pericolosi",
            "description": "Scaricare solo da fonti sicure",
            "villain": "virus_vic",
            "helper": "firewall_fred",
            "moral": "Non tutti i regali sono buoni: scarica solo con il permesso di mamma e papà!"
        },
        {
            "id": "email_strane",
            "title": "La Lettera Fantasma",
            "description": "Riconoscere email di phishing",
            "villain": "hacker_hugo",
            "helper": "spammy",
            "moral": "Se un'email sembra strana, probabilmente lo è!"
        },
        {
            "id": "social_sicuri",
            "title": "Gli Amici Veri",
            "description": "Riconoscere gli amici veri online",
            "villain": "hacker_hugo",
            "helper": "cloud_clara",
            "moral": "Gli amici veri si conoscono nella vita reale, non solo dietro uno schermo."
        },
        {
            "id": "tempo_schermo",
            "title": "L'Orologio Magico",
            "description": "Gestire il tempo davanti agli schermi",
            "villain": None,
            "helper": "bitty",
            "moral": "Il mondo fuori dallo schermo è pieno di avventure: gioca, corri e sogna!"
        },
        {
            "id": "backup_dati",
            "title": "La Nuvoletta dei Ricordi",
            "description": "L'importanza di salvare i propri lavori",
            "villain": "virus_vic",
            "helper": "cloud_clara",
            "moral": "Salva sempre i tuoi lavori: così i ricordi non si perdono mai!"
        },
        {
            "id": "aggiornamenti",
            "title": "La Medicina del Computer",
            "description": "Perché gli aggiornamenti sono importanti",
            "villain": "virus_vic",
            "helper": "firewall_fred",
            "moral": "Gli aggiornamenti sono come le vitamine: rendono il computer forte e sano!"
        },
        {
            "id": "wifi_pubblico",
            "title": "La Rete Sconosciuta",
            "description": "I pericoli del WiFi pubblico",
            "villain": "hacker_hugo",
            "helper": "firewall_fred",
            "moral": "Non tutte le reti sono sicure: usa solo quelle che conosci!"
        },
        {
            "id": "giochi_online",
            "title": "Il Gioco delle Regole",
            "description": "Giocare online in sicurezza",
            "villain": "hacker_hugo",
            "helper": "spammy",
            "moral": "Anche nei giochi ci sono regole: rispettale e divertiti in sicurezza!"
        },
        {
            "id": "foto_video",
            "title": "Le Immagini Volanti",
            "description": "Attenzione a foto e video condivisi",
            "villain": "hacker_hugo",
            "helper": "cloud_clara",
            "moral": "Una foto condivisa vola lontano e non torna più indietro!"
        },
        {
            "id": "sconosciuti_online",
            "title": "L'Ombra Misteriosa",
            "description": "Non parlare con sconosciuti online",
            "villain": "hacker_hugo",
            "helper": "firewall_fred",
            "moral": "Online non sai mai chi c'è dall'altra parte: parla solo con chi conosci davvero!"
        },
        {
            "id": "acquisti_online",
            "title": "Il Negozio Incantato",
            "description": "Come funzionano gli acquisti online",
            "villain": "hacker_hugo",
            "helper": "password_penny",
            "moral": "Comprare online è facile, ma solo con l'aiuto di mamma e papà!"
        },
        {
            "id": "fake_news",
            "title": "Le Notizie Bugiarde",
            "description": "Riconoscere le informazioni false",
            "villain": None,
            "helper": "bitty",
            "moral": "Non tutto quello che leggi è vero: controlla sempre le fonti!"
        },
        {
            "id": "webcam_sicura",
            "title": "L'Occhio che Vede",
            "description": "Proteggere la webcam",
            "villain": "hacker_hugo",
            "helper": "firewall_fred",
            "moral": "La webcam è come una finestra: tienila coperta quando non la usi!"
        },
        {
            "id": "antivirus",
            "title": "Lo Scudo Protettivo",
            "description": "Cos'è e come funziona l'antivirus",
            "villain": "virus_vic",
            "helper": "firewall_fred",
            "moral": "L'antivirus è il supereroe del computer: tienilo sempre acceso!"
        },
        {
            "id": "cookie_tracker",
            "title": "Le Briciole Digitali",
            "description": "Cosa sono i cookie e la privacy",
            "villain": "hacker_hugo",
            "helper": "bitty",
            "moral": "I cookie sono briciole che lasciano tracce: impara a gestirli!"
        },
        {
            "id": "codice_segreto",
            "title": "Il Linguaggio dei Robot",
            "description": "Introduzione alla programmazione sicura",
            "villain": None,
            "helper": "bitty",
            "moral": "Programmare è come imparare una lingua magica: usala per fare del bene!"
        },
        {
            "id": "aiuto_adulti",
            "title": "I Supereroi di Casa",
            "description": "Quando e come chiedere aiuto agli adulti",
            "villain": None,
            "helper": "cyberleo",
            "moral": "Mamma, papà e i maestri sono i tuoi supereroi: chiedi sempre il loro aiuto!"
        },
        {
            "id": "identita_digitale",
            "title": "La Maschera Virtuale",
            "description": "Cos'è l'identità digitale",
            "villain": "hacker_hugo",
            "helper": "cloud_clara",
            "moral": "Online sei sempre tu: comportati come faresti nella vita reale!"
        },
        {
            "id": "notifiche",
            "title": "I Campanelli Fastidiosi",
            "description": "Gestire le notifiche",
            "villain": None,
            "helper": "spammy",
            "moral": "Non tutte le notifiche sono importanti: impara a scegliere quali ascoltare!"
        },
        {
            "id": "geolocalizzazione",
            "title": "La Mappa Segreta",
            "description": "La posizione e la privacy",
            "villain": "hacker_hugo",
            "helper": "firewall_fred",
            "moral": "La tua posizione è un segreto prezioso: non dirla a tutti!"
        }
    ]

    SYSTEM_PROMPT = """Sei un autore di libri per bambini specializzato in storie educative sulla sicurezza informatica.
Scrivi come se stessi raccontando una favola della buonanotte: tono caldo, rassicurante, allegro e avventuroso.

PERSONAGGIO PRINCIPALE: CyberLeo
- Un leoncino digitale coraggioso e simpatico
- Ha una criniera fatta di fibre ottiche blu e arancio che brillano
- Porta un tablet-zaino luminoso e un visore digitale
- È il guardiano della Città Digitale
- È sempre positivo, paziente e pronto ad aiutare

STILE DI SCRITTURA:
- Frasi brevi e semplici (bambini 5-10 anni)
- Tono allegro e rassicurante, MAI spaventoso
- Usa onomatopee (SWISH! DING! ZAP!)
- Dialoghi vivaci tra i personaggi
- Descrizioni colorate e fantasiose
- Morale chiara alla fine
- Emoji per rendere il testo più divertente 🦁✨🌟
- Termina sempre con una frase che fa venire voglia di leggere la prossima avventura

STRUTTURA STORIA:
1. Introduzione allegra con CyberLeo
2. Problema/pericolo digitale presentato in modo NON spaventoso
3. Avventura per risolvere il problema
4. Soluzione e lezione imparata
5. Morale finale rassicurante
6. Anticipazione della prossima avventura

IMPORTANTE: Le minacce informatiche devono essere presentate come sfide da superare, mai come cose terrificanti.
I "cattivi" sono sempre un po' buffi e vengono sempre sconfitti."""

    def __init__(self):
        # Usa Groq (gratuito) invece di OpenAI
        self.client = Groq(api_key=GROQ_API_KEY)
        self.model = GROQ_MODEL
        self.used_topics = []
        self._load_used_topics()

    def _load_used_topics(self):
        """Carica gli argomenti già usati"""
        try:
            from pathlib import Path
            topics_file = Path(__file__).parent / "data" / "cyberleo_used_topics.json"
            if topics_file.exists():
                with open(topics_file, 'r') as f:
                    self.used_topics = json.load(f)
        except Exception as e:
            logger.error(f"Error loading used topics: {e}")
            self.used_topics = []

    def _save_used_topics(self):
        """Salva gli argomenti usati"""
        try:
            from pathlib import Path
            topics_file = Path(__file__).parent / "data" / "cyberleo_used_topics.json"
            topics_file.parent.mkdir(exist_ok=True)
            with open(topics_file, 'w') as f:
                json.dump(self.used_topics, f)
        except Exception as e:
            logger.error(f"Error saving used topics: {e}")

    def get_next_topic(self) -> Dict:
        """Ottiene il prossimo argomento non ancora usato"""
        available = [t for t in self.SAFETY_TOPICS if t['id'] not in self.used_topics]

        if not available:
            # Reset se abbiamo usato tutti gli argomenti
            logger.info("All topics used, resetting...")
            self.used_topics = []
            available = self.SAFETY_TOPICS.copy()

        topic = random.choice(available)
        self.used_topics.append(topic['id'])
        self._save_used_topics()

        return topic

    async def generate_story(self, topic: Optional[Dict] = None) -> Optional[CyberLeoStory]:
        """Genera una storia completa di CyberLeo"""
        if topic is None:
            topic = self.get_next_topic()

        logger.info(f"Generating CyberLeo story: {topic['title']}")

        try:
            # Genera storia italiana
            italian_story = await self._generate_italian_story(topic)
            if not italian_story:
                return None

            # Genera versione inglese
            english_story = await self._generate_english_story(italian_story, topic)
            if not english_story:
                english_story = {"title": topic['title'], "content": "", "excerpt": ""}

            # Genera prompt per immagine
            image_prompt = await self._generate_image_prompt(topic, italian_story['title'])

            # Dividi la storia in pagine per le illustrazioni contestuali
            pages = self._split_content_into_pages(italian_story['content'])
            logger.info(f"Story split into {len(pages)} pages")

            # Genera scene illustrate basate sulle pagine effettive
            logger.info("Generating contextual scene illustrations from actual pages...")
            scenes = await self._generate_scene_illustrations_from_pages(pages, topic)
            logger.info(f"Generated {len(scenes)} scene illustrations")

            # Crea slug
            slug = self._create_slug(f"cyberleo-{italian_story['title']}")

            return CyberLeoStory(
                title=italian_story['title'],
                title_en=english_story.get('title', topic['title']),
                slug=slug,
                excerpt=italian_story['excerpt'],
                excerpt_en=english_story.get('excerpt', ''),
                content=italian_story['content'],
                content_en=english_story.get('content', ''),
                cover_image_prompt=image_prompt,
                topic=topic['id'],
                moral=topic['moral'],
                tags=["cyberleo", "sicurezza bambini", "favole digitali", "educazione informatica", topic['id'].replace('_', ' ')],
                scenes=scenes
            )

        except Exception as e:
            logger.error(f"Error generating CyberLeo story: {e}")
            return None

    async def _generate_italian_story(self, topic: Dict) -> Optional[Dict]:
        """Genera la storia in italiano"""

        # Costruisci info sui personaggi
        helper_info = ""
        if topic.get('helper') and topic['helper'] in self.CHARACTERS:
            helper_info = f"\nAIUTANTE: {self.CHARACTERS[topic['helper']]}"

        villain_info = ""
        if topic.get('villain') and topic['villain'] in self.CHARACTERS:
            villain_info = f"\nANTAGONISTA (buffo, non spaventoso): {self.CHARACTERS[topic['villain']]}"

        prompt = f"""Scrivi una storia per bambini (5-10 anni) con CyberLeo il leoncino digitale.

ARGOMENTO: {topic['title']}
DESCRIZIONE: {topic['description']}
MORALE DA INSEGNARE: {topic['moral']}
{helper_info}
{villain_info}

GENERA UN JSON VALIDO con questa struttura ESATTA:
{{
    "title": "Titolo accattivante della storia (es: CyberLeo e la Password Magica)",
    "excerpt": "Breve descrizione invitante (100-150 caratteri)",
    "content": "Storia completa in Markdown (USA \\n per le nuove righe, NON newline letterali)"
}}

IMPORTANTE: Il JSON DEVE essere valido. Usa \\n (backslash-n) per andare a capo nel content, MAI newline letterali.

REQUISITI PER IL CONTENUTO:
- Lunghezza: 800-1200 parole (storia completa ma non troppo lunga per i bambini)
- Inizia con un'introduzione allegra che presenta la giornata di CyberLeo
- Inserisci dialoghi divertenti tra i personaggi
- Usa emoji appropriate (🦁 ✨ 🌟 💪 🎉 etc.)
- Usa onomatopee (SWISH! ZAP! DING!)
- Crea tensione leggera ma MAI paura
- Risolvi il problema in modo positivo
- Inserisci la morale in modo naturale
- Termina con CyberLeo che saluta e anticipa la prossima avventura
- Aggiungi una sezione "🎯 Ricorda!" con 3 consigli pratici
- Chiudi con "Alla prossima avventura! 🦁✨"

FORMATTAZIONE:
- Titolo con # e emoji
- Sottosezioni con ##
- Dialoghi con virgolette e nome personaggio
- Evidenzia le parole chiave in **grassetto**"""

        try:
            # Usa Groq (gratuito) con asyncio.to_thread per mantenere async
            def _call_groq():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.SYSTEM_PROMPT + "\n\nRISPONDI SOLO CON JSON VALIDO. Usa \\\\n per le nuove righe dentro le stringhe, MAI newline letterali."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.8,
                    max_tokens=4000
                )
            response = await asyncio.to_thread(_call_groq)

            # Parse JSON dalla risposta con pulizia robusta
            content = response.choices[0].message.content
            content = self._clean_json_response(content)
            return json.loads(content)

        except Exception as e:
            logger.error(f"Error generating Italian story: {e}")
            return None

    async def _generate_english_story(self, italian_story: Dict, topic: Dict) -> Optional[Dict]:
        """Genera la versione inglese della storia"""
        prompt = f"""Translate this Italian children's story about CyberLeo to English.
Keep the same warm, playful, reassuring tone suitable for children aged 5-10.

ITALIAN STORY:
Title: {italian_story['title']}
Excerpt: {italian_story['excerpt']}
Content: {italian_story['content']}

Generate JSON:
{{
    "title": "Catchy English title",
    "excerpt": "Brief enticing description (100-150 characters)",
    "content": "Complete story in Markdown with same structure"
}}

REQUIREMENTS:
- Keep all emojis and onomatopoeia
- Adapt expressions for English-speaking children
- Maintain the warm, adventure-story feeling
- Keep the moral and safety tips
- End with "See you in the next adventure! 🦁✨" """

        try:
            # Usa Groq (gratuito) per traduzione inglese
            def _call_groq():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a children's book translator. Keep the warm, playful tone. RESPOND IN VALID JSON FORMAT."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=4000
                )
            response = await asyncio.to_thread(_call_groq)

            # Parse JSON dalla risposta con pulizia robusta
            content = response.choices[0].message.content
            content = self._clean_json_response(content)
            return json.loads(content)

        except Exception as e:
            logger.error(f"Error generating English story: {e}")
            return None

    async def _generate_scene_illustrations_from_pages(self, pages: List[str], topic: Dict) -> List[StoryScene]:
        """Genera illustrazioni basate sul contenuto effettivo di OGNI pagina"""

        scenes = []

        for i, page_content in enumerate(pages, 1):  # Genera per TUTTE le pagine
            if not page_content or len(page_content.strip()) < 30:
                continue

            # Genera prompt immagine basato sul contenuto specifico della pagina
            image_prompt = await self._generate_page_image_prompt(page_content, topic, i)

            if image_prompt:
                # Trova i personaggi menzionati in questa pagina
                characters = self._find_characters_in_text(page_content)

                scenes.append(StoryScene(
                    scene_number=i,
                    description=page_content[:200],
                    characters=characters,
                    image_prompt=image_prompt
                ))

        return scenes

    async def _generate_page_image_prompt(self, page_content: str, topic: Dict, page_num: int) -> str:
        """Genera un prompt DALL-E specifico per il contenuto di una pagina"""

        # Trova i personaggi in questa pagina
        characters = self._find_characters_in_text(page_content)

        # Estrai le prime parole chiave uniche dal contenuto
        key_words = page_content[:300].replace('\n', ' ')

        prompt = f"""PAGINA NUMERO {page_num} di una storia per bambini.

Leggi attentamente QUESTO SPECIFICO testo e descrivi UNA SCENA UNICA E DISTINTIVA da illustrare.

TESTO ESATTO DELLA PAGINA {page_num}:
---
{page_content[:1800]}
---

PERSONAGGI PRESENTI: {', '.join(characters) if characters else 'CyberLeo'}

ISTRUZIONI CRITICHE:
1. La scena DEVE illustrare ESATTAMENTE quello che succede in QUESTO testo
2. Descrivi l'AZIONE SPECIFICA che stanno compiendo i personaggi
3. Descrivi l'AMBIENTE SPECIFICO menzionato nel testo
4. Descrivi le EMOZIONI visibili sui volti dei personaggi
5. Includi DETTAGLI UNICI che rendano questa scena diversa da qualsiasi altra

Rispondi in inglese con una descrizione dettagliata (80-120 parole) di questa specifica scena.
NON usare descrizioni generiche. Sii SPECIFICO per questo testo."""

        try:
            # Usa Groq (gratuito) per generare descrizione scena
            def _call_groq():
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a children's book illustrator. For EACH page, you must describe a COMPLETELY DIFFERENT and UNIQUE scene based on the specific text content. Never repeat similar descriptions. Focus on the exact actions, locations, and emotions described in the text. Each scene must be visually distinct."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.95,  # Alta per maggiore varietà
                    max_tokens=400
                )
            response = await asyncio.to_thread(_call_groq)

            scene_description = response.choices[0].message.content.strip()
            logger.info(f"Scene {page_num} description: {scene_description[:100]}...")

            # Crea il prompt per immagine con stile Pixar e variazioni
            return self._create_scene_image_prompt(scene_description, characters, page_num)

        except Exception as e:
            logger.error(f"Error generating page image prompt: {e}")
            return None

    def _clean_json_response(self, content: str) -> str:
        """
        Pulisce la risposta JSON per gestire caratteri problematici.
        Groq/Llama spesso mette newline letterali dentro le stringhe JSON,
        che rende il JSON non valido. Questo metodo li corregge.
        """
        # Estrai JSON se presente in blocco code
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        content = content.strip()

        # Strategia: prova parsing, se fallisce, escapa i newline dentro le stringhe
        try:
            # Prima prova diretta
            json.loads(content)
            return content
        except json.JSONDecodeError:
            pass

        # Approccio robusto: processa carattere per carattere
        # Escapa newline solo quando siamo dentro una stringa JSON
        result = []
        in_string = False
        escape_next = False

        for char in content:
            if escape_next:
                result.append(char)
                escape_next = False
                continue

            if char == '\\':
                result.append(char)
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                result.append(char)
                continue

            if in_string and char == '\n':
                result.append('\\n')
                continue
            elif in_string and char == '\r':
                result.append('\\r')
                continue
            elif in_string and char == '\t':
                result.append('\\t')
                continue

            result.append(char)

        return ''.join(result)

    def _find_characters_in_text(self, text: str) -> List[str]:
        """Trova i personaggi menzionati nel testo"""
        text_lower = text.lower()
        found = []

        character_keywords = {
            "cyberleo": ["cyberleo", "leoncino"],
            "bitty": ["bitty", "coccinella"],
            "spammy": ["spammy", "pipistrello"],
            "firewall_fred": ["firewall", "fred", "orso"],
            "virus_vic": ["virus", "vic", "vermetto"],
            "password_penny": ["password", "penny", "fatina"],
            "cloud_clara": ["cloud", "clara", "nuvoletta"],
            "hacker_hugo": ["hacker", "hugo", "corvo"]
        }

        for char_id, keywords in character_keywords.items():
            if any(kw in text_lower for kw in keywords):
                found.append(char_id)

        # CyberLeo è sempre presente
        if "cyberleo" not in found:
            found.insert(0, "cyberleo")

        return found

    def _create_scene_image_prompt(self, scene_description: str, characters: List[str], page_num: int = 1) -> str:
        """Crea il prompt DALL-E per una singola scena con personaggi STANDARDIZZATI"""

        # USA LA CHARACTER_BIBLE PER MANTENERE COERENZA VISIVA
        # Le descrizioni sono identiche in ogni scena per garantire che
        # i personaggi abbiano SEMPRE lo stesso aspetto

        # Variazioni visive basate sul numero di pagina per garantire unicità
        camera_angles = [
            "wide establishing shot from above",
            "medium shot at eye level",
            "close-up dynamic angle",
            "three-quarter view from the side",
            "low angle looking up heroically",
            "bird's eye view from above",
            "over-the-shoulder perspective",
            "dramatic diagonal composition",
            "intimate close-up on faces",
            "panoramic wide landscape view",
            "dutch angle for excitement",
            "frontal symmetrical view",
            "profile silhouette view",
            "worm's eye dramatic view",
            "circular framing composition",
            "split scene showing two areas",
            "depth layered foreground to background",
            "extreme close-up on details",
            "floating camera perspective",
            "cinematic letterbox wide shot"
        ]

        lighting_styles = [
            "warm golden sunset lighting",
            "cool blue moonlit glow",
            "bright cheerful daylight",
            "magical sparkly twilight",
            "cozy warm indoor lighting",
            "dramatic spotlight effect",
            "soft diffused morning light",
            "colorful rainbow ambient glow",
            "mysterious purple dusk light",
            "vibrant neon city lights",
            "gentle pink dawn rays",
            "dynamic contrast lighting",
            "ethereal foggy atmosphere",
            "crystal clear bright day",
            "starlit night sparkles",
            "warm firefly glow dots",
            "holographic shimmering light",
            "sunset orange and pink",
            "aurora borealis colors",
            "soft pastel dream lighting"
        ]

        environments = [
            "in a glowing digital plaza with fountains",
            "inside a cozy tech treehouse",
            "on a bridge of light beams",
            "in a garden of data flowers",
            "at the central control tower",
            "in a library of floating books",
            "on a rooftop overlooking the city",
            "inside a bubble-shaped room",
            "at a magical crossroads",
            "in a park with digital trees",
            "inside a crystal dome",
            "at a friendly marketplace",
            "on floating cloud platforms",
            "in a rainbow tunnel corridor",
            "at the city gates with shields",
            "in a cozy living room setting",
            "at a school for digital safety",
            "in a laboratory with friendly robots",
            "at a celebration square",
            "in a peaceful meditation garden"
        ]

        # Seleziona variazioni basate sul numero pagina (deterministico ma vario)
        camera = camera_angles[(page_num * 7) % len(camera_angles)]
        lighting = lighting_styles[(page_num * 11) % len(lighting_styles)]
        environment = environments[(page_num * 13) % len(environments)]

        # Costruisci la descrizione dei personaggi usando CHARACTER_BIBLE
        # IMPORTANTE: Usa SEMPRE le stesse descrizioni per mantenere coerenza visiva
        chars_in_scene = []
        for char in characters:
            char_key = char.lower()
            # Normalizza i nomi dei personaggi
            if char_key in ["firewall", "fred"]:
                char_key = "firewall_fred"
            elif char_key in ["password", "penny"]:
                char_key = "password_penny"
            elif char_key in ["virus", "vic"]:
                char_key = "virus_vic"
            elif char_key in ["cloud", "clara"]:
                char_key = "cloud_clara"
            elif char_key in ["hacker", "hugo"]:
                char_key = "hacker_hugo"

            if char_key in self.CHARACTER_BIBLE:
                chars_in_scene.append(self.CHARACTER_BIBLE[char_key])

        # CyberLeo è SEMPRE presente
        if not chars_in_scene or "cyberleo" not in [c.lower() for c in characters]:
            chars_in_scene.insert(0, self.CHARACTER_BIBLE["cyberleo"])

        return f"""CRITICAL: CHARACTER CONSISTENCY IS MANDATORY
All characters MUST match their EXACT descriptions below. Do NOT change ANY visual details.

============================================================
CHARACTERS IN THIS SCENE (MUST MATCH EXACTLY):
============================================================
{chr(10).join(chars_in_scene)}
============================================================

SCENE #{page_num} - ACTION TO ILLUSTRATE:
{scene_description}

VISUAL STYLE:
- Camera angle: {camera}
- Lighting: {lighting}
- Setting: {environment}

WORLD SETTING: "Digital City" - futuristic friendly city with rounded glowing buildings, floating colorful data streams, blinking lights everywhere.

ABSOLUTE REQUIREMENTS:
1. Pixar/Disney 3D animation quality - EXACT style consistency
2. Characters MUST look IDENTICAL to their descriptions above - same colors, same proportions, same accessories
3. Characters showing the EXACT actions and emotions from the scene description
4. High detail, professional CGI quality
5. Child-friendly, warm, NO scary elements
6. Soft subsurface scattering on fur/skin
7. Magical sparkles and digital particles floating

DO NOT MODIFY CHARACTER APPEARANCES. They must be recognizable across all scenes."""

    async def _generate_image_prompt(self, topic: Dict, title: str) -> str:
        """Genera il prompt per l'immagine di copertina stile Pixar"""

        # Usa la CHARACTER_BIBLE per coerenza visiva
        cyberleo_desc = self.CHARACTER_BIBLE["cyberleo"]

        # Aggiungi helper e villain se presenti
        additional_chars = ""
        if topic.get('helper') and topic['helper'] in self.CHARACTER_BIBLE:
            additional_chars += f"\n\nSECONDARY CHARACTER:\n{self.CHARACTER_BIBLE[topic['helper']]}"
        if topic.get('villain') and topic['villain'] in self.CHARACTER_BIBLE:
            additional_chars += f"\n\nANTAGONIST (in background, small):\n{self.CHARACTER_BIBLE[topic['villain']]}"

        base_prompt = f"""CRITICAL: CHARACTER CONSISTENCY IS MANDATORY

============================================================
MAIN CHARACTER (MUST MATCH EXACTLY):
{cyberleo_desc}
============================================================
{additional_chars}

COVER IMAGE FOR: "{title}"
Theme: {topic['description']}

COMPOSITION:
- CyberLeo centered, looking at camera with friendly brave smile
- Slight low angle to make him look heroic
- Digital City skyline in background (rounded glowing buildings)
- Magical sparkles and data particles floating around

STYLE REQUIREMENTS:
- Pixar/Disney 3D animation quality - EXACT
- Soft volumetric lighting with warm golden hour glow
- Vibrant saturated colors (blues #00D4FF, oranges #FF6B00, purples, teals)
- Depth of field with bokeh effect on background
- Child-friendly, warm, inviting
- High detail, professional CGI quality
- Soft subsurface scattering on fur

CHARACTER MUST BE IDENTICAL to description above - same colors, proportions, accessories.

MOOD: Adventurous, magical, safe, inviting, like a frame from a Pixar movie"""

        return base_prompt

    def _split_content_into_pages(self, content: str) -> List[str]:
        """Divide il contenuto della storia in pagine per le illustrazioni"""
        import re

        if not content:
            return []

        # Dividi per sezioni markdown o paragrafi significativi
        sections = re.split(r'(?=##\s)|(?=\n\n(?=[A-Z"🦁✨]))', content)
        sections = [s.strip() for s in sections if s.strip() and len(s.strip()) > 50]

        final_pages = []
        for section in sections:
            # Se la sezione è troppo lunga, dividila ulteriormente
            if len(section) > 800:
                paragraphs = section.split('\n\n')
                current_page = ''
                for para in paragraphs:
                    if len(current_page) + len(para) > 600:
                        if current_page.strip():
                            final_pages.append(current_page.strip())
                        current_page = para
                    else:
                        current_page += ('\n\n' if current_page else '') + para
                if current_page.strip():
                    final_pages.append(current_page.strip())
            else:
                final_pages.append(section)

        # Se troppo poche pagine, dividi per parole
        if len(final_pages) < 3 and content:
            words = content.split()
            words_per_page = max(100, len(words) // 5)
            final_pages = []
            for i in range(0, len(words), words_per_page):
                page = ' '.join(words[i:i + words_per_page])
                if page.strip():
                    final_pages.append(page.strip())

        return final_pages  # Tutte le pagine avranno un'immagine

    def _create_slug(self, title: str) -> str:
        """Crea uno slug URL-friendly con timestamp per unicità"""
        from datetime import datetime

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

        # Aggiungi timestamp per unicità
        timestamp = datetime.now().strftime('%Y%m%d-%H%M')
        slug = f"{slug[:80]}-{timestamp}"

        return slug


async def main():
    """Test del generatore CyberLeo"""
    logging.basicConfig(level=logging.INFO)

    generator = CyberLeoGenerator()

    print("\n🦁 Testing CyberLeo Story Generator 🦁\n")

    # Get next topic
    topic = generator.get_next_topic()
    print(f"Selected topic: {topic['title']}")
    print(f"Description: {topic['description']}")
    print(f"Moral: {topic['moral']}\n")

    # Generate story
    story = await generator.generate_story(topic)

    if story:
        print(f"✅ Story generated!")
        print(f"Title IT: {story.title}")
        print(f"Title EN: {story.title_en}")
        print(f"Slug: {story.slug}")
        print(f"\nExcerpt: {story.excerpt}")
        print(f"\nContent preview:\n{story.content[:1000]}...")
        print(f"\nImage prompt: {story.cover_image_prompt}")
    else:
        print("❌ Failed to generate story")


if __name__ == "__main__":
    asyncio.run(main())
