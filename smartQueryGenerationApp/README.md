#Lokales RAG System

Dieses Projekt implementiert ein lokales Retrieval-Augmented-Generation (RAG) System zur Verarbeitung und semantischen Abfrage von PDF-Dokumenten.

## Systemkomponenten

- FastAPI Backend  
- Inngest Event-System  
- Qdrant Vektordatenbank (Docker)  
- Ollama (LLM + Embeddings)  
- Streamlit Frontend  
- OCR mit Tesseract  

Alle Komponenten laufen lokal.

---

# Voraussetzungen

Bitte stellen Sie sicher, dass folgende Software installiert ist:

- Python 3.13  
- uv (Python Package Manager)  
- Docker  
- Node.js (für Inngest CLI)  
- Ollama  
- Tesseract OCR  

---

# 1️⃣ Installation der Python-Abhängigkeiten

Im Projektordner ausführen:

```bash
uv add fastapi uvicorn inngest python-dotenv qdrant-client llama-index-core llama-index-readers-file streamlit openapi
```

Zusätzliche Pakete installieren:

```bash
uv pip install llama-index-readers-file tesseract
uv pip install pymupdf llama-index-readers-file
uv pip install pytesseract pdf2image
uv pip install pymupdf
```

---

# 2️⃣ Ollama Modelle herunterladen

Nach Installation von Ollama:

```bash
ollama pull mxbai-embed-large
ollama pull llama3
brew install poppler
```

Diese Modelle werden verwendet für:

- Embedding-Generierung  
- Antwortgenerierung (LLM)  

---

# 3️⃣ Qdrant Vektordatenbank starten (Docker)

Falls der Container noch nicht existiert:

```bash
docker run -d \
--name rag_qdrant_db \
-p 6333:6333 \
-v "./qdrant_storage:/qdrant/storage" \
qdrant/qdrant
```

Falls der Container bereits existiert:

```bash
docker start smart_query_generation_qdrant_db
```

Die Datenbank läuft unter:

http://localhost:6333

---

# 4️⃣ Backend starten (FastAPI)

```bash
uv run uvicorn main:application_api
```

Backend läuft unter:

http://127.0.0.1:8000

---

# 5️⃣ Inngest Dev Server starten

In einem neuen Terminal:

```bash
npx inngest-cli@latest dev -u http://127.0.0.1:8000/api/inngest --no-discovery
```

---

# 6️⃣ Frontend starten (Streamlit)

In einem neuen Terminal:

```bash
uv run streamlit run ./streamlit_app.py
```

Streamlit öffnet automatisch im Browser.

---

# Reihenfolge zum Starten

1. Docker (Qdrant)
2. Backend (FastAPI)
3. Inngest Dev Server
4. Streamlit Frontend

---

# Systemübersicht

Workflow:

1. PDF hochladen  
2. Text wird extrahiert (inkl. OCR bei Scans)  
3. Text wird in Chunks aufgeteilt  
4. Embeddings werden erzeugt  
5. Speicherung in Qdrant  
6. Frage stellen  
7. Semantische Suche  
8. Antwortgenerierung durch LLM (lokal via Ollama)  

---

# Stoppen des Systems

Backend stoppen:  
CTRL + C  

Inngest stoppen:  
CTRL + C  

Streamlit stoppen:  
CTRL + C  

Docker Container stoppen:

```bash
docker stop smart_query_generation_qdrant_db
```