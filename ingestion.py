import docx
from models import RawLine


class DocxIngester:
    def ingest(self, path: str) -> list[RawLine]:
        doc = docx.Document(path)
        lines = []
        for para in doc.paragraphs:
            if not para.text.strip() or para.style.name.startswith("Heading"):
                continue
            indent = para.paragraph_format.left_indent or 0
            lines.append(RawLine(
                text=para.text.strip(),
                style=para.style.name,
                indent_level=int(indent),
            ))
        return lines
