# app/tools/pdf_reader.py
from langchain_community.document_loaders import PyPDFLoader

def read_pdf_text(path: str) -> str:
    loader = PyPDFLoader(path)
    pages = loader.load_and_split()
    return "".join(p.page_content for p in pages)
