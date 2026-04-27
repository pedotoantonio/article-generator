# Integrazione Voxtral TTS per CyberLeo.it

## Panoramica

Voxtral TTS di Mistral AI e stato integrato in CyberLeo.it per fornire sintesi vocale di alta qualita in italiano per le storie interattive per bambini.

### Caratteristiche Principali

- **Alta qualita**: Voce naturale e espressiva
- **Bassa latenza**: 90ms TTFA (Time To First Audio)
- **Voice cloning**: Possibilita di usare una voce personalizzata per Leo
- **Ottimizzato per bambini**: Velocita rallentata, pause naturali
- **Fallback multipli**: Voxtral -> Piper TTS -> ElevenLabs -> OpenAI TTS -> Web Speech API

---

## Architettura

```
                    +------------------+
                    |   CyberLeo.it    |
                    |    Frontend      |
                    +--------+---------+
                             |
                    +--------v---------+
                    | useVoxtralTTS.js |  (React Hook)
                    +--------+---------+
                             |
              +--------------v--------------+
              |                             |
    +---------v---------+         +---------v---------+
    |   Voxtral API     |         |  Web Speech API   |
    |   (porta 8005)    |         |    (fallback)     |
    +---------+---------+         +-------------------+
              |
    +---------v---------+
    |  voxtral_tts.py   |
    +---------+---------+
              |
    +---------v---------+         +---------+---------+
    |   Mistral API     | <-----> |  HuggingFace API  |
    +-------------------+         +-------------------+
```

---

## File Creati

| File | Descrizione |
|------|-------------|
| `voxtral_tts.py` | Modulo Python per chiamare Voxtral API |
| `voxtral_api.py` | Server FastAPI per endpoint TTS |
| `voxtral-tts.service` | File systemd per il servizio |
| `create_leo_voice_sample.py` | Script per generare campione voce |
| `useVoxtralTTS.js` | Hook React per il frontend |

---

## Setup Rapido

### 1. Configurazione Variabili d'Ambiente

Aggiungi al file `/home/sysadmin/article-generator/.env`:

```bash
# Opzione A: Mistral AI API (consigliata)
MISTRAL_API_KEY=your_mistral_api_key_here

# Opzione B: Hugging Face (gratuita con limiti)
HF_TOKEN=your_huggingface_token_here
HUGGINGFACE_TOKEN=your_huggingface_token_here

# Nota: Almeno una delle due deve essere configurata
```

### 2. Installazione Dipendenze Python

```bash
cd /home/sysadmin/article-generator
source venv/bin/activate

# Installa dipendenze
pip install fastapi uvicorn aiohttp pydantic
```

### 3. Generazione Campione Voce Leo

```bash
cd /home/sysadmin/article-generator
source venv/bin/activate

# Genera il campione voce di Leo usando Piper TTS
python create_leo_voice_sample.py

# Output: voice_samples/leo_voice_sample.wav
```

### 4. Avvio Servizio API

**Opzione A: Manuale (per test)**
```bash
cd /home/sysadmin/article-generator
source venv/bin/activate
python voxtral_api.py
# API disponibile su http://localhost:8005
```

**Opzione B: Systemd (produzione)**
```bash
# Copia il file service
sudo cp voxtral-tts.service /etc/systemd/system/

# Abilita e avvia
sudo systemctl daemon-reload
sudo systemctl enable voxtral-tts
sudo systemctl start voxtral-tts

# Verifica stato
sudo systemctl status voxtral-tts
```

### 5. Configurazione Nginx (opzionale)

Aggiungi a `/etc/nginx/sites-available/cyberleo.it.conf`:

```nginx
# Proxy per Voxtral TTS API
location /api/tts/ {
    proxy_pass http://127.0.0.1:8005/api/tts/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 120s;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
```

### 6. Configurazione Frontend

Aggiungi a `/home/sysadmin/cyberleo-website/frontend/.env`:

```bash
VITE_VOXTRAL_API_URL=/api/tts
```

---

## API Endpoints

### GET /api/tts/status
Stato del servizio TTS.

**Risposta:**
```json
{
  "status": "online",
  "voxtral_available": true,
  "mistral_api": true,
  "huggingface_api": false,
  "piper_available": true,
  "voice_sample_available": true,
  "cache_size_mb": 12.5,
  "uptime_seconds": 3600
}
```

### POST /api/tts/synthesize
Sintetizza testo in audio.

**Richiesta:**
```json
{
  "text": "Ciao piccoli amici! Sono CyberLeo!",
  "speed": 0.9,
  "use_voice_cloning": true,
  "format": "mp3",
  "cache": true
}
```

**Risposta:**
```json
{
  "success": true,
  "audio_base64": "//uQxAAAAAANIAAAAAExBTUUzLjEwMFVVVVVVVVVV...",
  "engine": "voxtral",
  "cached": false
}
```

### POST /api/tts/stream
Stream audio in tempo reale (chunk by chunk).

### DELETE /api/tts/cache
Svuota la cache TTS.

---

## Utilizzo nel Frontend

### Esempio Base

```jsx
import { useVoxtralTTS } from '../hooks/useVoxtralTTS';

function StoryReader({ text }) {
  const {
    speak,
    stop,
    isLoading,
    isPlaying,
    error
  } = useVoxtralTTS({ speed: 0.9 });

  return (
    <div>
      {isLoading && <p>Caricamento audio...</p>}
      {error && <p>Errore: {error}</p>}

      <button onClick={() => speak(text)} disabled={isLoading}>
        {isPlaying ? 'In riproduzione...' : 'Ascolta'}
      </button>

      <button onClick={stop} disabled={!isPlaying}>
        Stop
      </button>
    </div>
  );
}
```

### Esempio con Karaoke

```jsx
import { useVoxtralTTS } from '../hooks/useVoxtralTTS';

function KaraokeReader({ text }) {
  const [highlightedWord, setHighlightedWord] = useState(-1);

  const { speak, currentWordIndex, isPlaying } = useVoxtralTTS({
    speed: 0.9,
    onWordChange: (index, word) => {
      setHighlightedWord(index);
    }
  });

  const words = text.split(' ');

  return (
    <div>
      <p>
        {words.map((word, i) => (
          <span
            key={i}
            style={{
              backgroundColor: i === highlightedWord ? 'yellow' : 'transparent'
            }}
          >
            {word}{' '}
          </span>
        ))}
      </p>

      <button onClick={() => speak(text)}>
        Ascolta
      </button>
    </div>
  );
}
```

### Opzioni Disponibili

| Opzione | Tipo | Default | Descrizione |
|---------|------|---------|-------------|
| `speed` | number | 0.9 | Velocita (0.5-2.0) |
| `useVoiceCloning` | boolean | true | Usa voce Leo |
| `useCache` | boolean | true | Cache audio generati |
| `onWordChange` | function | null | Callback per karaoke |

---

## Priorita TTS

Il sistema usa una catena di fallback:

1. **Voxtral TTS (Mistral AI)** - Priorita 0
   - Richiede: `MISTRAL_API_KEY` o `HF_TOKEN`
   - Qualita: Eccellente
   - Latenza: ~90ms

2. **Piper TTS (Locale)** - Priorita 1
   - Richiede: Modello Piper installato
   - Qualita: Ottima
   - Latenza: ~50ms (locale)

3. **ElevenLabs** - Priorita 2
   - Richiede: `ELEVENLABS_API_KEY`
   - Qualita: Eccellente
   - Quota limitata

4. **OpenAI TTS** - Priorita 3
   - Richiede: `OPENAI_API_KEY`
   - Qualita: Buona
   - Costo per carattere

5. **Web Speech API** - Fallback finale
   - Richiede: Browser moderno
   - Qualita: Variabile
   - Gratuito

---

## Voice Cloning

### Come Funziona

1. Un campione audio di ~5 secondi viene creato con Piper TTS
2. Questo campione cattura il tono di "CyberLeo" (allegro, rassicurante)
3. Voxtral usa questo campione per clonare la voce
4. Tutte le storie vengono narrate con la stessa voce consistente

### Aggiornare il Campione Voce

```bash
cd /home/sysadmin/article-generator

# Modifica il testo in create_leo_voice_sample.py
# Poi rigenera:
source venv/bin/activate
python create_leo_voice_sample.py
```

---

## Troubleshooting

### API non raggiungibile

```bash
# Verifica servizio
sudo systemctl status voxtral-tts

# Controlla log
journalctl -u voxtral-tts -f

# Testa manualmente
curl http://localhost:8005/api/tts/health
```

### Errore "Voxtral non disponibile"

```bash
# Verifica variabili ambiente
cat /home/sysadmin/article-generator/.env | grep -E "MISTRAL|HF_TOKEN"

# Testa API
curl -X POST http://localhost:8005/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "Test italiano"}'
```

### Audio non si riproduce nel browser

```javascript
// Nel browser console
// Verifica supporto Audio
const audio = new Audio();
console.log('Formati supportati:', {
  mp3: audio.canPlayType('audio/mpeg'),
  wav: audio.canPlayType('audio/wav'),
  ogg: audio.canPlayType('audio/ogg')
});
```

---

## Comandi Rapidi

```bash
# Stato servizio
sudo systemctl status voxtral-tts

# Riavvia servizio
sudo systemctl restart voxtral-tts

# Log servizio
journalctl -u voxtral-tts -f

# Test API locale
curl http://localhost:8005/api/tts/status | jq

# Test sintesi
curl -X POST http://localhost:8005/api/tts/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "Ciao bambini!"}' | jq .success

# Svuota cache
curl -X DELETE http://localhost:8005/api/tts/cache

# Genera campione voce
cd /home/sysadmin/article-generator
source venv/bin/activate && python create_leo_voice_sample.py
```

---

## Licenze

- **Voxtral TTS**: Licenza Mistral AI
- **Piper TTS**: MIT License
- **Questo codice**: Proprietario - Article Generator Team

---

## Riferimenti

- [Mistral AI Voxtral](https://mistral.ai/voxtral)
- [Hugging Face Voxtral](https://huggingface.co/mistralai/Voxtral-mini-TTS-0.1)
- [Piper TTS](https://github.com/rhasspy/piper)
- [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API)
