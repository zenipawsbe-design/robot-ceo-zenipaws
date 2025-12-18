import streamlit as st
import requests
import random
from datetime import datetime
import google.generativeai as genai

# ==============================================================================
# 🕵️ ROBOT CEO V6 : AVEC AGENT SOURCING
# ==============================================================================

class AgentShopify:
    def __init__(self, shop_url, access_token):
        clean_url = shop_url.replace("https://", "").replace("/", "")
        self.base_url = f"https://{clean_url}/admin/api/2024-01"
        self.headers = {"X-Shopify-Access-Token": access_token, "Content-Type": "application/json"}

    def get_orders_today(self):
        today = datetime.now().strftime('%Y-%m-%dT00:00:00')
        try:
            r = requests.get(f"{self.base_url}/orders.json?status=any&created_at_min={today}", headers=self.headers)
            return r.json().get('orders', []) if r.status_code == 200 else []
        except: return []

    def get_products(self):
        try:
            r = requests.get(f"{self.base_url}/products.json?status=active", headers=self.headers)
            return r.json().get('products', []) if r.status_code == 200 else []
        except: return []

class AgentHunter:
    """🕵️ L'Agent qui cherche les produits gagnants"""
    def __init__(self, api_key):
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def hunt_products(self, niche="Animaux de compagnie"):
        if not self.api_key: return "⚠️ Clé Gemini manquante."
        
        # On détecte la saison actuelle
        mois = datetime.now().month
        saison = "Hiver/Noël" if mois in [11, 12, 1, 2] else "Été" if mois in [6, 7, 8] else "Mi-saison"
        
        prompt = f"""
        Agis comme un expert en Dropshipping (Winner Products).
        Ma niche est : {niche}.
        Nous sommes en {saison}.
        
        Trouve-moi 3 idées de produits 'Winners' à vendre MAINTENANT.
        Pour chaque produit, donne-moi :
        1. Nom du produit (Catchy)
        2. Pourquoi ça va se vendre (Argument Marketing)
        3. Mots-clés à taper sur AliExpress/CJ pour le trouver.
        
        Sois bref et précis. Présente ça sous forme de liste claire.
        """
        try:
            resp = self.model.generate_content(prompt)
            return resp.text
        except: return "L'Agent Hunter fait une pause (Quota dépassé). Réessaie dans 2 min."

class AgentMarketing:
    def __init__(self, api_key):
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def generate_strategy(self, product_title):
        if not self.api_key: return "⚠️ Clé Gemini manquante."
        try:
            return self.model.generate_content(f"Script TikTok court et viral pour vendre : {product_title}.").text
        except: return "Erreur Gemini."

class AgentTelegram:
    def __init__(self, bot_token, chat_id):
        self.base_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        self.chat_id = chat_id

    def send_message(self, message):
        try:
            requests.post(self.base_url, json={"chat_id": self.chat_id, "text": message, "parse_mode": "Markdown"})
        except: pass

# ==============================================================================
# 🖥️ DASHBOARD
# ==============================================================================
st.set_page_config(page_title="Robot CEO V6", page_icon="🕵️", layout="wide")
st.title("🕵️ Robot CEO V6 - Zenipaws HQ")

# Récupération des secrets
if 'SHOP_URL' in st.secrets:
    shop = AgentShopify(st.secrets['SHOP_URL'], st.secrets['SHOP_TOKEN'])
    tg = AgentTelegram(st.secrets['TG_TOKEN'], st.secrets['TG_CHAT_ID'])
    marketing = AgentMarketing(st.secrets.get('GEMINI_KEY', ''))
    hunter = AgentHunter(st.secrets.get('GEMINI_KEY', ''))
else:
    st.error("⚠️ Configure tes Secrets dans Streamlit Cloud !")
    st.stop()

# Onglets
tab1, tab2, tab3 = st.tabs(["📊 Ventes", "💡 Idées Contenu", "🕵️ Chasseur de Produits"])

with tab1:
    st.subheader("💰 Caisse Enregistreuse")
    if st.button("Actualiser CA"):
        orders = shop.get_orders_today()
        st.metric("CA Jour", f"{sum(float(o['total_price']) for o in orders)} €", f"{len(orders)} cmds")

with tab2:
    st.subheader("🎬 Studio Créatif")
    if st.button("Générer Script Vidéo"):
        prods = shop.get_products()
        if prods:
            p = random.choice(prods)
            st.info(f"Produit : {p['title']}")
            st.write(marketing.generate_strategy(p['title']))
        else: st.warning("Shop vide.")

with tab3:
    st.subheader("🕵️ Laboratoire de Recherche")
    st.markdown("""
    L'Agent Hunter analyse la saison et ta niche pour trouver des pépites.
    *Clique ci-dessous quand tu as besoin d'inspiration pour de nouveaux produits.*
    """)
    
    if st.button("🔍 Lancer la recherche (Agent Hunter)"):
        with st.spinner("Analyse des tendances Hiver/Animaux en cours..."):
            rapport = hunter.hunt_products(niche="Accessoires pour Chiens et Chats")
            st.success("Rapport terminé !")
            st.markdown(rapport)
            
            if st.button("Envoyer ce rapport sur Telegram"):
                tg.send_message(f"🕵️ **Rapport Sourcing**\n\n{rapport}")
                st.toast("Envoyé !")

