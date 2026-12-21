import re
from pathlib import Path
from bs4 import BeautifulSoup
from pypdf import PdfReader


def clean_text(raw: str) -> str:
    """Normalize whitespace, drop invisible characters, and collapse noise lines."""
    if not raw:
        return ''
    text = raw.replace('\u00a0', ' ').replace('\ufeff', '').replace('\r', '\n')
    text = re.sub(r'[ \t]+', ' ', text)
    lines = []
    for line in text.split('\n'):
        line = line.strip()
        if len(line) < 2:
            continue
        lines.append(line)
    # Collapse excessive duplicate adjacent lines
    deduped = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)
    return '\n'.join(deduped).strip()


def extract_text_from_html(html: str) -> tuple[str, str]:
    """Return (title, cleaned_main_text) from an HTML page."""
    soup = BeautifulSoup(html, 'lxml')
    title = soup.title.get_text(' ', strip=True) if soup.title else ''
    for tag in soup(['script', 'style', 'noscript', 'iframe', 'svg', 'header', 'footer', 'nav', 'form']):
        tag.decompose()
    # Prefer main/article content containers when present
    main = soup.find('main') or soup.find('article') or soup.find(id=re.compile(r'content|main|primary', re.I)) or soup.body or soup
    text = main.get_text('\n', strip=True)
    return clean_text(title), clean_text(text)


def extract_text_from_pdf(pdf_path: str | Path) -> tuple[str, int]:
    """Extract text from a PDF file using pypdf. Returns (text, page_count)."""
    reader = PdfReader(str(pdf_path))
    pages_text = []
    for idx, page in enumerate(reader.pages):
        extracted = page.extract_text() or ''
        cleaned = clean_text(extracted)
        if cleaned:
            pages_text.append(f'[Page {idx + 1}]\n{cleaned}')
    return '\n\n'.join(pages_text), len(reader.pages)


def is_valid_pdf_bytes(header: bytes) -> bool:
    """Check PDF magic bytes."""
    return header.startswith(b'%PDF-')


def chunk_text(text: str, chunk_size: int = 750, overlap: int = 140) -> list[str]:
    """Split text into meaningful overlapping chunks preserving paragraph/sentence boundaries."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    paragraphs = [p.strip() for p in re.split(r'\n{2,}|\n', cleaned) if p.strip()]
    chunks: list[str] = []
    current = ''

    for para in paragraphs:
        # Handle very long single paragraphs by splitting on sentence boundaries
        if len(para) > chunk_size:
            sentences = re.split(r'(?<=[.!?।])\s+', para)
        else:
            sentences = [para]

        for piece in sentences:
            piece = piece.strip()
            if not piece:
                continue
            if not current:
                current = piece
            elif len(current) + 1 + len(piece) <= chunk_size:
                current = f'{current} {piece}'
            else:
                chunks.append(current.strip())
                tail = current[-overlap:].strip() if overlap > 0 else ''
                # Avoid slicing mid-word on overlap
                if tail and ' ' in tail:
                    tail = tail.split(' ', 1)[1].strip()
                current = f'{tail} {piece}'.strip() if tail else piece
                # Hard-split extraordinarily long tokens/sentences
                while len(current) > chunk_size * 1.4:
                    chunks.append(current[:chunk_size].strip())
                    current = current[chunk_size - overlap:].strip()

    if current.strip():
        chunks.append(current.strip())

    return chunks
