import base64
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()
from database import db  # noqa: E402
from modules import chat, knowledge_base, memory, productivity, learning, agent_center, research, coding, insights, settings  # noqa: E402

st.set_page_config(page_title="AuraMind AI", page_icon="✨", layout="wide")
db.init()

WALLS = {
    "Daylight White": "background-color:#F8FAFC;background-image:radial-gradient(#CBD5E1 1px,transparent 1px);background-size:22px 22px",
    "Morning Sunrise": "background:linear-gradient(160deg,#FFD9C2,#FFF8E7)",
    "Mint Breeze": "background:linear-gradient(160deg,#DCEBDD,#DBEEFF)",
    "Lavender Mist": "background:linear-gradient(160deg,#E6DBFA,#FFFFFF)",
    "Paper Notebook": "background:repeating-linear-gradient(#FFFDF5 0 31px,#DDE3EA 31px 32px)",
    "Custom Wallpaper": "",
}
try:
    secret = st.secrets.get("GROQ_API_KEY", "")
except Exception:
    secret = ""

with st.sidebar:
    st.title("✨ AuraMind AI")
    st.caption("Your personal intelligence. Your evolving AI workspace.")
    page = st.radio("Workspace", ["AI Workspace", "Knowledge Base", "Productivity Hub", "Learning Lab", "Agent Command Center", "AI Research Lab", "Coding Workspace", "Memory Vault", "Journal", "Knowledge Graph", "Analytics", "Evaluation Lab", "Settings and Privacy"])
    key = secret or os.getenv("GROQ_API_KEY", "") or st.text_input("Groq API key", type="password")
    saved = db.run("SELECT value FROM user_preferences WHERE key='learn'")
    learn = st.toggle("Learn from my messages", value=bool(saved) and saved[0]["value"] == "1")
    db.run("INSERT OR REPLACE INTO user_preferences VALUES('learn',?)", ("1" if learn else "0",))
    wall = st.selectbox("Wallpaper", list(WALLS))
    style = WALLS[wall]
    if wall == "Custom Wallpaper":
        up = st.file_uploader("PNG or JPG, up to 3 MB", ["png", "jpg", "jpeg"])
        if up:
            data = up.getvalue()
            mime = "png" if data.startswith(b"\x89PNG") else "jpeg" if data.startswith(b"\xff\xd8\xff") else None
            if mime and len(data) <= 3_000_000:
                url = f"data:image/{mime};base64,{base64.b64encode(data).decode()}"
                style = f"background:linear-gradient(rgba(255,255,255,.75),rgba(255,255,255,.75)),url({url}) center/cover fixed"
            else:
                st.error("Use a real PNG or JPG under 3 MB.")

css = Path(__file__).with_name("assets").joinpath("styles.css").read_text()
st.markdown(f"<style>{css}.stApp{{{style}}}</style>", unsafe_allow_html=True)
if "toast" in st.session_state:
    st.toast(st.session_state.pop("toast"))
if page == "AI Workspace":
    chat.render(key, learn)
elif page == "Knowledge Base":
    knowledge_base.render(key)
elif page == "Productivity Hub":
    productivity.render(key)
elif page == "Learning Lab":
    learning.render(key)
elif page == "Agent Command Center":
    agent_center.render(key)
elif page == "AI Research Lab":
    research.render(key)
elif page == "Coding Workspace":
    coding.render(key)
elif page == "Journal":
    insights.journal(key)
elif page == "Knowledge Graph":
    insights.graph()
elif page == "Analytics":
    insights.analytics()
elif page == "Evaluation Lab":
    insights.evaluation(key)
elif page == "Settings and Privacy":
    settings.render()
else:
    memory.render()
