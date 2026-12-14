"""Split Markdown into traceable passages and rank them by cosine similarity."""
import math
import re

CHUNK_SIZE = 800
OVERLAP = 100


def split_markdown(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = OVERLAP):
    if not text.strip():
        raise ValueError("Document is empty")
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk settings")
    headings = [(m.start(), m.group(1).strip()[:255]) for m in re.finditer(r"(?m)^#{1,6}\s+(.+)$", text)]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        section = next((title for pos, title in reversed(headings) if pos <= start), "Introduction")
        if text[start:end].strip():
            chunks.append({"text": text[start:end], "section": section, "start_offset": start, "end_offset": end})
        if end == len(text):
            break
        start = end - overlap
    return chunks


class SentenceEncoder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()


def cosine(a, b):
    if len(a) != len(b):
        raise ValueError("Embedding dimensions do not match")
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (norm_a * norm_b) if norm_a and norm_b else 0.0
