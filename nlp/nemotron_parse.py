# nlp/nemotron_parse.py
"""
Nemotron Parse 2.0 Integration Module.

Provides document parsing via NVIDIA's Nemotron Parse 2.0 model
with fallback to local parsing.
"""

import os
import re
import base64
import logging
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
import io

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False
    OpenAI = None

# Nemotron Parse 2.0 configuration
NEMOTRON_PARSE_MODEL = os.getenv("NEMOTRON_PARSE_MODEL", "nvidia/nemotron-parse-2.0")
NEMOTRON_PARSE_BASE_URL = os.getenv("NEMOTRON_PARSE_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
# Sending rendered resume pages to NVIDIA is opt-in. Default remains local-only.
NEMOTRON_PARSE_ENABLED = os.getenv("NEMOTRON_PARSE_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}

# PDF rendering settings
PDF_RENDER_DPI = 150
MAX_PAGES = 10
MAX_IMAGE_SIZE_MB = 5


@dataclass
class ParsedElement:
    """Represents a parsed document element from Nemotron Parse."""
    text: str
    semantic_class: str  # e.g., "section-header", "text", "table", "page-header"
    bbox: Optional[Dict[str, float]] = None  # x, y, width, height normalized 0-1
    page_number: int = 0
    reading_order: int = 0
    confidence: float = 1.0


@dataclass
class ParsedPage:
    """Represents a parsed page from Nemotron Parse."""
    page_number: int
    elements: List[ParsedElement] = field(default_factory=list)
    raw_text: str = ""
    width: int = 0
    height: int = 0


@dataclass
class NemotronParseResult:
    """Result from Nemotron Parse 2.0."""
    pages: List[ParsedPage]
    parser_used: str = "nemotron"  # "nemotron" or "fallback"
    parse_time_ms: float = 0
    error: Optional[str] = None


def _get_nemotron_client() -> Optional[Any]:
    """Get OpenAI-compatible client for Nemotron Parse 2.0."""
    if not HAS_OPENAI:
        return None
    if not NVIDIA_API_KEY:
        logger.warning("NVIDIA_API_KEY not configured, Nemotron Parse unavailable")
        return None
    try:
        return OpenAI(
            api_key=NVIDIA_API_KEY,
            base_url=NEMOTRON_PARSE_BASE_URL
        )
    except Exception as e:
        logger.error("Failed to create Nemotron client (%s)", type(e).__name__)
        return None


def _render_pdf_page_to_image(page: fitz.Page, dpi: int = PDF_RENDER_DPI) -> Image.Image:
    """Render a PDF page to a PIL Image."""
    pix = page.get_pixmap(dpi=dpi)
    img_data = pix.tobytes("png")
    return Image.open(io.BytesIO(img_data))


def _encode_image_to_base64(image: Image.Image) -> str:
    """Encode PIL Image to base64 string."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def _resize_image_if_needed(image: Image.Image, max_size_mb: float = MAX_IMAGE_SIZE_MB) -> Image.Image:
    """Resize image if it exceeds max size."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    size_mb = len(buffer.getvalue()) / (1024 * 1024)
    
    if size_mb <= max_size_mb:
        return image
    
    # Calculate scale factor
    scale = (max_size_mb / size_mb) ** 0.5
    new_width = int(image.width * scale)
    new_height = int(image.height * scale)
    
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)


def _parse_with_nemotron(pdf_path: str) -> NemotronParseResult:
    """
    Parse PDF using Nemotron Parse 2.0 via NVIDIA API.

    This private function also enforces the external-processing opt-in so
    callers cannot bypass the setting by invoking it directly.
    """
    start_time = time.time()
    if not NEMOTRON_PARSE_ENABLED:
        return NemotronParseResult(
            pages=[],
            parser_used="fallback",
            parse_time_ms=(time.time() - start_time) * 1000,
            error="External Nemotron parsing is disabled by configuration",
        )
    client = _get_nemotron_client()
    
    if not client:
        return NemotronParseResult(
            pages=[],
            parser_used="fallback",
            parse_time_ms=(time.time() - start_time) * 1000,
            error="Nemotron client not available"
        )
    
    try:
        doc = fitz.open(pdf_path)
        pages_result = []
        
        for page_num in range(min(len(doc), MAX_PAGES)):
            page = doc[page_num]
            
            # Render page to image
            image = _render_pdf_page_to_image(page, PDF_RENDER_DPI)
            image = _resize_image_if_needed(image)
            img_base64 = _encode_image_to_base64(image)
            
            # Call Nemotron Parse 2.0
            try:
                response = client.chat.completions.create(
                    model=NEMOTRON_PARSE_MODEL,
                    messages=[{
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "Parse this resume document page and extract all text with "
                                    "semantic structure. Identify: section headers, body text, "
                                    "tables, lists. Return structured JSON with elements containing: "
                                    "text, semantic_class (section-header/text/table/list/page-header), "
                                    "bbox (normalized 0-1), reading_order."
                                )
                            },
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{img_base64}"}
                            }
                        ]
                    }],
                    max_tokens=4000,
                    temperature=0,
                    response_format={"type": "json_object"}
                )
                
                content = response.choices[0].message.content
                if not content:
                    logger.warning(f"Empty response from Nemotron for page {page_num + 1}")
                    continue
                
                # Parse the JSON response
                import json
                try:
                    parsed = json.loads(content)
                    elements = []
                    
                    for idx, elem in enumerate(parsed.get("elements", [])):
                        elements.append(ParsedElement(
                            text=elem.get("text", ""),
                            semantic_class=elem.get("semantic_class", "text"),
                            bbox=elem.get("bbox"),
                            page_number=page_num,
                            reading_order=elem.get("reading_order", idx),
                            confidence=elem.get("confidence", 1.0)
                        ))
                    
                    pages_result.append(ParsedPage(
                        page_number=page_num,
                        elements=elements,
                        raw_text=parsed.get("full_text", ""),
                        width=image.width,
                        height=image.height
                    ))
                    
                except json.JSONDecodeError as e:
                    logger.warning("Failed to parse Nemotron JSON for page %d (%s)", page_num + 1, type(e).__name__)
                    # Fallback: create a single text element
                    pages_result.append(ParsedPage(
                        page_number=page_num,
                        elements=[ParsedElement(
                            text=content,
                            semantic_class="text",
                            page_number=page_num,
                            reading_order=0
                        )],
                        raw_text=content,
                        width=image.width,
                        height=image.height
                    ))
                    
            except Exception as e:
                logger.error("Nemotron API error for page %d (%s)", page_num + 1, type(e).__name__)
                # Continue with other pages
                continue
        
        doc.close()
        
        return NemotronParseResult(
            pages=pages_result,
            parser_used="nemotron",
            parse_time_ms=(time.time() - start_time) * 1000
        )
        
    except Exception as e:
        logger.error("Nemotron Parse failed (%s)", type(e).__name__)
        return NemotronParseResult(
            pages=[],
            parser_used="fallback",
            parse_time_ms=(time.time() - start_time) * 1000,
            error=str(e)
        )


def _parse_with_local_fallback(pdf_path: str) -> NemotronParseResult:
    """
    Fallback parser using local PyMuPDF text extraction.
    
    Creates a basic ParsedPage structure from raw text extraction.
    """
    start_time = time.time()
    
    try:
        doc = fitz.open(pdf_path)
        pages_result = []
        
        for page_num in range(min(len(doc), MAX_PAGES)):
            page = doc[page_num]
            text = page.get_text()
            
            # Simple heuristic: split by lines, detect potential headers
            lines = text.split('\n')
            elements = []
            
            for idx, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                # Heuristic: section headers are typically short, all caps, or known section names
                # But NOT job titles like "AI Intern – Infosys Springboard Internship 6.0"
                line_lower = line.lower()
                known_sections = [
                    'experience', 'education', 'skills', 'projects', 'certifications', 
                    'profile', 'summary', 'objective', 'internship', 'coursework',
                    'achievements', 'awards', 'publications', 'languages', 'interests'
                ]
                is_known_section = any(kw == line_lower or line_lower.startswith(kw + ' ') or line_lower.startswith(kw + '/') for kw in known_sections)
                
                is_header = (
                    (line.isupper() and len(line) > 3 and len(line) < 60)
                ) or is_known_section
                
                # Exclude obvious job titles (contain company-like suffixes or date patterns)
                if re.search(r'\b(?:intern|engineer|developer|analyst|manager|scientist|researcher)\b', line_lower):
                    if re.search(r'\b(?:at|–|-)\b', line) or any(suffix in line_lower for suffix in ['internship', 'inc', 'corp', 'llc', 'ltd', 'technologies', 'solutions', 'services']):
                        is_header = False
                
                elements.append(ParsedElement(
                    text=line,
                    semantic_class="section-header" if is_header else "text",
                    page_number=page_num,
                    reading_order=idx
                ))
            
            pages_result.append(ParsedPage(
                page_number=page_num,
                elements=elements,
                raw_text=text,
                width=int(page.rect.width),
                height=int(page.rect.height)
            ))
        
        doc.close()
        
        return NemotronParseResult(
            pages=pages_result,
            parser_used="local_fallback",
            parse_time_ms=(time.time() - start_time) * 1000
        )
        
    except Exception as e:
        logger.error("Local fallback parsing failed (%s)", type(e).__name__)
        return NemotronParseResult(
            pages=[],
            parser_used="fallback",
            parse_time_ms=(time.time() - start_time) * 1000,
            error=str(e)
        )


def parse_document(pdf_path: str, use_nemotron: Optional[bool] = None) -> NemotronParseResult:
    """
    Parse a document using Nemotron Parse 2.0 with local fallback.
    
    Args:
        pdf_path: Path to PDF file
        use_nemotron: Whether to attempt Nemotron Parse first
        
    Returns:
        NemotronParseResult with parsed pages
    """
    if not os.path.exists(pdf_path):
        return NemotronParseResult(
            pages=[],
            parser_used="error",
            error=f"File not found: {pdf_path}"
        )
    
    # External processing requires an explicit server-side opt-in. A caller
    # cannot override the privacy setting by passing use_nemotron=True.
    requested = True if use_nemotron is None else bool(use_nemotron)
    if requested and NEMOTRON_PARSE_ENABLED and NVIDIA_API_KEY:
        result = _parse_with_nemotron(pdf_path)
        if result.pages and not result.error:
            logger.info(f"Nemotron Parse succeeded: {len(result.pages)} pages in {result.parse_time_ms:.0f}ms")
            return result
        logger.warning("Nemotron Parse failed or returned no content; using local fallback")
    
    # Fallback to local parser
    logger.info("Using local fallback parser")
    return _parse_with_local_fallback(pdf_path)


def parse_document_from_bytes(pdf_bytes: bytes, use_nemotron: Optional[bool] = None) -> NemotronParseResult:
    """Parse document from bytes (e.g., uploaded file)."""
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
        f.write(pdf_bytes)
        tmp_path = f.name
    
    try:
        return parse_document(tmp_path, use_nemotron)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    path = sys.argv[1] if len(sys.argv) > 1 else "../uploads/VOIS_Resume.docx"
    # Note: This only works for PDF, would need conversion for DOCX
    if path.endswith('.pdf'):
        result = parse_document(path)
        print(f"Parser used: {result.parser_used}")
        print(f"Parse time: {result.parse_time_ms:.0f}ms")
        print(f"Pages: {len(result.pages)}")
        for page in result.pages:
            print(f"  Page {page.page_number}: {len(page.elements)} elements")
            for elem in page.elements[:5]:
                print(f"    [{elem.semantic_class}] {elem.text[:80]}")
    else:
        print("Test requires PDF file")