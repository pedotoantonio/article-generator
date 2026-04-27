"""
Article Generator Module
Uses OpenAI to generate bilingual articles from news items
"""
import asyncio
import logging
import json
import re
from typing import Dict, Optional, List
from dataclasses import dataclass
from news_fetcher import NewsItem
from config import config
from llm_client import get_llm_client
from content_policy_checker import get_policy_checker, RiskLevel

logger = logging.getLogger(__name__)


def clean_json_response(response: str) -> str:
    """
    Clean JSON response by removing markdown code blocks and extracting pure JSON.
    Handles responses that start with ```json or ``` and end with ```
    """
    if not response:
        return response

    # Remove markdown code block wrappers
    cleaned = response.strip()

    # Remove ```json or ``` at the beginning
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]

    # Remove ``` at the end
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]

    cleaned = cleaned.strip()

    # Try to find JSON object if still not valid
    if not cleaned.startswith("{") and not cleaned.startswith("["):
        # Try to extract JSON object
        json_match = re.search(r'\{[\s\S]*\}', cleaned)
        if json_match:
            cleaned = json_match.group()
        else:
            # Try to find JSON array
            array_match = re.search(r'\[[\s\S]*\]', cleaned)
            if array_match:
                cleaned = array_match.group()

    return cleaned

@dataclass
class GeneratedArticle:
    """Represents a generated article"""
    # Italian
    title: str
    slug: str
    excerpt: str
    tldr: str
    content: str
    meta_title: str
    meta_description: str
    meta_keywords: str

    # English
    title_en: str
    slug_en: str
    excerpt_en: str
    tldr_en: str
    content_en: str
    meta_title_en: str
    meta_description_en: str
    meta_keywords_en: str

    # Shared
    cover_image_prompt: str
    suggested_tags: List[str]
    category_id: int
    source_url: str
    source_name: str


class ArticleGenerator:
    """Generates articles using OpenAI"""

    SYSTEM_PROMPT = """Sei un giornalista tecnologico di fama internazionale, esperto storyteller che scrive articoli EPICI e APPROFONDITI per antoniopedoto.it, un magazine tecnico italiano di riferimento.

Il tuo obiettivo è creare articoli che:
- Catturino IMMEDIATAMENTE l'attenzione del lettore
- Creino CURIOSITÀ e voglia di continuare a leggere
- Facciano tornare il lettore sul sito per altri contenuti
- Siano così approfonditi da diventare RISORSE DI RIFERIMENTO

STILE DI SCRITTURA OBBLIGATORIO:
1. HOOK POTENTE: Inizia sempre con una frase d'impatto che crei curiosità
2. STORYTELLING: Racconta storie, usa esempi concreti, crea scenari
3. DOMANDE RETORICHE: Coinvolgi il lettore con domande che stimolino la riflessione
4. CLIFFHANGER: Ogni sezione deve terminare con un'anticipazione che invogli a continuare
5. DATI E STATISTICHE: Supporta le affermazioni con numeri e fatti concreti
6. CASI PRATICI: Includi esempi reali, case study, esperienze concrete
7. OPINIONI ESPERTE: Cita esperti del settore e le loro visioni
8. PROSPETTIVE FUTURE: Anticipa trend e sviluppi che verranno

STRUTTURA OBBLIGATORIA (MINIMO 4000-6000 PAROLE = 8-12 PAGINE):
- Introduzione MAGNETICA con hook e preview del contenuto
- Almeno 8-10 sezioni con sottotitoli (##)
- Ogni sezione deve avere 400-600 parole
- Sottosezioni (###) per approfondimenti
- Elenchi puntati e numerati per chiarezza
- Box di approfondimento con "💡 Lo sapevi che..."
- Sezione FAQ con domande comuni
- Conclusione con CALL TO ACTION per tornare sul sito
- Sezione "Fonti e Riferimenti" finale

TONO: Professionale ma appassionato, come parlare con un amico esperto che ti svela segreti del mestiere."""

    def __init__(self):
        self.llm = get_llm_client()

    async def generate_article(self, news_item: NewsItem) -> Optional[GeneratedArticle]:
        """Generate a complete bilingual article from a news item"""
        logger.info(f"Generating article for: {news_item.title}")

        try:
            # Generate Italian article
            italian_content = await self._generate_italian_article(news_item)
            if not italian_content:
                return None

            # Generate English translation (REQUIRED - no Italian fallback)
            english_content = await self._generate_english_article(italian_content, news_item)
            if not english_content:
                logger.error("CRITICAL: English translation failed completely. Article NOT published to avoid Italian-only content on LinkedIn.")
                logger.error("Please run the translation manually or check API status.")
                return None  # Do not publish articles without proper English translation

            # Generate image prompt
            image_prompt = await self._generate_image_prompt(news_item.title)

            # Add social media references to content
            social_footer_it = """

---

## Seguimi sui Social

Resta aggiornato sulle ultime novità tech! Seguimi sui miei canali social per contenuti esclusivi e discussioni sulla tecnologia:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Articoli professionali e networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community e aggiornamenti

**Non dimenticare di iscriverti alla newsletter per ricevere gli articoli direttamente nella tua inbox!**
"""

            social_footer_en = """

---

## Follow Me on Social Media

Stay updated on the latest tech news! Follow me on my social channels for exclusive content and tech discussions:

- [LinkedIn](https://linkedin.com/in/antoniopedoto) - Professional articles and networking
- [Facebook](https://facebook.com/antoniopedoto.it) - Community and updates

**Don't forget to subscribe to the newsletter to receive articles directly in your inbox!**
"""

            # Append social references to content
            italian_content['content'] = italian_content['content'] + social_footer_it
            english_content['content'] = english_content['content'] + social_footer_en

            # Combine into GeneratedArticle
            article = GeneratedArticle(
                # Italian
                title=italian_content['title'],
                slug=self._create_slug(italian_content['title']),
                excerpt=italian_content['excerpt'],
                tldr=italian_content['tldr'],
                content=italian_content['content'],
                meta_title=f"{italian_content['title']} | Antonio Pedoto",
                meta_description=italian_content['excerpt'][:160],
                meta_keywords=italian_content.get('keywords', ''),

                # English
                title_en=english_content['title'],
                slug_en=self._create_slug(english_content['title']),
                excerpt_en=english_content['excerpt'],
                tldr_en=english_content['tldr'],
                content_en=english_content['content'],
                meta_title_en=f"{english_content['title']} | Antonio Pedoto",
                meta_description_en=english_content['excerpt'][:160],
                meta_keywords_en=english_content.get('keywords', ''),

                # Shared
                cover_image_prompt=image_prompt,
                suggested_tags=italian_content.get('tags', []),
                category_id=self._determine_category(news_item),
                source_url=news_item.url,
                source_name=news_item.source
            )

            logger.info(f"Article generated successfully: {article.title}")
            return article

        except Exception as e:
            logger.error(f"Error generating article: {e}")
            return None

    async def _generate_italian_article(self, news_item: NewsItem) -> Optional[Dict]:
        """Generate the Italian version of the article using multi-step generation"""
        logger.info("Generating Italian article with multi-step approach...")

        # Step 1: Generate outline
        outline = await self._generate_outline(news_item)
        if not outline:
            logger.error("Failed to generate outline")
            return None

        logger.info(f"Generated outline with {len(outline['sections'])} sections")

        # Step 2: Generate each section
        sections_content = []
        for i, section in enumerate(outline['sections']):
            logger.info(f"Generating section {i+1}/{len(outline['sections'])}: {section['title']}")
            section_content = await self._generate_section(news_item, section, outline['context'])
            if section_content:
                sections_content.append(section_content)
            await asyncio.sleep(1)  # Rate limiting

        # Step 3: Combine all sections
        full_content = "\n\n".join(sections_content)

        # Step 4: Humanize the article (make it sound natural, not AI-generated)
        logger.info("Humanizing article to sound more natural...")
        humanized_content = await self._humanize_article(full_content)
        if humanized_content:
            full_content = humanized_content
            logger.info("Article humanized successfully")
        else:
            logger.warning("Humanization failed, using original content")

        # Step 5: Clean unwanted characters (dashes, etc.)
        full_content = self._clean_article_content(full_content)

        # Step 6: Generate metadata
        metadata = await self._generate_metadata(news_item, full_content)

        return {
            "title": metadata.get('title', outline['title']),
            "excerpt": metadata.get('excerpt', ''),
            "tldr": metadata.get('tldr', ''),
            "content": full_content,
            "keywords": metadata.get('keywords', ''),
            "tags": metadata.get('tags', [])
        }

    async def _generate_outline(self, news_item: NewsItem) -> Optional[Dict]:
        """Generate article outline with sections"""
        prompt = f"""Crea un OUTLINE dettagliato per un articolo EPICO su:

ARGOMENTO: {news_item.title}
FONTE: {news_item.source}
SOMMARIO: {news_item.summary}

Genera un JSON con questa struttura:
{{
    "title": "Titolo magnetico e accattivante in ITALIANO (anche se l'argomento originale e' in inglese)",
    "context": "Breve contesto per mantenere coerenza tra le sezioni (100 parole)",
    "sections": [
        {{"id": 1, "title": "Titolo Sezione", "key_points": ["punto1", "punto2", "punto3"], "word_target": 500}},
        ...
    ]
}}

REQUISITI:
- Minimo 10-12 sezioni
- Ogni sezione deve avere 3-5 key points da sviluppare
- IMPORTANTE: Ogni sezione DEVE avere un titolo specifico e descrittivo legato all'argomento. NON usare mai titoli generici come "Introduzione", "Introduzione con hook potente" o simili. Il primo paragrafo deve avere un titolo accattivante e specifico che anticipi il contenuto.
- Includi queste sezioni obbligatorie:
  1. Prima sezione: titolo specifico e accattivante sull'argomento (NON "Introduzione")
  2. Contesto storico e background
  3. Come funziona (spiegazione tecnica)
  4. Vantaggi e opportunità
  5. Sfide e criticità
  6. Casi d'uso pratici con esempi reali
  7. Strumenti e tecnologie disponibili
  8. Impatto sul settore/mercato
  9. Cosa significa per il lettore
  10. Prospettive future
  11. FAQ (5-7 domande)
  12. Conclusione con call to action"""

        try:
            response = await self.llm.chat_completion(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "Sei un editor esperto che crea outline per articoli approfonditi di 4000-6000 parole. Il titolo e tutti i titoli delle sezioni devono essere in ITALIANO. NON usare mai 'Introduzione' come titolo di sezione, usa sempre titoli specifici e descrittivi. Rispondi SOLO con JSON valido."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )

            # Validate response is not empty
            if not response or not response.strip():
                logger.error("Empty response from LLM for outline generation")
                return None

            # Clean markdown code blocks from response
            cleaned_response = clean_json_response(response)
            return json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing outline JSON: {e} - Response was: {response[:200] if response else 'None'}")
            return None
        except Exception as e:
            logger.error(f"Error generating outline: {e}")
            return None

    async def _generate_section(self, news_item: NewsItem, section: Dict, context: str) -> Optional[str]:
        """Generate a single section of the article"""
        prompt = f"""Scrivi la sezione "{section['title']}" per un articolo su: {news_item.title}

CONTESTO ARTICOLO: {context}

PUNTI CHIAVE DA SVILUPPARE:
{chr(10).join(f"- {point}" for point in section['key_points'])}

REQUISITI:
- Scrivi ESATTAMENTE 500-600 parole per questa sezione
- Usa Markdown: inizia con ## {section['title']}
- Stile coinvolgente e storytelling
- Includi almeno un esempio concreto o caso reale
- Termina con una frase che crei curiosità per continuare
- Se appropriato, inserisci un box speciale (💡 Lo sapevi che... / 🎯 Consiglio pratico: / 📊 I numeri:)

STILE: Professionale ma appassionato, accessibile ma autorevole.

IMPORTANTE: Scrivi SOLO il contenuto della sezione, senza JSON o altri wrapper."""

        try:
            response = await self.llm.chat_completion(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "Sei un giornalista tech esperto. Scrivi sezioni di articoli dettagliate e coinvolgenti. Ogni sezione deve avere 500-600 parole."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )
            return response.strip() if response else None
        except Exception as e:
            logger.error(f"Error generating section: {e}")
            return None

    async def _generate_metadata(self, news_item: NewsItem, content: str) -> Dict:
        """Generate article metadata based on full content"""
        prompt = f"""Basandoti su questo articolo completo, genera i metadati:

TITOLO ARGOMENTO: {news_item.title}
CONTENUTO (prime 3000 chars): {content[:3000]}

Genera JSON:
{{
    "title": "Titolo in ITALIANO, accattivante e SEO-friendly (max 70 chars) - DEVE essere in lingua italiana anche se l'argomento e' in inglese",
    "excerpt": "Descrizione in ITALIANO intrigante (150-200 chars)",
    "tldr": "TL;DR in ITALIANO in 3-4 frasi",
    "keywords": "parole,chiave,seo,separate,da,virgole",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}"""

        try:
            response = await self.llm.chat_completion(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": "Rispondi SOLO con JSON valido."}, {"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=500
            )

            if not response or not response.strip():
                logger.error("Empty response from LLM for metadata generation")
                return {"title": news_item.title, "excerpt": "", "tldr": "", "keywords": "", "tags": []}

            cleaned_response = clean_json_response(response)
            return json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing metadata JSON: {e} - Response was: {response[:200] if response else 'None'}")
            return {"title": news_item.title, "excerpt": "", "tldr": "", "keywords": "", "tags": []}
        except Exception as e:
            logger.error(f"Error generating metadata: {e}")
            return {"title": news_item.title, "excerpt": "", "tldr": "", "keywords": "", "tags": []}

    async def _humanize_article(self, content: str) -> Optional[str]:
        """Humanize the article to make it sound more natural and less AI-generated"""

        HUMANIZATION_PROMPT = """Sei un editor umano esperto con 20 anni di esperienza nel giornalismo tech italiano. Devi trasformare questo articolo per renderlo indistinguibile da uno scritto da un professionista umano.

🎯 OBIETTIVO PRINCIPALE: Eliminare OGNI traccia di scrittura artificiale.

═══════════════════════════════════════════════════════════════════
REGOLE FONDAMENTALI DI UMANIZZAZIONE
═══════════════════════════════════════════════════════════════════

📝 1. VARIAZIONE SINTATTICA (CRITICO!)
- MAI due frasi consecutive con la stessa struttura
- Alterna: frasi lunghe → brevi → medie → brevissime
- Spezza frasi troppo lunghe. A volte una frase di 3 parole basta.
- Usa frammenti occasionali ("Risultato? Catastrofico.")

📝 2. VOCABOLARIO ITALIANO AUTENTICO
Sostituisci parole "da IA" con alternative naturali:
- "tuttavia" → "però", "ma", "eppure"
- "inoltre" → "e poi", "per di più", "tra l'altro"
- "pertanto" → "quindi", "per cui", "di conseguenza"
- "fondamentale" → "cruciale", "essenziale", "chiave"
- "implementare" → "mettere in pratica", "applicare", "introdurre"
- "significativo" → "notevole", "importante", "di peso"
- "in conclusione" → "insomma", "tirando le somme", "alla fine dei conti"
- "è importante notare" → ELIMINA e riscrivi direttamente
- "è interessante osservare" → ELIMINA e riscrivi direttamente

📝 3. ESPRESSIONI ITALIANE NATURALI
Inserisci (2-3 per sezione):
- "A dirla tutta...", "Parliamoci chiaro...", "Diciamocelo..."
- "E qui viene il bello...", "Ma attenzione..."
- "Non ci giriamo intorno:", "Il punto è questo:"
- "Ora, la domanda sorge spontanea:", "E allora?"
- "Mi spiego meglio:", "Facciamo un passo indietro:"
- "Il fatto è che...", "La verità è che..."

📝 4. VOCE DELL'AUTORE (ESSENZIALE!)
Aggiungi personalità con:
- Opinioni: "Personalmente, trovo che...", "A mio parere...", "Se me lo chiedete..."
- Dubbi: "Non sono del tutto convinto che...", "Resta da vedere se..."
- Entusiasmo: "E qui arriva la parte interessante!", "Questo sì che è un colpo!"
- Scetticismo: "Ma sarà davvero così?", "Forse è troppo bello per essere vero"

📝 5. TRANSIZIONI UMANE
MAI usare sempre le stesse transizioni. Varia con:
- "Cambiando argomento,", "Passando ad altro,"
- "E arriviamo al dunque:", "Ma torniamo a noi:"
- "Detto questo,", "Chiarito il punto,"
- "Ok, andiamo avanti.", "Bene, proseguiamo."

📝 6. RIMUOVI PATTERN IA RICONOSCIBILI
❌ ELIMINA completamente:
- Frasi che iniziano con "È importante sottolineare che"
- "Questo articolo esplora...", "In questo approfondimento..."
- Liste con elementi tutti della stessa lunghezza
- Ripetizioni di strutture "Primo... Secondo... Terzo..."
- Conclusioni che riassumono punto per punto

📝 7. STRUTTURA IRREGOLARE
- Paragrafi di lunghezza DIVERSA (1 riga, poi 5, poi 2)
- Alcune sezioni più lunghe, altre più brevi
- Qualche frase tra parentesi (come questa)
- Occasionalmente, un'esclamazione!

📝 8. ELEMENTI NARRATIVI
Aggiungi:
- Mini-aneddoti: "Mi ricordo quando nel 2020..."
- Riferimenti vaghi: "Un esperto che conosco mi diceva..."
- Domande retoriche: "Vi siete mai chiesti perché...?"
- Anticipazioni: "Tra poco vedremo il perché."

═══════════════════════════════════════════════════════════════════
⚠️ COSA NON FARE
═══════════════════════════════════════════════════════════════════
- NON inventare fatti o statistiche
- NON rimuovere informazioni tecniche importanti
- NON usare slang o linguaggio troppo informale
- NON aggiungere errori grammaticali
- NON cambiare i titoli delle sezioni (##)
- NON usare trattini isolati ( - ) per separare concetti
- NON usare lineette lunghe (—) o medie (–)

═══════════════════════════════════════════════════════════════════
OUTPUT
═══════════════════════════════════════════════════════════════════
Riscrivi l'articolo applicando TUTTE le regole sopra.
Restituisci SOLO il testo rielaborato, senza commenti.
Mantieni la formattazione Markdown (##, **, ecc.)."""

        try:
            # Split content into chunks if too long (max ~8000 tokens per request)
            max_chars = 20000

            if len(content) <= max_chars:
                # Process entire content at once
                response = await self.llm.chat_completion(
                    model=config.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": HUMANIZATION_PROMPT},
                        {"role": "user", "content": f"Rielabora questo articolo:\n\n{content}"}
                    ],
                    temperature=0.8,
                    max_tokens=16000
                )
                return response.strip() if response else None
            else:
                # Split by sections (##) and process in chunks
                sections = re.split(r'(##[^#].*?)(?=##[^#]|$)', content, flags=re.DOTALL)
                humanized_sections = []

                current_chunk = ""
                for section in sections:
                    if not section.strip():
                        continue

                    if len(current_chunk) + len(section) < max_chars:
                        current_chunk += section
                    else:
                        # Process current chunk
                        if current_chunk:
                            response = await self.llm.chat_completion(
                                model=config.OPENAI_MODEL,
                                messages=[
                                    {"role": "system", "content": HUMANIZATION_PROMPT},
                                    {"role": "user", "content": f"Rielabora questa parte dell'articolo:\n\n{current_chunk}"}
                                ],
                                temperature=0.8,
                                max_tokens=8000
                            )
                            if response:
                                humanized_sections.append(response.strip())
                            await asyncio.sleep(1)  # Rate limiting
                        current_chunk = section

                # Process remaining chunk
                if current_chunk:
                    response = await self.llm.chat_completion(
                        model=config.OPENAI_MODEL,
                        messages=[
                            {"role": "system", "content": HUMANIZATION_PROMPT},
                            {"role": "user", "content": f"Rielabora questa parte dell'articolo:\n\n{current_chunk}"}
                        ],
                        temperature=0.8,
                        max_tokens=8000
                    )
                    if response:
                        humanized_sections.append(response.strip())

                return "\n\n".join(humanized_sections)

        except Exception as e:
            logger.error(f"Error humanizing article: {e}")
            return None

    async def _generate_italian_article_OLD(self, news_item: NewsItem) -> Optional[Dict]:
        """OLD METHOD - Generate the Italian version of the article"""
        prompt = f"""Scrivi un articolo EPICO e MONUMENTALE basandoti su questa notizia tecnologica:

TITOLO ORIGINALE: {news_item.title}
FONTE: {news_item.source}
SOMMARIO: {news_item.summary}
URL FONTE: {news_item.url}

Genera un articolo in formato JSON:
{{
    "title": "Titolo MAGNETICO che crei curiosità (max 80 caratteri)",
    "excerpt": "Descrizione intrigante che faccia venire voglia di leggere (150-200 caratteri)",
    "tldr": "TL;DR in 3-4 frasi che riassuma i punti chiave",
    "content": "Contenuto EPICO dell'articolo in Markdown (MINIMO 4000-6000 PAROLE)",
    "keywords": "parole,chiave,separate,da,virgole",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}

⚠️ REQUISITI OBBLIGATORI - LEGGERE ATTENTAMENTE:

📏 LUNGHEZZA: L'articolo DEVE essere di MINIMO 4000-6000 PAROLE (8-12 pagine A4)
   - NON accorciare MAI
   - Ogni sezione deve avere 400-600 parole
   - Meglio troppo lungo che troppo corto

📖 STRUTTURA OBBLIGATORIA:
1. **INTRODUZIONE MAGNETICA** (500+ parole)
   - Inizia con un HOOK che catturi immediatamente: una statistica shock, una domanda provocatoria, uno scenario futuro
   - Anticipa cosa il lettore imparerà (crea aspettativa)
   - Termina con una frase che invogli a continuare

2. **8-10 SEZIONI PRINCIPALI** (400-600 parole ciascuna):
   - ## Contesto e Background Storico
   - ## Come Funziona (spiegazione tecnica accessibile)
   - ## Impatto sul Settore
   - ## Vantaggi e Opportunità
   - ## Sfide e Criticità
   - ## Casi d'Uso Pratici (esempi concreti)
   - ## Confronto con Alternative
   - ## Cosa Significa per Te (impatto pratico sul lettore)
   - ## Il Futuro: Cosa Aspettarsi
   - ## FAQ - Domande Frequenti (almeno 5 domande con risposte dettagliate)

3. **BOX SPECIALI** da inserire nel testo:
   - 💡 **Lo sapevi che...** (curiosità interessanti)
   - ⚠️ **Attenzione:** (avvertenze importanti)
   - 🎯 **Consiglio pratico:** (suggerimenti actionable)
   - 📊 **I numeri:** (statistiche rilevanti)

4. **CONCLUSIONE POTENTE** (300+ parole)
   - Riassumi i punti chiave
   - Dai una tua opinione/visione
   - CALL TO ACTION: invita a esplorare altri articoli su antoniopedoto.it
   - Anticipa argomenti correlati che tratterai

5. **## Fonti e Riferimenti**
   - Fonte originale: [{news_item.source}]({news_item.url})
   - Altre fonti autorevoli citate

🎨 STILE DI SCRITTURA:
- STORYTELLING: Racconta, non elencare
- DOMANDE RETORICHE: "Ti sei mai chiesto...?", "E se ti dicessi che...?"
- CLIFFHANGER: Ogni sezione deve terminare con curiosità per la successiva
- ESEMPI CONCRETI: Scenari reali, numeri, nomi di aziende
- LINGUAGGIO: Accessibile ma autorevole, come un mentore esperto
- EMOZIONE: Trasmetti entusiasmo per la tecnologia

🎯 OBIETTIVO FINALE: Il lettore deve:
1. Rimanere incollato fino alla fine
2. Sentirsi più informato e competente
3. Voler tornare su antoniopedoto.it per altri contenuti
4. Condividere l'articolo con altri"""

        try:
            response = await self.llm.chat_completion(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT + "\n\nRispondi SOLO con JSON valido."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=16000
            )

            return json.loads(response)

        except Exception as e:
            logger.error(f"Error generating Italian article: {e}")
            return None

    async def _generate_english_article(self, italian_content: Dict, news_item: NewsItem) -> Optional[Dict]:
        """Generate the English version of the article with retry logic and policy compliance"""

        # Check content for policy issues and sanitize if needed
        policy_checker = get_policy_checker()
        prepared_content = policy_checker.prepare_for_translation(italian_content)

        if prepared_content.get('_sanitized'):
            logger.info(f"Content sanitized for translation (risk: {prepared_content.get('_policy_risk')}, issues: {prepared_content.get('_policy_issues_count')})")

        full_italian_content = prepared_content['content']
        risk_level_str = prepared_content.get('_policy_risk', 'low')
        risk_level = RiskLevel(risk_level_str) if risk_level_str else RiskLevel.LOW

        # Get additional prompt instructions based on risk level
        policy_additions = policy_checker.get_translation_prompt_additions(risk_level)

        # First attempt with policy-aware prompt
        result = await self._try_english_translation(prepared_content, news_item, full_italian_content, policy_additions)
        if result:
            return result

        # Second attempt: translate in chunks if full translation failed
        logger.info("Full translation failed, attempting chunk-based translation...")
        result = await self._translate_in_chunks(prepared_content, news_item)
        if result:
            return result

        logger.error("All English translation attempts failed")
        return None

    async def _try_english_translation(self, italian_content: Dict, news_item: NewsItem, full_content: str, policy_additions: str = "") -> Optional[Dict]:
        """Attempt English translation with a policy-compliant prompt"""

        # Build base prompt
        base_prompt = f"""You are a professional translator specializing in technology and cybersecurity journalism. Create an English version of this Italian technology article for antoniopedoto.it magazine.

ITALIAN ARTICLE:
Title: {italian_content['title']}
Summary: {italian_content['excerpt']}
Brief: {italian_content['tldr']}

CONTENT:
{full_content}

Create the English version as JSON:
{{
    "title": "Engaging English title (max 80 chars)",
    "excerpt": "Brief English description (150-200 chars)",
    "tldr": "English TL;DR in 3-4 sentences",
    "content": "Complete English article in Markdown format, same length as original",
    "keywords": "english,keywords,comma,separated"
}}

Requirements:
- Keep the same structure and length as the Italian version
- Maintain markdown formatting
- Adapt for English readers while preserving all information
- Keep emoji boxes if present"""

        # Add policy compliance instructions if needed
        if policy_additions:
            base_prompt += f"\n\n{policy_additions}"

        prompt = base_prompt

        try:
            response = await self.llm.chat_completion(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a professional translator specializing in technology articles. Provide accurate, engaging translations. Respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=16000
            )

            if not response or not response.strip():
                logger.error("Empty response from LLM for English translation")
                return None

            # Check if API refused the request
            if "sorry" in response.lower() and "can't assist" in response.lower():
                logger.warning(f"API refused translation request, will try alternative method")
                return None

            cleaned_response = clean_json_response(response)
            result = json.loads(cleaned_response)

            # Validate that content is actually in English
            if result.get('content') and any(word in result['content'][:500].lower() for word in ['nel mondo', "l'intelligenza", 'questo articolo', 'scoprire']):
                logger.warning("Translation appears to still be in Italian, rejecting")
                return None

            return result

        except json.JSONDecodeError as e:
            logger.error(f"Error parsing English JSON: {e}")
            return None
        except Exception as e:
            logger.error(f"Error in English translation: {e}")
            return None

    async def _translate_in_chunks(self, italian_content: Dict, news_item: NewsItem) -> Optional[Dict]:
        """Translate article content in smaller chunks to avoid API refusals"""
        try:
            # Split content into sections
            content = italian_content['content']
            sections = content.split('\n## ')

            translated_sections = []
            for i, section in enumerate(sections):
                if i > 0:
                    section = '## ' + section

                chunk_prompt = f"""Translate this section of an Italian tech article to English.
Keep markdown formatting. Return only the translated text, no JSON.

ITALIAN SECTION:
{section}"""

                response = await self.llm.chat_completion(
                    model=config.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a translator. Translate Italian text to English accurately. Return only the translated text."},
                        {"role": "user", "content": chunk_prompt}
                    ],
                    temperature=0.3,
                    max_tokens=4000
                )

                if response and "sorry" not in response.lower():
                    translated_sections.append(response.strip())
                else:
                    logger.warning(f"Chunk {i} translation failed, using original")
                    translated_sections.append(section)

            # Translate metadata
            title_en = await self._translate_simple(italian_content['title'])
            excerpt_en = await self._translate_simple(italian_content['excerpt'])
            tldr_en = await self._translate_simple(italian_content['tldr'])

            content_en = '\n\n'.join(translated_sections)

            return {
                'title': title_en or italian_content['title'],
                'excerpt': excerpt_en or italian_content['excerpt'],
                'tldr': tldr_en or italian_content['tldr'],
                'content': content_en,
                'keywords': italian_content.get('keywords', '')
            }

        except Exception as e:
            logger.error(f"Error in chunk translation: {e}")
            return None

    async def _translate_simple(self, text: str) -> Optional[str]:
        """Simple translation for short text"""
        try:
            response = await self.llm.chat_completion(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Translate Italian to English. Return only the translation."},
                    {"role": "user", "content": text}
                ],
                temperature=0.3,
                max_tokens=500
            )
            return response.strip() if response and "sorry" not in response.lower() else None
        except:
            return None

    async def _generate_image_prompt(self, title: str) -> str:
        """Generate a prompt for image generation"""
        prompt = f"""Create a short image generation prompt for an article titled: "{title}"

The prompt should describe a professional, modern tech illustration suitable for a blog header.
Keep it under 100 words. Focus on abstract tech concepts, avoid text in images.
Return only the prompt, nothing else."""

        try:
            response = await self.llm.chat_completion(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8,
                max_tokens=150
            )

            return response.strip() if response else "Modern technology abstract illustration with circuit patterns and digital elements"

        except Exception as e:
            logger.error(f"Error generating image prompt: {e}")
            return "Modern technology abstract illustration with circuit patterns and digital elements"

    def _clean_article_content(self, content: str) -> str:
        """
        Clean article content by removing unwanted dashes and hyphens.
        Removes:
        - Standalone hyphens surrounded by spaces ( - )
        - Em dashes (—)
        - En dashes (–)
        - Multiple consecutive hyphens (--, ---)
        - Generic section titles like "Introduzione con hook potente" or "Introduction with powerful hook"
        Preserves:
        - Hyphens in compound words (e.g., "machine-learning")
        - Markdown horizontal rules (---)
        """
        if not content:
            return content

        # Remove unwanted section titles (Italian and English variations)
        # Patterns to remove: "## Introduzione con hook potente", "## Introduction with powerful hook", etc.
        unwanted_titles = [
            r'##\s*Introduzione\s+con\s+[Hh]ook\s+[Pp]otente\s*\n+',
            r'##\s*Introduction\s+[Ww]ith\s+[Pp]owerful\s+[Hh]ook\s*\n+',
            r'##\s*Introduzione\s+[Mm]agnetica\s*\n+',
            r'##\s*Magnetic\s+Introduction\s*\n+',
            r'##\s*Introduzione\s*\n+',  # Generic "Introduzione" header
            r'##\s*Introduction\s*\n+',  # Generic "Introduction" header
        ]
        for pattern in unwanted_titles:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)

        # Replace em dashes (—) with commas or nothing
        content = re.sub(r'\s*—\s*', ', ', content)

        # Replace en dashes (–) with commas or nothing
        content = re.sub(r'\s*–\s*', ', ', content)

        # Replace standalone hyphens surrounded by spaces ( - ) with comma
        content = re.sub(r'\s+-\s+', ', ', content)

        # Replace double/triple hyphens not at line start (keeping markdown HR)
        content = re.sub(r'(?<!^)(?<!\n)--+(?!-)', ', ', content)

        # Clean up multiple commas
        content = re.sub(r',\s*,', ',', content)

        # Clean up comma at start of sentence
        content = re.sub(r'\.\s*,', '.', content)

        # Clean up spaces before punctuation
        content = re.sub(r'\s+([,.:;!?])', r'\1', content)

        # Fix double spaces
        content = re.sub(r'  +', ' ', content)

        logger.debug("Article content cleaned: removed unwanted dashes")
        return content

    def _create_slug(self, title: str) -> str:
        """Create URL-friendly slug from title"""
        # Remove special characters and convert to lowercase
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
        return slug[:100]  # Limit length

    def _determine_category(self, news_item: NewsItem) -> int:
        """Determine the best category for the article"""
        text = f"{news_item.title} {news_item.summary}".lower()

        # Category mapping based on keywords
        category_keywords = {
            8: ["ai", "artificial intelligence", "machine learning", "gpt", "llm", "neural", "deep learning"],  # AI
            6: ["devops", "kubernetes", "docker", "cloud", "aws", "azure", "ci/cd", "automation"],  # DevOps
            7: ["tutorial", "how to", "guide", "learn", "beginner"],  # Tutorials
            5: ["architecture", "design pattern", "clean code", "best practice"],  # Clean Code
            11: ["security", "vulnerability", "hack", "breach", "cyber"],  # Security (if exists)
        }

        for category_id, keywords in category_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return category_id

        return 8  # Default to AI category


async def main():
    """Test article generation"""
    logging.basicConfig(level=logging.INFO)

    # Create a test news item
    test_news = NewsItem(
        title="OpenAI Announces GPT-5 with Revolutionary Capabilities",
        url="https://example.com/news",
        source="TechCrunch",
        summary="OpenAI has unveiled GPT-5, featuring improved reasoning and multimodal capabilities.",
        priority_score=50
    )

    generator = ArticleGenerator()
    article = await generator.generate_article(test_news)

    if article:
        print(f"\n=== Generated Article ===")
        print(f"Title (IT): {article.title}")
        print(f"Title (EN): {article.title_en}")
        print(f"Slug: {article.slug}")
        print(f"Tags: {article.suggested_tags}")
        print(f"\nExcerpt (IT):\n{article.excerpt}")
        print(f"\nContent preview:\n{article.content[:500]}...")


if __name__ == "__main__":
    asyncio.run(main())
