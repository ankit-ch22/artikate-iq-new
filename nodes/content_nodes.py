"""
Graph 1 — Content Ingestion nodes.
Handles PDF (bytes), URL scraping, and video (Gemini native).
"""
import hashlib
import os
import httpx
from state import IQoreState
from llm_router import get_llm


# ── Node 1: detect content type ──────────────────────────────────

def detect_content_type(state: IQoreState) -> IQoreState:
    source = state.get("content_source", "")
    if not source:
        return {**state, "error": "content_source is required", "next_action": "error"}

    lower = source.lower()
    if lower.endswith(".docx"):
        ctype = "docx"
    elif lower.endswith(".pptx"):
        ctype = "pptx"
    elif lower.endswith(".pdf") or (lower.endswith(".pdf") and lower.startswith("http")):
        ctype = "pdf"
    elif "pdf" in lower and not lower.startswith("http"):
        ctype = "pdf"
    elif lower.endswith(".md") or lower.endswith(".markdown"):
        ctype = "markdown"
    elif lower.endswith(".txt"):
        ctype = "text"
    elif any(v in lower for v in ["youtube.com", "youtu.be", "vimeo.com", ".mp4", ".mov"]):
        ctype = "video"
    else:
        ctype = "url"

    return {**state, "content_type": ctype}


# ── Node 2a: extract PDF ─────────────────────────────────────────

async def extract_pdf(state: IQoreState) -> IQoreState:
    """Download PDF from S3/URL into memory. Uses Gemini 2.5 Pro for large docs."""
    source = state["content_source"]
    try:
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            resp = await client.get(source)
            if resp.status_code != 200:
                return {**state, "error": f"PDF download failed: HTTP {resp.status_code}", "next_action": "error"}
            pdf_bytes = resp.content
            if not (pdf_bytes.startswith(b"%PDF") or "pdf" in resp.headers.get("content-type", "").lower()):
                return {**state, "error": "Downloaded content is not a PDF", "next_action": "error"}

        pdf_hash = hashlib.md5(pdf_bytes).hexdigest()
        return {**state, "pdf_bytes": pdf_bytes, "pdf_hash": pdf_hash}
    except Exception as e:
        return {**state, "error": f"PDF extraction error: {e}", "next_action": "error"}


# ── Node 2b: extract plain text / markdown file ──────────────────

async def extract_text_file(state: IQoreState) -> IQoreState:
    """
    Load a .txt or .md file — from local path or URL.
    Markdown is stored as-is; the splitter handles it downstream.
    """
    source = state["content_source"]
    try:
        if source.startswith("http://") or source.startswith("https://"):
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                resp = await client.get(source, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                text = resp.text
        else:
            with open(source, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()

        if not text.strip():
            return {**state, "error": "File is empty", "next_action": "error"}

        return {**state, "chunks": [text]}
    except Exception as e:
        return {**state, "error": f"Text/Markdown file read error: {e}", "next_action": "error"}


# ── Node 2c: extract DOCX ───────────────────────────────────────

async def extract_docx(state: IQoreState) -> IQoreState:
    """Extract text from a .docx file (local path or URL)."""
    from docx import Document
    import io
    source = state["content_source"]
    try:
        if source.startswith("http://") or source.startswith("https://"):
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                resp = await client.get(source, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                file_bytes = io.BytesIO(resp.content)
        else:
            file_bytes = open(source, "rb")

        doc = Document(file_bytes)
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        # Include table cell text
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)

        text = "\n".join(parts)
        if not text.strip():
            return {**state, "error": "DOCX file is empty or has no extractable text", "next_action": "error"}
        return {**state, "chunks": [text]}
    except Exception as e:
        return {**state, "error": f"DOCX extraction error: {e}", "next_action": "error"}


# ── Node 2d: extract PPTX ───────────────────────────────────────

async def extract_pptx(state: IQoreState) -> IQoreState:
    """Extract text from a .pptx file (local path or URL), slide by slide."""
    from pptx import Presentation
    import io
    source = state["content_source"]
    try:
        if source.startswith("http://") or source.startswith("https://"):
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                resp = await client.get(source, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                file_bytes = io.BytesIO(resp.content)
        else:
            file_bytes = open(source, "rb")

        prs = Presentation(file_bytes)
        slides_text = []
        for i, slide in enumerate(prs.slides, 1):
            slide_parts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_parts.append(shape.text.strip())
            if slide_parts:
                slides_text.append(f"[Slide {i}]\n" + "\n".join(slide_parts))

        text = "\n\n".join(slides_text)
        if not text.strip():
            return {**state, "error": "PPTX file is empty or has no extractable text", "next_action": "error"}
        return {**state, "chunks": [text]}
    except Exception as e:
        return {**state, "error": f"PPTX extraction error: {e}", "next_action": "error"}


# ── Node 2e: scrape URL ──────────────────────────────────────────

async def scrape_url(state: IQoreState) -> IQoreState:
    """Scrape webpage text. Uses Gemini Flash."""
    from bs4 import BeautifulSoup
    source = state["content_source"]
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(source, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        # Remove script/style noise
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        # Store as single chunk list for downstream splitter
        return {**state, "chunks": [text]}
    except Exception as e:
        return {**state, "error": f"URL scrape error: {e}", "next_action": "error"}


# ── Node 2c: extract video ───────────────────────────────────────

async def extract_video(state: IQoreState) -> IQoreState:
    """
    Send video URL to Gemini 2.5 Pro for native video understanding.
    Returns transcript/summary as chunks.
    """
    source = state["content_source"]
    llm = get_llm("long_context")
    try:
        # Gemini supports YouTube URLs directly via the files API
        # We send the URL in a multimodal message
        from langchain_core.messages import HumanMessage
        message = HumanMessage(content=[
            {"type": "text", "text": (
                "You are an educational content extractor. "
                "Extract all key concepts, explanations, and examples from this video. "
                "Format as clear, structured text that can be used for learning."
            )},
            {"type": "image_url", "image_url": {"url": source}},
        ])
        response = llm.invoke([message])
        return {**state, "chunks": [response.content]}
    except Exception as e:
        return {**state, "error": f"Video extraction error: {e}", "next_action": "error"}


# ── Helper: OCR scanned PDF via Gemini Vision ────────────────────

def _ocr_pdf_with_gemini(pdf_bytes: bytes) -> str:
    """
    Render each PDF page to a PNG image using pymupdf, then send to Gemini
    Vision in batches of 5 pages. Falls back to empty string on failure.
    """
    import base64
    import fitz  # pymupdf
    from langchain_core.messages import HumanMessage

    try:
        llm = get_llm("long_context")  # Gemini 2.5 Pro preferred for vision
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_texts = []
        batch_size = 5

        for batch_start in range(0, len(doc), batch_size):
            batch_pages = list(range(batch_start, min(batch_start + batch_size, len(doc))))
            content = [{"type": "text", "text": (
                f"You are an OCR engine. Extract ALL text verbatim from these PDF pages "
                f"(pages {batch_start + 1}–{batch_start + len(batch_pages)}). "
                "Preserve headings, bullet points, and paragraph structure. "
                "Return only the extracted text with no commentary."
            )}]
            for page_num in batch_pages:
                page = doc[page_num]
                mat = fitz.Matrix(2, 2)  # 2× zoom for readability
                pix = page.get_pixmap(matrix=mat)
                png_bytes = pix.tobytes("png")
                b64 = base64.b64encode(png_bytes).decode()
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                })

            response = llm.invoke([HumanMessage(content=content)])
            page_texts.append(response.content)

        doc.close()
        return "\n\n".join(page_texts)

    except Exception as e:
        print(f"[_ocr_pdf_with_gemini] OCR failed: {e} — returning empty text")
        return ""


# ── Node 3: chunk and embed ──────────────────────────────────────

async def chunk_and_embed(state: IQoreState) -> IQoreState:
    """Split content into chunks and build vectorstore."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_community.vectorstores import Chroma
    from llm_router import get_embedding_model

    user_id = state["user_id"]
    topic_id = state["topic_id"]
    persist_dir = os.path.join("vectorstores", "users", user_id, "topics", topic_id)
    os.makedirs(persist_dir, exist_ok=True)

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)

    try:
        if state.get("pdf_bytes"):
            from pypdf import PdfReader
            import io
            pdf_bytes = state["pdf_bytes"]
            reader = PdfReader(io.BytesIO(pdf_bytes))
            raw_text = "\n".join(page.extract_text() or "" for page in reader.pages)

            # Scanned PDF detection: < 100 chars/page average → use Gemini Vision OCR
            avg_chars = len(raw_text.strip()) / max(len(reader.pages), 1)
            if avg_chars < 100:
                print(f"[chunk_and_embed] Scanned PDF detected (avg {avg_chars:.0f} chars/page) — using Gemini Vision OCR")
                raw_text = _ocr_pdf_with_gemini(pdf_bytes)

            docs = splitter.create_documents([raw_text])
        elif state.get("chunks"):
            docs = splitter.create_documents(state["chunks"])
        else:
            return {**state, "error": "No content to embed", "next_action": "error"}

        embeddings = get_embedding_model()
        vectorstore = Chroma.from_documents(docs, embeddings, persist_directory=persist_dir)

        return {**state, "vectorstore_path": persist_dir, "chunks": [d.page_content for d in docs]}
    except Exception as e:
        return {**state, "error": f"Chunking/embedding error: {e}", "next_action": "error"}


# ── Node 4: extract topic profile ────────────────────────────────

def extract_topic_concepts(state: IQoreState) -> IQoreState:
    """Use Gemini Flash to extract topic/domain from content sample."""
    chunks = state.get("chunks", [])
    if not chunks:
        return state

    sample = "\n".join(chunks[:3])[:3000]
    llm = get_llm("fast")
    prompt = (
        "Analyze this educational content and return a JSON object with:\n"
        '{"pdf_topic": "short topic name", "pdf_domain": "broad subject area", '
        '"pdf_summary": "2-3 sentence summary", "key_concepts": ["concept1", "concept2"]}\n\n'
        f"Content:\n{sample}\n\nReturn ONLY valid JSON."
    )
    try:
        response = llm.invoke(prompt)
        import json, re
        json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
        if json_match:
            profile = json.loads(json_match.group())
            return {**state, "topic_profile": profile}
    except Exception as e:
        print(f"[extract_topic_concepts] Warning: {e}")
    return state


# ── Node 5: save topic metadata ───────────────────────────────────

def save_topic_metadata(state: IQoreState) -> IQoreState:
    """Persist topic profile and PDF metadata to disk (JSON sidecar files)."""
    import json
    user_id = state["user_id"]
    topic_id = state["topic_id"]
    meta_dir = os.path.join("vectorstores", "users", user_id, "topics", topic_id)
    os.makedirs(meta_dir, exist_ok=True)

    if state.get("topic_profile"):
        meta_path = os.path.join(meta_dir, "topic_profile.json")
        with open(meta_path, "w") as f:
            json.dump(state["topic_profile"], f, indent=2)

    if state.get("content_source") and state.get("pdf_hash"):
        urls_path = os.path.join(meta_dir, "pdf_metadata.json")
        existing = {}
        if os.path.exists(urls_path):
            with open(urls_path) as f:
                existing = json.load(f)
        existing[state["content_source"]] = state["pdf_hash"]
        with open(urls_path, "w") as f:
            json.dump(existing, f, indent=2)

    return {**state, "next_action": "done"}
