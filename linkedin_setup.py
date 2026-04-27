#!/usr/bin/env python3
"""
LinkedIn API Setup Helper
Guida per configurare l'integrazione LinkedIn per la pubblicazione automatica di articoli.
"""
import webbrowser
import http.server
import socketserver
import urllib.parse
import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Configurazione - DA COMPILARE dopo aver creato l'app LinkedIn
CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI = "http://localhost:8888/callback"

# Scopes necessari per postare
SCOPES = "openid profile w_member_social"


class OAuthCallbackHandler(http.server.SimpleHTTPRequestHandler):
    """Handler per ricevere il callback OAuth"""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/callback":
            query = urllib.parse.parse_qs(parsed.query)

            if "code" in query:
                self.server.auth_code = query["code"][0]
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(b"""
                <html>
                <body style="font-family: Arial; text-align: center; padding: 50px;">
                    <h1>Autorizzazione completata!</h1>
                    <p>Puoi chiudere questa finestra e tornare al terminale.</p>
                </body>
                </html>
                """)
            else:
                error = query.get("error", ["Unknown"])[0]
                self.send_response(400)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(f"<html><body><h1>Errore: {error}</h1></body></html>".encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Suppress logging


def get_authorization_url():
    """Genera URL per autorizzazione OAuth"""
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": "article_generator_setup"
    }
    base_url = "https://www.linkedin.com/oauth/v2/authorization"
    return f"{base_url}?{urllib.parse.urlencode(params)}"


def exchange_code_for_token(auth_code):
    """Scambia il codice di autorizzazione per un access token"""
    url = "https://www.linkedin.com/oauth/v2/accessToken"
    data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET
    }

    response = requests.post(url, data=data)
    return response.json()


def get_user_profile(access_token):
    """Ottiene il profilo utente (incluso l'ID persona)"""
    url = "https://api.linkedin.com/v2/userinfo"
    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    response = requests.get(url, headers=headers)
    return response.json()


def print_setup_instructions():
    """Stampa le istruzioni per creare l'app LinkedIn"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    CONFIGURAZIONE LINKEDIN API                                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  STEP 1: Crea un'App LinkedIn Developer                                      ║
║  ─────────────────────────────────────────                                   ║
║  1. Vai su: https://www.linkedin.com/developers/apps                         ║
║  2. Clicca "Create app"                                                      ║
║  3. Compila:                                                                 ║
║     - App name: "Article Generator"                                          ║
║     - LinkedIn Page: Seleziona la tua pagina aziendale (o creane una)        ║
║     - App logo: Carica un'immagine                                           ║
║     - Legal agreement: Accetta                                               ║
║  4. Clicca "Create app"                                                      ║
║                                                                              ║
║  STEP 2: Configura i permessi (Products)                                     ║
║  ────────────────────────────────────────                                    ║
║  1. Nella pagina dell'app, vai su "Products"                                 ║
║  2. Richiedi accesso a:                                                      ║
║     - "Share on LinkedIn" (per postare contenuti)                            ║
║     - "Sign In with LinkedIn using OpenID Connect"                           ║
║  3. Attendi l'approvazione (di solito immediata per Share on LinkedIn)       ║
║                                                                              ║
║  STEP 3: Ottieni le credenziali                                              ║
║  ──────────────────────────────────                                          ║
║  1. Vai su "Auth" nella pagina dell'app                                      ║
║  2. Copia "Client ID" e "Client Secret"                                      ║
║  3. In "OAuth 2.0 settings" aggiungi Redirect URL:                           ║
║     http://localhost:8888/callback                                           ║
║                                                                              ║
║  STEP 4: Aggiungi le credenziali al file .env                                ║
║  ────────────────────────────────────────────                                ║
║  Aggiungi queste righe al file .env:                                         ║
║                                                                              ║
║    LINKEDIN_CLIENT_ID=il_tuo_client_id                                       ║
║    LINKEDIN_CLIENT_SECRET=il_tuo_client_secret                               ║
║                                                                              ║
║  STEP 5: Esegui di nuovo questo script per ottenere l'access token           ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")


def run_oauth_flow():
    """Esegue il flusso OAuth completo"""
    print("\n🔐 Avvio autenticazione LinkedIn OAuth 2.0...\n")

    # Genera URL e apri browser
    auth_url = get_authorization_url()
    print(f"📱 Apri questo URL nel browser se non si apre automaticamente:\n{auth_url}\n")

    try:
        webbrowser.open(auth_url)
    except:
        pass

    # Avvia server locale per callback
    print("⏳ In attesa dell'autorizzazione...")

    with socketserver.TCPServer(("", 8888), OAuthCallbackHandler) as httpd:
        httpd.auth_code = None
        httpd.handle_request()  # Handle single request
        auth_code = httpd.auth_code

    if not auth_code:
        print("❌ Errore: nessun codice di autorizzazione ricevuto")
        return

    print("\n✅ Codice di autorizzazione ricevuto!")
    print("🔄 Scambio codice per access token...")

    # Scambia codice per token
    token_response = exchange_code_for_token(auth_code)

    if "access_token" not in token_response:
        print(f"❌ Errore ottenimento token: {token_response}")
        return

    access_token = token_response["access_token"]
    expires_in = token_response.get("expires_in", 0)

    print(f"✅ Access token ottenuto! (scade in {expires_in // 86400} giorni)")

    # Ottieni profilo utente
    print("🔄 Recupero informazioni profilo...")
    profile = get_user_profile(access_token)

    person_id = profile.get("sub", "")
    name = profile.get("name", "Unknown")

    print(f"\n✅ Profilo: {name}")
    print(f"   Person ID: {person_id}")

    # Mostra configurazione finale
    print(f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    CONFIGURAZIONE COMPLETATA!                                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  Aggiungi queste righe al file .env:                                         ║
║                                                                              ║
║    LINKEDIN_ACCESS_TOKEN={access_token}
║    LINKEDIN_PERSON_ID={person_id}
║                                                                              ║
║  Oppure per pubblicare come pagina aziendale:                                ║
║    LINKEDIN_ORGANIZATION_ID=il_tuo_organization_id                           ║
║                                                                              ║
║  ⚠️  IMPORTANTE: Il token scade dopo 60 giorni!                              ║
║      Sarà necessario rigenerarlo.                                            ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

    # Salva automaticamente nel .env
    save = input("\n💾 Vuoi salvare automaticamente nel file .env? (s/n): ")
    if save.lower() == 's':
        env_path = "/home/sysadmin/article-generator/.env"

        # Leggi .env esistente
        with open(env_path, 'r') as f:
            env_content = f.read()

        # Aggiorna o aggiungi variabili
        lines = env_content.split('\n')
        new_lines = []
        found_token = False
        found_person = False

        for line in lines:
            if line.startswith('LINKEDIN_ACCESS_TOKEN='):
                new_lines.append(f'LINKEDIN_ACCESS_TOKEN={access_token}')
                found_token = True
            elif line.startswith('LINKEDIN_PERSON_ID='):
                new_lines.append(f'LINKEDIN_PERSON_ID={person_id}')
                found_person = True
            else:
                new_lines.append(line)

        if not found_token:
            new_lines.append(f'LINKEDIN_ACCESS_TOKEN={access_token}')
        if not found_person:
            new_lines.append(f'LINKEDIN_PERSON_ID={person_id}')

        with open(env_path, 'w') as f:
            f.write('\n'.join(new_lines))

        print("✅ File .env aggiornato!")
        print("\n🔄 Riavvia il servizio article-generator per applicare le modifiche:")
        print("   sudo systemctl restart article-generator")


def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                  LINKEDIN SETUP - Article Generator                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

    if not CLIENT_ID or not CLIENT_SECRET:
        print("⚠️  CLIENT_ID e CLIENT_SECRET non configurati!\n")
        print_setup_instructions()
        return

    print(f"✅ Client ID configurato: {CLIENT_ID[:8]}...")
    print(f"✅ Client Secret configurato: {CLIENT_SECRET[:4]}...\n")

    proceed = input("Vuoi procedere con l'autenticazione OAuth? (s/n): ")
    if proceed.lower() == 's':
        run_oauth_flow()
    else:
        print("\nPer completare la configurazione, esegui di nuovo questo script.")


if __name__ == "__main__":
    main()
