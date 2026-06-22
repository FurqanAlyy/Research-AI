import fitz  # PyMuPDF
import re
from config import CHUNK_SIZE, CHUNK_OVERLAP, MAX_CHUNKS


def extract_pdf_text(content: bytes) -> tuple[str, dict]:
    doc = fitz.open(stream=content, filetype="pdf")
    try:
        full_text = [page.get_text("text") for page in doc]
    finally:
        doc.close()

    text = "\n".join(full_text)
    text = _clean_text(text)

    metadata = {
        "page_count": len(full_text),
        "char_count": len(text),
        "word_count": len(text.split()),
    }

    return text, metadata


def _clean_text(text: str) -> str:
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    lines = [l.strip() for l in text.splitlines()]
    return '\n'.join(l for l in lines if l)


def chunk_text(text: str) -> list[str]:
    sentences = re.split(r'(?<=[.!?])\s+', text)

    chunks = []
    current = []
    current_len = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if current_len + len(sentence) > CHUNK_SIZE and current:
            chunks.append(' '.join(current))
            # Keep overlap: retain last sentence(s) for context
            overlap_text = ' '.join(current)
            overlap_start = max(0, len(overlap_text) - CHUNK_OVERLAP)
            overlap = overlap_text[overlap_start:]
            current = [overlap] if overlap else []
            current_len = len(overlap)

        current.append(sentence)
        current_len += len(sentence) + 1

        if len(chunks) >= MAX_CHUNKS:
            break

    if current:
        chunks.append(' '.join(current))

    return chunks[:MAX_CHUNKS]
