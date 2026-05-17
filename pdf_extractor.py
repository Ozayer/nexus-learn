import fitz  # PyMuPDF

def extract_text_from_pdf(pdf_path):
    """Extracts text from a PDF file."""
    text = ""
    try:
        with fitz.open(pdf_path) as pdf:
            for page_num in range(pdf.page_count):
                page = pdf[page_num]
                text += page.get_text("text")
    except Exception as e:
        text = f"Error extracting text: {str(e)}"
    return text


def extract_pages_from_pdf(pdf_path):
    """
    Extract text per page from a PDF.

    Returns:
        List of dicts: [{"text": str, "page": int}, ...] (1-indexed page numbers)
    """
    pages = []
    try:
        with fitz.open(pdf_path) as pdf:
            for i in range(pdf.page_count):
                text = pdf[i].get_text("text").strip()
                if text:
                    pages.append({"text": text, "page": i + 1})
    except Exception as e:
        pages = [{"text": f"Error extracting text: {e}", "page": 1}]
    return pages
