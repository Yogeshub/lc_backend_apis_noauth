# app/tools/ucp_loader.py
import os
from PyPDF2 import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

def load_ucp_db(pdf_path: str, persist_dir: str):
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-mpnet-base-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": False},
    )
    if os.path.exists(persist_dir) and os.listdir(persist_dir):
        return Chroma(persist_directory=persist_dir, embedding_function=embeddings)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"UCP PDF not found: {pdf_path}")
    reader = PdfReader(pdf_path)
    pages = [p.extract_text() or "" for p in reader.pages]
    ucp_text = "\n\n".join(pages)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    texts = splitter.split_text(ucp_text)
    ucp_db = Chroma.from_texts(texts, embedding=embeddings, persist_directory=persist_dir)
    ucp_db.persist()
    return ucp_db


def load_ucp_db_from_dir(persist_dir: str):
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-mpnet-base-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": False}
    )
    if not os.path.exists(persist_dir):
        raise FileNotFoundError("No persisted ucp chroma at " + persist_dir)
    return Chroma(persist_directory=persist_dir, embedding_function=embeddings, collection_name=CHROMA_COLLECTION)
