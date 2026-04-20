import asyncio
from pathlib import Path
import time
import streamlit as st
import inngest
from dotenv import load_dotenv
import os
import requests

# Konfiguration laden
load_dotenv()

st.set_page_config(page_title="RAG", page_icon="📄", layout="centered")

# --- Initialisierung des Chat-Verlaufs ---
if "messages" not in st.session_state:
    st.session_state.messages = []


# --- Hilfsfunktionen ---

def run_async(coro):
    """Erstellt eine neue Event-Loop für jede Anfrage."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def get_inngest_client() -> inngest.Inngest:
    return inngest.Inngest(app_id="smart_query_generation", is_production=False)


def save_uploaded_pdf(file) -> Path:
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_path = uploads_dir / file.name
    file_path.write_bytes(file.getbuffer())
    return file_path


async def send_rag_ingest_event(pdf_path: Path) -> None:
    client = get_inngest_client()
    await client.send(
        inngest.Event(
            name="sqg/inngest_pdf",
            data={"pdf_path": str(pdf_path.resolve()), "source_id": pdf_path.name},
        )
    )


async def send_rag_query_event(question: str, top_k: int) -> str:
    client = get_inngest_client()
    current_source_id = st.session_state.get("current_source_id")
    result = await client.send(
        inngest.Event(
            name="sqg/query_pdf_ai",
            data={"question": question, "top_k": top_k, "source_id": current_source_id},
        )
    )
    return result[0]


def _inngest_api_base() -> str:
    return os.getenv("INNGEST_API_BASE", "http://127.0.0.1:8288/v1")


def fetch_runs(event_id: str) -> list[dict]:
    url = f"{_inngest_api_base()}/events/{event_id}/runs"
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.json().get("data", [])


def wait_for_run_output(event_id: str, timeout_s: float = 120.0) -> dict:
    start = time.time()
    while time.time() - start < timeout_s:
        runs = fetch_runs(event_id)
        if runs:
            run = runs[0]
            if run.get("status") in ("Completed", "Succeeded", "Success", "Finished"):
                return run.get("output") or {}
            if run.get("status") in ("Failed", "Cancelled"):
                raise RuntimeError("Verarbeitung fehlgeschlagen.")
        time.sleep(0.5)
    raise TimeoutError("Zeitüberschreitung.")


# --- Benutzeroberfläche ---

st.title("📄 PDF Wissensdatenbank mit Verlauf")

uploaded = st.file_uploader("PDF hochladen", type=["pdf"])

if uploaded:
    if st.session_state.get("last_processed_file") != uploaded.name:
        with st.spinner("Datei wird analysiert..."):
            path = save_uploaded_pdf(uploaded)
            st.session_state["current_source_id"] = path.name
            run_async(send_rag_ingest_event(path))
            st.session_state["last_processed_file"] = uploaded.name
        st.success(f"Bereit: {path.name}")

st.divider()

# Eingabe-Formular
with st.form("query_form", clear_on_submit=True):
    user_input = st.text_input("Ihre Frage:")
    top_k_val = st.number_input("Top K", min_value=1, max_value=20, value=5)
    submit = st.form_submit_button("Frage senden")

    if submit and user_input.strip():
        if "current_source_id" not in st.session_state:
            st.error("Bitte laden Sie zuerst ein PDF hoch.")
        else:
            with st.spinner("KI denkt nach..."):
                try:
                    e_id = run_async(send_rag_query_event(user_input, int(top_k_val)))
                    output = wait_for_run_output(e_id)

                    # Ergebnis zum Verlauf hinzufügen
                    new_entry = {
                        "question": user_input,
                        "answer": output.get("answer", "Keine Antwort."),
                        "sources": output.get("sources", [])
                    }
                    # Neue Nachricht oben einfügen
                    st.session_state.messages.insert(0, new_entry)

                except Exception as e:
                    st.error(f"Fehler: {e}")

# --- Chat-Verlauf anzeigen ---
if st.session_state.messages:
    st.subheader("Verlauf")
    for idx, msg in enumerate(st.session_state.messages):
        with st.container(border=True):
            st.markdown(f"**Frage:** {msg['question']}")
            st.markdown(f"**Antwort:** {msg['answer']}")
            if msg['sources']:
                with st.expander(f"Quellen zu dieser Antwort"):
                    for s in set(msg['sources']):
                        st.write(f"📍 {s}")
