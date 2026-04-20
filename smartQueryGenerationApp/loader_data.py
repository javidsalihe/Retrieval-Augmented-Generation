import ollama
import pytesseract
from pdf2image import convert_from_path
from llama_index.readers.file import PyMuPDFReader
from llama_index.core.node_parser import SentenceSplitter

EMBED_MODEL = "mxbai-embed-large"
EMBED_DIM = 1024

splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
MAX_CHARS_PER_CHUNK = 1000

def chuck_and_load_pdf(path: str):
    loader = PyMuPDFReader()
    documents = loader.load_data(file_path=path)
    full_text = " ".join([doc.text for doc in documents if hasattr(doc, 'text')])

    if len(full_text.strip()) < 20:
        print(" Datei ist ein Bild/Scan. Starte OCR...")
        images = convert_from_path(path)
        ocr_text = ""
        for img in images:
            ocr_text += pytesseract.image_to_string(img, lang='deu+eng')
        full_text = ocr_text

    if len(full_text.strip()) < 10:
        return ["Error: Dokument konnte nicht gelesen werden."]

    chunks = splitter.split_text(full_text)
    final_chunks = []
    for chunk in chunks:
        for i in range(0, len(chunk), MAX_CHARS_PER_CHUNK):
            final_chunks.append(chunk[i:i+MAX_CHARS_PER_CHUNK])
    return final_chunks

def embed_the_texts(texts: list[str]) -> list[list[float]]:
    all_embeddings = []
    for text in texts:
        response = ollama.embeddings(model=EMBED_MODEL, prompt=text)
        all_embeddings.append(response["embedding"])
    return all_embeddings







# alte code :
# import ollama
# import pytesseract
# from pdf2image import convert_from_path
# from llama_index.readers.file import PyMuPDFReader
# from llama_index.core.node_parser import SentenceSplitter
#
# EMBED_MODEL = "mxbai-embed-large"
# EMBED_DIM = 1024
#
# splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
#
#
# def chuck_und_load_the_pdf(path: str):
#     loader = PyMuPDFReader()
#     documents = loader.load_data(file_path=path)
#     full_text = " ".join([doc.text for doc in documents if hasattr(doc, 'text')])
#
#     if len(full_text.strip()) < 20:
#         print("⚠️ Datei ist ein Bild/Scan. Starte OCR...")
#         images = convert_from_path(path)
#         ocr_text = ""
#         for img in images:
#             ocr_text += pytesseract.image_to_string(img, lang='deu+eng')
#         full_text = ocr_text
#
#     if len(full_text.strip()) < 10:
#         return ["Error: Dokument konnte nicht gelesen werden."]
#
#     return splitter.split_text(full_text)
#
#
# def embed_the_texts(texts: list[str]) -> list[list[float]]:
#     all_embeddings = []
#     for text in texts:
#         safe_text = text[:1500]
#         response = ollama.embeddings(model=EMBED_MODEL, prompt=safe_text)
#         all_embeddings.append(response["embedding"])
#     return all_embeddings

