"""Section-aware chunking of the markdown policy documents.

Each '###' subsection becomes one chunk. The chunk keeps its document title and
parent '##' section so the agent can cite it as  [file.md §2.1].
"""
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Chunk:
    chunk_id: str        # e.g. academic_regulations.md§2.1
    citation: str        # e.g. [academic_regulations.md §2.1]
    source: str          # file name
    doc_title: str
    section: str         # e.g. "2. Attendance"
    subsection: str      # e.g. "2.1 Minimum attendance requirement"
    text: str            # body text of the subsection

    def embedding_text(self) -> str:
        return f"{self.doc_title} > {self.section} > {self.subsection}\n{self.text}"


_NUM = re.compile(r"^(\d+(?:\.\d+)*)\s*\.?\s*(.*)$")


def chunk_markdown(path: Path) -> list[Chunk]:
    doc_title, section, subsection = path.stem, "", ""
    body: list[str] = []
    chunks: list[Chunk] = []

    def flush():
        text = " ".join(line.strip() for line in body if line.strip())
        if text and subsection:
            m = _NUM.match(subsection)
            number = m.group(1) if m else subsection
            chunks.append(Chunk(
                chunk_id=f"{path.name}§{number}",
                citation=f"[{path.name} §{number}]",
                source=path.name,
                doc_title=doc_title,
                section=section,
                subsection=subsection,
                text=text,
            ))
        body.clear()

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            flush()
            subsection = line[4:].strip()
        elif line.startswith("## "):
            flush()
            section, subsection = line[3:].strip(), ""
        elif line.startswith("# "):
            doc_title = line[2:].strip()
        else:
            body.append(line)
    flush()
    return chunks


def load_all_chunks(docs_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        chunks.extend(chunk_markdown(path))
    return chunks
