import streamlit as st

from core import ai_engine, pdf_export

SYSTEM = ('Write a research brief in markdown: research questions, outline, summary, comparison of viewpoints, '
          'advantages, disadvantages, conclusions and what to verify. You have no web access: do not invent '
          'sources, URLs, dates or statistics.')
NOTE = "> Model-generated, without live web research. Verify before relying on it.\n\n"


def render(key):
    st.header("AI Research Lab")
    st.info(NOTE[2:].strip())
    topic = st.text_input("Research topic", max_chars=300)
    if st.button("Research") and topic.strip():
        if not key:
            st.warning("Add your Groq API key in the sidebar.")
        else:
            try:
                with st.spinner("Researching"):
                    st.session_state.research = NOTE + ai_engine.complete(key, ai_engine.SMART, SYSTEM, topic)
            except Exception as e:
                st.error(f"Request failed ({type(e).__name__}). Try again.")
    if "research" in st.session_state:
        st.markdown(st.session_state.research)
        st.download_button("Download .md", st.session_state.research, "research.md")
        st.download_button("Download .pdf", pdf_export.to_pdf(st.session_state.research), "research.pdf")
