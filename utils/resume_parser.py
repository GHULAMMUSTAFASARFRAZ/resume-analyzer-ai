"""
Resume text extraction for PDF and DOCX files.
"""
import os
import re


def extract_text_from_file(filepath: str) -> str:
    """Dispatch to the correct extractor based on file extension."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.pdf':
        return _extract_pdf(filepath)
    elif ext == '.docx':
        return _extract_docx(filepath)
    raise ValueError(f'Unsupported file type: {ext}')


def _extract_pdf(filepath: str) -> str:
    """Extract text from a PDF using pdfplumber (more accurate) with PyPDF2 fallback."""
    text = ''
    try:
        import pdfplumber
        with pdfplumber.open(filepath) as pdf:
            pages = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages.append(page_text)
            text = '\n'.join(pages)
    except Exception:
        pass

    if len(text.strip()) < 50:
        try:
            import PyPDF2
            with open(filepath, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                parts = []
                for page in reader.pages:
                    t = page.extract_text()
                    if t:
                        parts.append(t)
                text = '\n'.join(parts)
        except Exception as e:
            raise RuntimeError(f'PDF extraction failed: {e}')

    return _clean_text(text)


def _extract_docx(filepath: str) -> str:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(filepath)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

        # Also extract table cells
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())

        return _clean_text('\n'.join(paragraphs))
    except Exception as e:
        raise RuntimeError(f'DOCX extraction failed: {e}')


def _clean_text(text: str) -> str:
    """Normalize whitespace and remove junk characters from extracted text."""
    # Replace multiple spaces/tabs with a single space
    text = re.sub(r'[ \t]+', ' ', text)
    # Collapse 3+ newlines into 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.splitlines()]
    return '\n'.join(lines).strip()