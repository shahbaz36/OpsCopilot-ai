import pymupdf
from pathlib import Path
import os
import unicodedata
import re
import logging

logger = logging.getLogger(__name__)

def extract_pdf(pdf_path , filename:str , doc_id, workspace_id: str = "default_ws") -> dict: 
    file={
        "workspace_id":workspace_id,
        "document_id":doc_id, 
        "source":filename,
        "pages" : []
    }
    try:
        doc = (
            pymupdf.open(stream=pdf_path, filetype="pdf")
            if isinstance(pdf_path, (bytes, bytearray))
            else pymupdf.open(pdf_path)
        )
        with doc:
            for page_num, page in enumerate(doc):
                text = page.get_text("text")
                file["pages"].append({"page_number":page_num+1, "text":text})
    except Exception as e: 
        logger.error("The given file is missing or not in a pdf format")
        raise ValueError(f"Failed to read PDF file: {e}") from e
    # print(file)
    return file 
    

def clean_page_text(text: str) -> str:
    # 1. Replace common PDF encoding artifacts
    text = text.replace("\\225", "• ").replace("\\227", "— ")
    
    # 2. Remove standard page footer / header noise (regex)
    text = re.sub(r'CONFIDENTIAL & PROPRIETARY\s*—\s*OPSCOPILOT.*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'Page \d+ of \d+', '', text, flags=re.IGNORECASE)
    text = re.sub(r'REF:\s*[\w\-\.]+', '', text)

    # 3. Strip trailing whitespace per line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)
    
    # 4. 3+ newlines into 2 (so blank lines with spaces collapse cleanly)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()

def normalize(file_data: dict) -> dict:
    normalized_pages = []
    for page in file_data["pages"]:
        cleaned = clean_page_text(page["text"])
        if cleaned:  # Ignore completely empty pages
            normalized_pages.append({
                "page_number": page["page_number"],
                "text": cleaned
            })
            
    file_data["pages"] = normalized_pages
    return file_data


def extractor() -> list[dict] : 
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    input_dir = PROJECT_ROOT/"app/pipelines/trial_docs"
    pdf_files = list(input_dir.glob("*.pdf"))

    documents = []

    for i, pdf_path in enumerate(pdf_files): 
        extracted_file = extract_pdf(pdf_path, i)
        normalize_file = normalize(extracted_file)
        # print(normalize_file)
        documents.append(normalize_file)
    
    return documents


