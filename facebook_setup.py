#!/usr/bin/env python3
"""
Facebook API Setup Helper
Guida per configurare l'integrazione Facebook per la pubblicazione automatica di articoli.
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

# Configurazione
APP_ID = os.getenv("FACEBOOK_APP_ID", "")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "")
REDIRECT_URI = "http://localhost:8889/callback"
SCOPES = "pages_manage_posts,pages_read_engagement,pages_show_list"
API_VERSION = "v18.0"
BASE_URL = f"https://graph.facebook.com/{API_VERSION}"


class OAuthCallbackHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/callback":
            query = urllib.parse.parse_qs(parsed.query)
            if "code" in query:
                self.server.auth_code = query["code"][0]
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<html><body><h1>OK! Torna al terminale.</h1></body></html>")
            else:
                self.server.auth_code = None
                self.send_response(400)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def get_authorization_url():
    params = {
        "client_id": APP_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "response_type": "code",
        "state": "fb_setup"
    }
    return f"https://www.facebook.com/{API_VERSION}/dialog/oauth?{urllib.parse.urlencode(params)}"


def exchange_code_for_token(auth_code):
    url = f"{BASE_URL}/oauth/access_token"
    params = {
        "client_id": APP_ID,
        "client_secret": APP_SECRET,
        "redirect_uri": REDIRECT_URI,
        "code": auth_code
    }
    return requests.get(url, params=params).json()


def extend_token(short_token):
    url = f"{BASE_URL}/oauth/access_token"
    params = {
        "grant_type": "fb_exchange_token",
        "client_id": APP_ID,
        "client_secret": APP_SECRET,
        "fb_exchange_token": short_token
    }
    return requests.get(url, params=params).json()


def get_user_pages(access_token):
    url = f"{BASE_URL}/me/accounts"
    params = {"access_token": access_token, "fields": "id,name,access_token,category,fan_count"}
    return requests.get(url, params=params).json()


def test_page_post(page_id, page_token):
    url = f"{BASE_URL}/{page_id}/feed"
    data = {"message": "Test Article Generator - Config OK!", "access_token": page_token}
    return requests.post(url, data=data).json()


def print_setup_instructions():
    print("""
==========================================================================
                 CONFIGURAZIONE FACEBOOK API                               
==========================================================================

STEP 1: Crea App Facebook Developer
------------------------------------
1. Vai su: https://developers.facebook.com/apps/
2. Clicca "Crea app" -> "Altro" -> "Business"
3. Nome: "Article Generator"

STEP 2: Ottieni credenziali
---------------------------
1. Vai su "Settings" -> "Basic"
2. Copia "App ID" e "App Secret"
3. Aggiungi Redirect URI: http://localhost:8889/callback

STEP 3: Aggiungi al .env
------------------------
FACEBOOK_APP_ID=tuo_app_id
FACEBOOK_APP_SECRET=tuo_app_secret

STEP 4: Riesegui questo script
==========================================================================
""")


def run_oauth_flow():
    print("\n[1/5] Avvio autenticazione OAuth...")
    auth_url = get_authorization_url()
    print(f"\nApri nel browser:\n{auth_url}\n")
    
    try:
        webbrowser.open(auth_url)
    except:
        pass

    print("[2/5] In attesa autorizzazione...")
    with socketserver.TCPServer(("", 8889), OAuthCallbackHandler) as httpd:
        httpd.auth_code = None
        httpd.handle_request()
        auth_code = httpd.auth_code

    if not auth_code:
        print("[ERROR] Nessun codice ricevuto")
        return

    print("[3/5] Scambio token...")
    token_resp = exchange_code_for_token(auth_code)
    if "access_token" not in token_resp:
        print(f"[ERROR] {token_resp}")
        return

    short_token = token_resp["access_token"]
    
    print("[4/5] Estensione token...")
    ext_resp = extend_token(short_token)
    user_token = ext_resp.get("access_token", short_token)
    
    print("[5/5] Recupero pagine...")
    pages_resp = get_user_pages(user_token)
    
    if "data" not in pages_resp or not pages_resp["data"]:
        print("[ERROR] Nessuna pagina trovata!")
        return

    pages = pages_resp["data"]
    print(f"\nTrovate {len(pages)} pagine:\n")
    
    for i, p in enumerate(pages, 1):
        print(f"  {i}. {p['name']} (ID: {p['id']})")

    if len(pages) == 1:
        sel = pages[0]
    else:
        idx = int(input(f"\nSeleziona (1-{len(pages)}): ")) - 1
        sel = pages[idx]

    page_id = sel["id"]
    page_name = sel["name"]
    page_token = sel["access_token"]

    print(f"\n[OK] Pagina: {page_name}")
    print(f"[OK] ID: {page_id}")
    print(f"\n--- AGGIUNGI AL .env ---")
    print(f"FACEBOOK_PAGE_ID={page_id}")
    print(f"FACEBOOK_ACCESS_TOKEN={page_token}")
    print("------------------------\n")

    if input("Pubblicare post test? (s/n): ").lower() == 's':
        result = test_page_post(page_id, page_token)
        if "id" in result:
            print(f"[OK] Post pubblicato: {result['id']}")
        else:
            print(f"[ERROR] {result}")

    if input("Salvare in .env? (s/n): ").lower() == 's':
        env_path = "/home/sysadmin/article-generator/.env"
        with open(env_path, 'r') as f:
            lines = f.read().split('\n')
        
        new_lines = []
        found_id, found_token = False, False
        
        for line in lines:
            if line.startswith('FACEBOOK_PAGE_ID='):
                new_lines.append(f'FACEBOOK_PAGE_ID={page_id}')
                found_id = True
            elif line.startswith('FACEBOOK_ACCESS_TOKEN='):
                new_lines.append(f'FACEBOOK_ACCESS_TOKEN={page_token}')
                found_token = True
            else:
                new_lines.append(line)
        
        if not found_id:
            new_lines.append(f'FACEBOOK_PAGE_ID={page_id}')
        if not found_token:
            new_lines.append(f'FACEBOOK_ACCESS_TOKEN={page_token}')
        
        with open(env_path, 'w') as f:
            f.write('\n'.join(new_lines))
        
        print("[OK] .env aggiornato!")
        print("Riavvia con: ./ctl.sh restart")


def manual_setup():
    print("\nSetup manuale (Graph API Explorer):")
    print("1. Vai su: https://developers.facebook.com/tools/explorer/")
    print("2. Genera Page Access Token con permessi pages_manage_posts\n")
    
    page_id = input("Page ID: ").strip()
    page_token = input("Page Access Token: ").strip()
    
    # Test
    url = f"{BASE_URL}/{page_id}"
    resp = requests.get(url, params={"access_token": page_token, "fields": "name"}).json()
    
    if "error" in resp:
        print(f"[ERROR] {resp['error']['message']}")
        return
    
    print(f"[OK] Pagina: {resp['name']}")
    
    if input("Salvare in .env? (s/n): ").lower() == 's':
        env_path = "/home/sysadmin/article-generator/.env"
        with open(env_path, 'r') as f:
            content = f.read()
        
        lines = content.split('\n')
        new_lines = []
        
        for line in lines:
            if line.startswith('FACEBOOK_PAGE_ID='):
                new_lines.append(f'FACEBOOK_PAGE_ID={page_id}')
            elif line.startswith('FACEBOOK_ACCESS_TOKEN='):
                new_lines.append(f'FACEBOOK_ACCESS_TOKEN={page_token}')
            else:
                new_lines.append(line)
        
        with open(env_path, 'w') as f:
            f.write('\n'.join(new_lines))
        
        print("[OK] Salvato!")


def main():
    print("=" * 50)
    print("  FACEBOOK SETUP - Article Generator")
    print("=" * 50)

    if not APP_ID or not APP_SECRET:
        print("\n[!] FACEBOOK_APP_ID/SECRET non configurati\n")
        print("1. Mostra guida setup")
        print("2. Setup manuale (ho già il token)")
        
        c = input("\nScelta (1/2): ").strip()
        if c == "2":
            manual_setup()
        else:
            print_setup_instructions()
        return

    print(f"\n[OK] App ID: {APP_ID[:8]}...")
    print("1. OAuth automatico")
    print("2. Setup manuale")
    
    c = input("\nScelta (1/2): ").strip()
    if c == "2":
        manual_setup()
    else:
        run_oauth_flow()


if __name__ == "__main__":
    main()
