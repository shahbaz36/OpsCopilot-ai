from app.pipelines import extractor
from pprint import pprint
from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_document(doc: dict, chunk_size: int = 800, chunk_overlap: int = 150) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " "]
    )
    
    chunks = []
    chunk_index = 0
    
    for page in doc["pages"]:
        page_chunks = splitter.split_text(page["text"])
        for text in page_chunks:
            chunks.append({
                "workspace_id": doc["workspace_id"],
                "document_id": doc["document_id"],
                "file_name": doc["source"],
                "page_number": page["page_number"],
                "chunk_index": chunk_index,
                "text": text
            })
            chunk_index += 1
            
    return chunks


def chunker(docs: list[dict] =None) -> list[dict]: 
    if docs is None: 
        docs = extractor.extractor()
    print('docs received', len(docs))
    all_chunks = [] 
    for doc in docs: 
        doc_chunks= chunk_document(doc)
        all_chunks.extend(doc_chunks)
    # pprint(all_chunks)
    return all_chunks



