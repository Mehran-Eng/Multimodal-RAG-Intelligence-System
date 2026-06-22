"""
Multi-format document parser.
Routes file types to appropriate extraction strategies.
Extracts text, tables, and page images from documents.
"""
import os
import io
import logging
from typing import Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ParsedPage:
    """Represents a single parsed page/sheet/slide."""
    page_number: int
    text: str
    tables: list[str] = field(default_factory=list)
    image_path: Optional[str] = None  # Path to rendered page image


@dataclass
class ParsedDocument:
    """Full parsed document result."""
    pages: list[ParsedPage]
    total_pages: int
    metadata: dict = field(default_factory=dict)


def parse_document(file_path: str, file_type: str) -> ParsedDocument:
    """
    Main entry point — routes to correct parser based on file type.
    """
    file_type = file_type.lower().strip()

    parsers = {
        "pdf": parse_pdf,
        "docx": parse_word,
        "xlsx": parse_excel,
        "pptx": parse_powerpoint,
        "png": parse_image,
        "jpg": parse_image,
        "jpeg": parse_image,
        "txt": parse_text,
    }

    parser = parsers.get(file_type)
    if not parser:
        raise ValueError(f"Unsupported file type: {file_type}")

    logger.info(f"Parsing {file_type} file: {file_path}")
    return parser(file_path)


def parse_pdf(file_path: str) -> ParsedDocument:
    """
    Parse PDF using PyMuPDF for text + pdfplumber for tables.
    Also renders each page as an image for vision embedding.
    """
    import fitz  # PyMuPDF
    pages = []

    doc = fitz.open(file_path)
    total_pages = len(doc)

    for page_num in range(total_pages):
        page = doc[page_num]

        # Extract text
        text = page.get_text("text")

        # Extract tables using basic block analysis
        tables = []
        blocks = page.get_text("blocks")
        for block in blocks:
            block_text = block[4] if len(block) > 4 else ""
            if isinstance(block_text, str) and "\t" in block_text:
                tables.append(block_text)

        # Render page as image for vision
        image_path = None
        try:
            images_dir = os.path.join(os.path.dirname(file_path), "page_images")
            os.makedirs(images_dir, exist_ok=True)
            pix = page.get_pixmap(dpi=150)
            image_path = os.path.join(
                images_dir,
                f"{os.path.basename(file_path)}_page_{page_num + 1}.png"
            )
            pix.save(image_path)
        except Exception as e:
            logger.warning(f"Failed to render page {page_num + 1} as image: {e}")

        pages.append(ParsedPage(
            page_number=page_num + 1,
            text=text.strip(),
            tables=tables,
            image_path=image_path,
        ))

    doc.close()

    # Try pdfplumber for better table extraction
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            for i, pdf_page in enumerate(pdf.pages):
                extracted_tables = pdf_page.extract_tables()
                if extracted_tables and i < len(pages):
                    for table in extracted_tables:
                        table_text = "\n".join(
                            " | ".join(str(cell or "") for cell in row)
                            for row in table
                        )
                        if table_text.strip():
                            pages[i].tables.append(table_text)
    except Exception as e:
        logger.warning(f"pdfplumber table extraction failed: {e}")

    return ParsedDocument(pages=pages, total_pages=total_pages, metadata={"file_type": "pdf"})


def parse_word(file_path: str) -> ParsedDocument:
    """Parse Word (.docx) file — extracts paragraphs, tables, headings."""
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    pages = []
    current_text = []
    current_page = 1

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        # Add heading markers
        if para.style and para.style.name.startswith("Heading"):
            level = para.style.name.replace("Heading", "").strip() or "1"
            text = f"{'#' * int(level)} {text}"

        current_text.append(text)

        # Split into pseudo-pages every ~3000 chars
        full_text = "\n".join(current_text)
        if len(full_text) > 3000:
            pages.append(ParsedPage(page_number=current_page, text=full_text))
            current_text = []
            current_page += 1

    # Remaining text
    if current_text:
        pages.append(ParsedPage(page_number=current_page, text="\n".join(current_text)))

    # Extract tables
    for table_idx, table in enumerate(doc.tables):
        table_text = ""
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            table_text += row_text + "\n"

        if table_text.strip():
            # Add table to nearest page
            target_page = min(table_idx, len(pages) - 1) if pages else 0
            if pages:
                pages[target_page].tables.append(table_text.strip())
            else:
                pages.append(ParsedPage(
                    page_number=1,
                    text="",
                    tables=[table_text.strip()],
                ))

    if not pages:
        pages.append(ParsedPage(page_number=1, text="[Empty document]"))

    return ParsedDocument(
        pages=pages,
        total_pages=len(pages),
        metadata={"file_type": "docx"},
    )


def parse_excel(file_path: str) -> ParsedDocument:
    """Parse Excel (.xlsx) — each sheet becomes a page."""
    from openpyxl import load_workbook

    wb = load_workbook(file_path, data_only=True)
    pages = []

    for sheet_idx, sheet_name in enumerate(wb.sheetnames):
        ws = wb[sheet_name]
        rows_text = []

        for row in ws.iter_rows(values_only=True):
            row_values = [str(cell) if cell is not None else "" for cell in row]
            if any(v.strip() for v in row_values):
                rows_text.append(" | ".join(row_values))

        text = f"Sheet: {sheet_name}\n" + "\n".join(rows_text)

        pages.append(ParsedPage(
            page_number=sheet_idx + 1,
            text=text.strip(),
            tables=["\n".join(rows_text)] if rows_text else [],
        ))

    if not pages:
        pages.append(ParsedPage(page_number=1, text="[Empty spreadsheet]"))

    return ParsedDocument(
        pages=pages,
        total_pages=len(pages),
        metadata={"file_type": "xlsx"},
    )


def parse_powerpoint(file_path: str) -> ParsedDocument:
    """Parse PowerPoint (.pptx) — each slide becomes a page."""
    from pptx import Presentation

    prs = Presentation(file_path)
    pages = []

    for slide_idx, slide in enumerate(prs.slides):
        texts = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        texts.append(text)

        # Get slide notes
        notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"[Speaker Notes: {notes}]")

        page_text = "\n".join(texts) if texts else "[Empty slide]"
        pages.append(ParsedPage(
            page_number=slide_idx + 1,
            text=page_text,
        ))

    if not pages:
        pages.append(ParsedPage(page_number=1, text="[Empty presentation]"))

    return ParsedDocument(
        pages=pages,
        total_pages=len(pages),
        metadata={"file_type": "pptx"},
    )


def parse_image(file_path: str) -> ParsedDocument:
    """Parse image file — OCR text extraction + keep original for vision."""
    from PIL import Image

    text = ""

    # Try OCR with pytesseract
    try:
        import pytesseract
        img = Image.open(file_path)
        text = pytesseract.image_to_string(img)
    except ImportError:
        logger.warning("pytesseract not installed — skipping OCR, will use vision model")
        text = "[Image — OCR not available, using vision model for analysis]"
    except Exception as e:
        logger.warning(f"OCR failed: {e}")
        text = "[Image — OCR failed, using vision model for analysis]"

    return ParsedDocument(
        pages=[ParsedPage(
            page_number=1,
            text=text.strip() or "[Image content]",
            image_path=file_path,
        )],
        total_pages=1,
        metadata={"file_type": "image"},
    )


def parse_text(file_path: str) -> ParsedDocument:
    """Parse plain text file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # Split into pseudo-pages every ~3000 chars
    pages = []
    page_num = 1
    for i in range(0, len(content), 3000):
        chunk = content[i:i + 3000]
        pages.append(ParsedPage(page_number=page_num, text=chunk.strip()))
        page_num += 1

    if not pages:
        pages.append(ParsedPage(page_number=1, text="[Empty file]"))

    return ParsedDocument(
        pages=pages,
        total_pages=len(pages),
        metadata={"file_type": "txt"},
    )
