#!/usr/bin/env python3
"""
Add AXON project to antoniopedoto.it projects
"""
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# PROGETTO AXON - Contenuto dettagliato
# ============================================================================

PROJECT_DATA = {
    # Italiano
    "title": "AXON - AI Exchange Open Network",
    "slug": "axon-ai-exchange-open-network",
    "description": "Rete AI comunitaria P2P distribuita che permette di usare intelligenza artificiale gratuitamente contribuendo con la potenza computazionale inutilizzata. Zero costi, privacy totale, sovranità digitale europea.",
    "long_description": """## AXON: La rete AI che pensa insieme

AXON (AI Exchange Open Network) è una rete comunitaria distribuita che rivoluziona l'accesso all'intelligenza artificiale. Invece di pagare abbonamenti costosi a big tech americane, gli utenti contribuiscono con la potenza computazionale inutilizzata dei propri dispositivi e ricevono in cambio crediti per utilizzare AI gratuitamente.

### Il Problema che AXON Risolve

L'accesso ai migliori modelli AI oggi costa tra €18 e €30 al mese. Per privati, piccole imprese, scuole e organizzazioni no-profit questo rappresenta una barriera insormontabile. Inoltre, ogni query inviata a servizi centralizzati comporta:

- **Costi elevati**: abbonamenti inaccessibili per molti
- **Privacy compromessa**: dati che viaggiano verso server stranieri
- **Dipendenza tecnologica**: nessun controllo sull'infrastruttura
- **Spreco di risorse**: miliardi di PC inutilizzati nel mondo

### Come Funziona

Il principio è semplice: **dai potenza quando non la usi, ricevi AI illimitata quando ne hai bisogno**.

#### Architettura Distribuita

1. **Nodo Contributore**: PC o server che esegue un modello LLM (Llama, Mistral, Phi, Gemma) tramite Ollama
2. **Router/Orchestratore**: Seleziona il nodo ottimale per ogni richiesta bilanciando qualità, latenza e disponibilità
3. **Registry Distribuito**: Catalogo di tutti i nodi attivi implementato su Redis
4. **QoS Monitor**: Sistema che misura e certifica la qualità di ogni nodo

#### Sistema di Qualità

Ogni nodo viene valutato su quattro metriche:
- Latenza di risposta (25%)
- Uptime (25%)
- Qualità output (30%)
- Hardware (20%)

I nodi sono classificati in tier (A, B, C) che determinano priorità e moltiplicatori di crediti.

### Sistema di Crediti

I crediti sono interni alla piattaforma (niente criptovalute):

| Azione | Crediti |
|--------|---------|
| Nodo attivo 1 ora | +10 base |
| Latenza < 2 secondi | +20% bonus |
| Score Tier A | x1.5 moltiplicatore |
| Invito nuovo nodo | +100 una tantum |

### Livelli Utente

| Livello | Crediti | Query/giorno |
|---------|---------|--------------|
| Seme | 0-100 | 50 |
| Radice | 100-500 | 200 |
| Albero | 500-2.000 | Illimitato |
| Foresta | 2.000+ | Illimitato + Voto governance |

### Target Utenti

- **Privati**: AI gratuita senza abbonamenti
- **PMI Italiane**: Zero costi API, GDPR compliant
- **Sviluppatori**: API REST open source, drop-in replacement per OpenAI
- **Scuole e No-profit**: AI didattica gratuita, sovranità digitale

### Sicurezza e Privacy

- Comunicazioni cifrate TLS 1.3
- Modelli che girano localmente
- Crediti firmati crittograficamente
- Container Docker con permessi minimi
- GDPR compliance by design

### Roadmap

**Fase 1 (Mesi 1-2)**: Proof of Concept - Nodo base, router semplice, installer multipiattaforma

**Fase 2 (Mesi 2-4)**: Community - Benchmark automatici, dashboard web, sistema inviti

**Fase 3 (Mesi 4-7)**: Decentralizzazione - DHT per discovery, router distribuito, RAG knowledge base

**Fase 4 (Mesi 7-12+)**: Ecosistema - API pubblica, nodi specializzati, governance comunitaria

### Valori Fondamentali

- **Apertura**: Codice open source (MIT)
- **Privacy**: Nessun dato verso server centralizzati
- **Reciprocità**: Chi contribuisce di più riceve di più
- **Accessibilità**: Installazione con un solo comando
- **Sovranità**: La rete non appartiene a nessuna azienda

### Stack Tecnologico

| Layer | Tecnologia |
|-------|------------|
| Runtime LLM | Ollama |
| Router/API Gateway | Node.js + Fastify |
| Registry nodi | Redis |
| QoS Monitor | Python |
| P2P Discovery | libp2p + mDNS |
| Container | Docker + Compose |
| Database | PostgreSQL |
| Dashboard | React + Tailwind |

---

*"Come Wikipedia ha democratizzato la conoscenza, come Linux ha democratizzato il sistema operativo, AXON vuole democratizzare l'AI."*""",

    # English
    "title_en": "AXON - AI Exchange Open Network",
    "slug_en": "axon-ai-exchange-open-network",
    "description_en": "Distributed P2P community AI network that allows using artificial intelligence for free by contributing unused computational power. Zero costs, total privacy, European digital sovereignty.",
    "long_description_en": """## AXON: The AI Network That Thinks Together

AXON (AI Exchange Open Network) is a distributed community network that revolutionizes access to artificial intelligence. Instead of paying expensive subscriptions to American big tech, users contribute their devices' unused computational power and receive credits to use AI for free in return.

### The Problem AXON Solves

Access to the best AI models today costs between €18 and €30 per month. For individuals, small businesses, schools, and non-profit organizations, this represents an insurmountable barrier. Additionally, every query sent to centralized services involves:

- **High costs**: subscriptions inaccessible to many
- **Compromised privacy**: data traveling to foreign servers
- **Technological dependency**: no control over infrastructure
- **Resource waste**: billions of unused PCs worldwide

### How It Works

The principle is simple: **give power when you're not using it, receive unlimited AI when you need it**.

#### Distributed Architecture

1. **Contributor Node**: PC or server running an LLM model (Llama, Mistral, Phi, Gemma) via Ollama
2. **Router/Orchestrator**: Selects the optimal node for each request balancing quality, latency, and availability
3. **Distributed Registry**: Catalog of all active nodes implemented on Redis
4. **QoS Monitor**: System that measures and certifies each node's quality

#### Quality System

Each node is evaluated on four metrics:
- Response latency (25%)
- Uptime (25%)
- Output quality (30%)
- Hardware (20%)

Nodes are classified into tiers (A, B, C) that determine priority and credit multipliers.

### Credit System

Credits are internal to the platform (no cryptocurrencies):

| Action | Credits |
|--------|---------|
| Active node 1 hour | +10 base |
| Latency < 2 seconds | +20% bonus |
| Tier A score | x1.5 multiplier |
| Invite new node | +100 one-time |

### User Levels

| Level | Credits | Queries/day |
|-------|---------|-------------|
| Seed | 0-100 | 50 |
| Root | 100-500 | 200 |
| Tree | 500-2,000 | Unlimited |
| Forest | 2,000+ | Unlimited + Governance vote |

### Target Users

- **Individuals**: Free AI without subscriptions
- **Italian SMEs**: Zero API costs, GDPR compliant
- **Developers**: Open source REST API, drop-in replacement for OpenAI
- **Schools and Non-profits**: Free educational AI, digital sovereignty

### Security and Privacy

- TLS 1.3 encrypted communications
- Models running locally
- Cryptographically signed credits
- Docker containers with minimal permissions
- GDPR compliance by design

### Roadmap

**Phase 1 (Months 1-2)**: Proof of Concept - Basic node, simple router, multiplatform installer

**Phase 2 (Months 2-4)**: Community - Automatic benchmarks, web dashboard, invitation system

**Phase 3 (Months 4-7)**: Decentralization - DHT for discovery, distributed router, RAG knowledge base

**Phase 4 (Months 7-12+)**: Ecosystem - Public API, specialized nodes, community governance

### Core Values

- **Openness**: Open source code (MIT)
- **Privacy**: No data to centralized servers
- **Reciprocity**: Those who contribute more receive more
- **Accessibility**: One-command installation
- **Sovereignty**: The network belongs to no company

### Technology Stack

| Layer | Technology |
|-------|------------|
| LLM Runtime | Ollama |
| Router/API Gateway | Node.js + Fastify |
| Node Registry | Redis |
| QoS Monitor | Python |
| P2P Discovery | libp2p + mDNS |
| Container | Docker + Compose |
| Database | PostgreSQL |
| Dashboard | React + Tailwind |

---

*"As Wikipedia democratized knowledge, as Linux democratized the operating system, AXON wants to democratize AI."*""",

    # Metadata
    "image": "/uploads/articles/axon-la-rete-ai-comunitaria-che-pensa-insieme/cover.jpg",
    "technologies": ["Python", "Node.js", "Ollama", "Docker", "Redis", "PostgreSQL", "React", "libp2p", "Fastify"],
    "status": "in-development",
    "year": 2025,
    "live_url": "https://axon.community",
    "github_url": "https://github.com/axon-network",
    "featured": True,
}


async def add_axon_project():
    """Insert AXON project into the database"""

    print("\n" + "=" * 70)
    print("ADDING AXON PROJECT TO ANTONIOPEDOTO.IT")
    print("=" * 70)

    # Database connection
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "antoniopedoto_db")
    db_user = os.getenv("DB_USER", "antoniopedoto")
    db_password = os.getenv("DB_PASSWORD", "")

    conn = await asyncpg.connect(
        host=db_host,
        port=db_port,
        database=db_name,
        user=db_user,
        password=db_password
    )

    try:
        # Check if project already exists
        existing = await conn.fetchrow(
            "SELECT id FROM projects WHERE slug = $1",
            PROJECT_DATA["slug"]
        )

        if existing:
            print(f"\nProject already exists with ID: {existing['id']}")
            print("Updating existing project...")

            # Update existing project
            await conn.execute("""
                UPDATE projects SET
                    title = $1,
                    description = $2,
                    long_description = $3,
                    title_en = $4,
                    slug_en = $5,
                    description_en = $6,
                    long_description_en = $7,
                    image = $8,
                    technologies = $9,
                    status = $10,
                    year = $11,
                    live_url = $12,
                    github_url = $13,
                    featured = $14,
                    updated_at = NOW()
                WHERE slug = $15
            """,
                PROJECT_DATA["title"],
                PROJECT_DATA["description"],
                PROJECT_DATA["long_description"],
                PROJECT_DATA["title_en"],
                PROJECT_DATA["slug_en"],
                PROJECT_DATA["description_en"],
                PROJECT_DATA["long_description_en"],
                PROJECT_DATA["image"],
                PROJECT_DATA["technologies"],
                PROJECT_DATA["status"],
                PROJECT_DATA["year"],
                PROJECT_DATA["live_url"],
                PROJECT_DATA["github_url"],
                PROJECT_DATA["featured"],
                PROJECT_DATA["slug"]
            )

            project_id = existing['id']
            print(f"Project updated successfully!")

        else:
            # Insert new project
            project_id = await conn.fetchval("""
                INSERT INTO projects (
                    title, slug, description, long_description,
                    title_en, slug_en, description_en, long_description_en,
                    image, technologies, status, year,
                    live_url, github_url, featured,
                    created_at, updated_at
                ) VALUES (
                    $1, $2, $3, $4,
                    $5, $6, $7, $8,
                    $9, $10, $11, $12,
                    $13, $14, $15,
                    NOW(), NOW()
                ) RETURNING id
            """,
                PROJECT_DATA["title"],
                PROJECT_DATA["slug"],
                PROJECT_DATA["description"],
                PROJECT_DATA["long_description"],
                PROJECT_DATA["title_en"],
                PROJECT_DATA["slug_en"],
                PROJECT_DATA["description_en"],
                PROJECT_DATA["long_description_en"],
                PROJECT_DATA["image"],
                PROJECT_DATA["technologies"],
                PROJECT_DATA["status"],
                PROJECT_DATA["year"],
                PROJECT_DATA["live_url"],
                PROJECT_DATA["github_url"],
                PROJECT_DATA["featured"]
            )

            print(f"\nProject inserted with ID: {project_id}")

        # Final summary
        print("\n" + "=" * 70)
        print("AXON PROJECT ADDED SUCCESSFULLY!")
        print("=" * 70)
        print(f"ID: {project_id}")
        print(f"Title: {PROJECT_DATA['title']}")
        print(f"Slug: {PROJECT_DATA['slug']}")
        print(f"Status: {PROJECT_DATA['status']}")
        print(f"Featured: {PROJECT_DATA['featured']}")
        print(f"Technologies: {', '.join(PROJECT_DATA['technologies'])}")
        print(f"\nURL IT: https://antoniopedoto.it/progetti/{PROJECT_DATA['slug']}")
        print(f"URL EN: https://antoniopedoto.it/en/projects/{PROJECT_DATA['slug_en']}")
        print("=" * 70 + "\n")

        return project_id

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(add_axon_project())
