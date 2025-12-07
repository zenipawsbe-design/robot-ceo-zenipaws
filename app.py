import streamlit as st
import requests
import random
import time
from datetime import datetime
import google.generativeai as genai

# On retire MoviePy pour la version Cloud GRATUITE car c'est trop lourd pour les serveurs gratuits
# et ça fait souvent planter le déploiement. On garde la génération de TEXTE et l'ANALYSE.

# ==============================================================================
# 🤖 ARCHITECTURE CLOUD (LÉGÈRE & STABLE)
# ==============================================================================

class AgentShopify:
    def __init__(self, shop_url, access_token):
        # Nettoyage de l'URL pour éviter les erreurs de format
        clean_url = shop_url.replace("https://", "").replace("/", "")
        self.base_url = f"https://{clean_url}/admin/api/2024-01"
        self.headers = {"X-Shopify-Access-Token": access_token, "Content-Type": "application/json"}

    def get_orders_today(self):
        today = datetime.now().strftime('%Y-%m-%dT00:00:00')
        try:
            r = requests.get(f"{self.base_url}/orders.json?status=any&created_at_min={today}", headers=self.headers)
            if r.status_code == 200:
                return r.json().get('orders', [])
            return []
        except: return []

    def get_products(self):
        try:
            r = requests.get(f"{self.base_url}/products.json?status=active", headers=self.headers)
            if r.status_code == 200:
                return r.json().get('products', [])
            return []
        except: return []

class AgentTelegram:
    def __init__(self, bot_token, chat_id):
        self.base_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        self.chat_id = chat_id

    def send_message(self, message):
        try:
            requests.post(self.base_url, json={"chat_id": self.chat_id, "text": message, "parse_mode": "Markdown"})
        except: pass

class AgentMarketing:
    def __init__(self, api_key):
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')

    def generate_strategy(self, product_title):
        if not self.api_key: return "⚠️ Clé Gemini manquante."
        try:
            resp = self.model.generate_content(f"Agis comme un expert TikTok. Écris un script court et viral (accroche + corps + appel à l'action) pour vendre : {product_title}. Ajoute 3 hashtags.")
            return resp.text
        except:
            return "⚠️ Erreur Gemini (Quota dépassé). Réessaie plus tard."

# ==============================================================================
# 🖥️ DASHBOARD STREAMLIT CLOUD
# ==============================================================================
st.set_page_config(page_title="Robot CEO - Cloud", page_icon="☁️", layout="wide")
st.title("☁️ Robot CEO - Zenipaws HQ")

# --- Gestion des Secrets (Pour ne pas retaper les clés à chaque fois) ---
# Sur Streamlit Cloud, les clés sont stockées dans les "Secrets", pas dans l'URL.
if 'SHOP_URL' in st.secrets:
    shop_url = st.secrets['SHOP_URL']
    shop_token = st.secrets['SHOP_TOKEN']
    tg_token = st.secrets['TG_TOKEN']
    tg_chat = st.secrets['TG_CHAT_ID']
    gemini_key = st.secrets.get('GEMINI_KEY', '')
else:
    # Fallback mode manuel
    with st.sidebar:
        st.warning("⚠️ Mode Manuel (Configure les 'Secrets' pour automatiser)")
        shop_url = st.text_input("Shopify URL")
        shop_token = st.text_input("Shopify Token", type="password")
        tg_token = st.text_input("Telegram Token", type="password")
        tg_chat = st.text_input("Telegram Chat ID")
        gemini_key = st.text_input("Gemini Key", type="password")

if shop_url and shop_token:
    shop = AgentShopify(shop_url, shop_token)
    tg = AgentTelegram(tg_token, tg_chat)
    marketing = AgentMarketing(gemini_key)

    tab1, tab2 = st.tabs(["📊 Ventes Live", "💡 Idées Contenu"])

    with tab1:
        st.write("### 💰 Performance du Jour")
        if st.button("🔄 Actualiser"):
            orders = shop.get_orders_today()
            total = sum(float(o['total_price']) for o in orders)
            
            c1, c2 = st.columns(2)
            c1.metric("CA Aujourd'hui", f"{total} €")
            c2.metric("Commandes", len(orders))
            
            if len(orders) > 0:
                st.success(f"Bravo ! {len(orders)} commandes !")
            else:
                st.info("Calme pour l'instant. Au boulot sur TikTok !")

            # Bouton Test Notif
            if st.button("🔔 Test Telegram"):
                tg.send_message("🚀 Robot Cloud Actif : Tout fonctionne patron !")
                st.toast("Message envoyé !")

    with tab2:
        st.write("### 🧠 Assistant Marketing")
        if st.button("🎲 Trouve-moi une idée de vidéo"):
            with st.spinner("Analyse du catalogue..."):
                prods = shop.get_products()
                if prods:
                    p = random.choice(prods)
                    title = p['title']
                    img = p['images'][0]['src'] if p['images'] else None
                    
                    c1, c2 = st.columns([1, 2])
                    with c1:
                        if img: st.image(img, caption=title)
                    
                    with c2:
                        st.subheader(title)
                        if gemini_key:
                            script = marketing.generate_strategy(title)
                            st.info(script)
                            if st.button("Envoyer ce script sur Telegram"):
                                tg.send_message(f"💡 **Idée Vidéo : {title}**\n\n{script}")
                                st.success("Envoyé !")
                        else:
                            st.warning("Ajoute ta clé Gemini pour avoir le script.")
                else:
                    st.error("Impossible de lire les produits.")
else:
    st.info("En attente de connexion...")
