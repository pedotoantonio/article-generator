#!/usr/bin/env python3
"""
Pubblica un video CyberLeo come articolo su antoniopedoto.it
"""
import asyncio
import asyncpg
import sys
from datetime import datetime
from config import config


async def publish_video_article():
    """Pubblica l'articolo con il video CyberLeo"""

    # Dettagli del video
    video_filename = "cyberleo_video-cyberleo-e-la-password-magica-20260119-2237.mp4"
    video_path = f"/uploads/videos/{video_filename}"

    # Metadata articolo
    title = "CyberLeo e la Password Magica - Video"
    title_en = "CyberLeo and the Magic Password - Video"
    slug = "cyberleo-e-la-password-magica-video"
    slug_en = "cyberleo-and-the-magic-password-video"

    excerpt = "Guarda il video della nuova avventura di CyberLeo! Scopri insieme al leoncino digitale come creare password forti e sicure per proteggere i tuoi tesori digitali."
    excerpt_en = "Watch CyberLeo's new adventure! Learn with the digital lion cub how to create strong and secure passwords to protect your digital treasures."

    tldr = "CyberLeo insegna ai bambini come creare password sicure con l'aiuto di Password Penny!"
    tldr_en = "CyberLeo teaches kids how to create secure passwords with Password Penny's help!"

    # Contenuto con video embedded
    content = f"""# CyberLeo e la Password Magica

Benvenuti in una nuova avventura con **CyberLeo**, il leoncino digitale con la criniera di fibre ottiche blu e arancio!

## Guarda il Video

<video controls width="100%" poster="/uploads/videos/cyberleo-cover.jpg" style="max-width: 800px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.2);">
  <source src="{video_path}" type="video/mp4">
  Il tuo browser non supporta il tag video.
</video>

---

## La Storia

Nella **Citta Digitale**, CyberLeo incontra la sua amica **Password Penny**, la fatina delle chiavi segrete. Insieme scoprono che il furbo **Hacker Hugo** sta cercando di indovinare le password dei cittadini!

CyberLeo impara che una password forte deve essere:
- **Lunga** - almeno 8 caratteri
- **Mista** - lettere, numeri e simboli
- **Unica** - diversa per ogni sito
- **Segreta** - da non condividere mai!

## Personaggi

- **CyberLeo** - Il nostro eroe, protettore della Citta Digitale
- **Password Penny** - La fatina che custodisce le chiavi segrete
- **Hacker Hugo** - Il corvo furbo (sempre sconfitto!)

## Morale della Storia

> **Una password forte e come una chiave magica!**

Non condividere mai la tua password con nessuno, nemmeno con i migliori amici. Chiedi sempre aiuto ai tuoi genitori quando devi creare una nuova password.

---

## Ricorda!

1. Crea password lunghe e complicate
2. Non usare il tuo nome o la data di nascita
3. Chiedi aiuto a mamma e papa!

---

*Alla prossima avventura con CyberLeo!*
"""

    content_en = f"""# CyberLeo and the Magic Password

Welcome to a new adventure with **CyberLeo**, the digital lion cub with a mane of blue and orange fiber optics!

## Watch the Video

<video controls width="100%" poster="/uploads/videos/cyberleo-cover.jpg" style="max-width: 800px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.2);">
  <source src="{video_path}" type="video/mp4">
  Your browser does not support the video tag.
</video>

---

## The Story

In **Digital City**, CyberLeo meets his friend **Password Penny**, the fairy of secret keys. Together they discover that clever **Hacker Hugo** is trying to guess the citizens' passwords!

CyberLeo learns that a strong password must be:
- **Long** - at least 8 characters
- **Mixed** - letters, numbers and symbols
- **Unique** - different for each site
- **Secret** - never share it!

## Characters

- **CyberLeo** - Our hero, protector of Digital City
- **Password Penny** - The fairy who guards secret keys
- **Hacker Hugo** - The clever crow (always defeated!)

## Moral of the Story

> **A strong password is like a magic key!**

Never share your password with anyone, not even your best friends. Always ask your parents for help when creating a new password.

---

## Remember!

1. Create long and complex passwords
2. Don't use your name or birthday
3. Ask mom and dad for help!

---

*Until the next adventure with CyberLeo!*
"""

    meta_title = "CyberLeo e la Password Magica - Video | Sicurezza per Bambini"
    meta_title_en = "CyberLeo and the Magic Password - Video | Kids Safety"
    meta_description = "Video animato di CyberLeo che insegna ai bambini come creare password sicure. Avventura nella Citta Digitale per imparare la sicurezza online."
    meta_description_en = "Animated video of CyberLeo teaching kids how to create secure passwords. Adventure in Digital City to learn online safety."
    meta_keywords = "cyberleo, password sicure, sicurezza bambini, video animato, educazione digitale, password penny"
    meta_keywords_en = "cyberleo, secure passwords, kids safety, animated video, digital education, password penny"

    now = datetime.utcnow()

    # Query di inserimento
    query = """
        INSERT INTO articles (
            title, slug, excerpt, tldr, content,
            meta_title, meta_description, meta_keywords,
            title_en, slug_en, excerpt_en, tldr_en, content_en,
            meta_title_en, meta_description_en, meta_keywords_en,
            cover_image, image_size, media_type, read_time, read_time_en,
            published, published_en, published_at, published_at_en,
            featured, category_id, author_id, primary_language,
            created_at, updated_at
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
            $11, $12, $13, $14, $15, $16, $17, $18, $19, $20,
            $21, $22, $23, $24, $25, $26, $27, $28, $29, $30, $31
        )
        RETURNING id
    """

    try:
        conn = await asyncpg.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            database=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASSWORD
        )

        # Verifica che lo slug non esista gia
        existing = await conn.fetchval(
            "SELECT id FROM articles WHERE slug = $1 OR slug_en = $2",
            slug, slug_en
        )

        if existing:
            print(f"Articolo con slug '{slug}' esiste gia (ID: {existing})")
            await conn.close()
            return existing

        # Inserisci articolo
        article_id = await conn.fetchval(
            query,
            title,                  # $1
            slug,                   # $2
            excerpt,                # $3
            tldr,                   # $4
            content,                # $5
            meta_title,             # $6
            meta_description,       # $7
            meta_keywords,          # $8
            title_en,               # $9
            slug_en,                # $10
            excerpt_en,             # $11
            tldr_en,                # $12
            content_en,             # $13
            meta_title_en,          # $14
            meta_description_en,    # $15
            meta_keywords_en,       # $16
            video_path,             # $17 - cover_image (usando il video come riferimento)
            70,                     # $18 - image_size
            'video',                # $19 - media_type
            2,                      # $20 - read_time (video ~2 min)
            2,                      # $21 - read_time_en
            True,                   # $22 - published
            True,                   # $23 - published_en
            now,                    # $24 - published_at
            now,                    # $25 - published_at_en
            True,                   # $26 - featured (mettiamo in evidenza!)
            13,                     # $27 - category_id (CyberLeo)
            config.DEFAULT_AUTHOR_ID, # $28 - author_id
            'it',                   # $29 - primary_language
            now,                    # $30 - created_at
            now                     # $31 - updated_at
        )

        print(f"\n{'='*50}")
        print(f"ARTICOLO PUBBLICATO CON SUCCESSO!")
        print(f"{'='*50}")
        print(f"ID: {article_id}")
        print(f"Titolo: {title}")
        print(f"Slug: {slug}")
        print(f"URL IT: https://antoniopedoto.it/articles/{slug}")
        print(f"URL EN: https://antoniopedoto.it/en/articles/{slug_en}")
        print(f"Video: {video_path}")
        print(f"{'='*50}\n")

        # Aggiungi tags
        tags = ["CyberLeo", "Password", "Sicurezza Bambini", "Video", "Educazione Digitale"]
        for tag_name in tags:
            tag_slug = tag_name.lower().replace(' ', '-')

            # Get or create tag
            tag_id = await conn.fetchval(
                "SELECT id FROM tags WHERE slug = $1",
                tag_slug
            )

            if not tag_id:
                tag_id = await conn.fetchval(
                    """INSERT INTO tags (name, slug, name_en, slug_en)
                       VALUES ($1, $2, $1, $2)
                       RETURNING id""",
                    tag_name, tag_slug
                )
                print(f"  Tag creato: {tag_name}")

            # Link tag to article
            await conn.execute(
                """INSERT INTO article_tags (article_id, tag_id)
                   VALUES ($1, $2)
                   ON CONFLICT DO NOTHING""",
                article_id, tag_id
            )

        print(f"Tags aggiunti: {', '.join(tags)}")

        await conn.close()
        return article_id

    except Exception as e:
        print(f"Errore: {e}")
        return None


if __name__ == "__main__":
    article_id = asyncio.run(publish_video_article())
    sys.exit(0 if article_id else 1)
