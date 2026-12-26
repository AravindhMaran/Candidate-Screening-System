"""Create the Word resume template that candidates download.

Usage, from the Backend folder:
    python -m uv run python -m scripts.make_template
"""

from pathlib import Path

from docx import Document
from docx.document import Document as WordDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from src.config.settings import BASE_DIR
from src.utils import resume_format as sample

TEMPLATE_PATH = BASE_DIR.parent / "Frontend" / "public" / "resume_template.docx"
SAMPLE_SECTIONS = {
    "work_experience": [sample.SAMPLE_JOB, *(f"- {text}" for text in sample.SAMPLE_JOB_DETAILS)],
    "education": [sample.SAMPLE_EDUCATION],
    "skills": [sample.SAMPLE_SKILLS],
    "certificates": [sample.SAMPLE_CERTIFICATE],
    "achievements": [f"- {sample.SAMPLE_ACHIEVEMENT}"],
}


def build_resume(name: str, contact: str, sections: dict[str, list[str]]) -> WordDocument:
    """A Word resume in our format. Lines that start with "- " become bullets."""
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2)
    page.top_margin = page.bottom_margin = Cm(1.8)
    normal = document.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(11)
    normal.paragraph_format.space_after = Pt(4)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(name)
    run.bold, run.font.size = True, Pt(20)
    document.add_paragraph(contact).alignment = WD_ALIGN_PARAGRAPH.CENTER

    for section, lines in sections.items():
        _add_heading(document, sample.HEADINGS[section].upper())
        for line in lines:
            if line.startswith("- "):
                document.add_paragraph(line[2:], style="List Bullet")
            else:
                paragraph = document.add_paragraph()
                paragraph.add_run(line).bold = section == "work_experience"
    return document


def _add_heading(document: WordDocument, text: str) -> None:
    heading = document.add_paragraph()
    heading.paragraph_format.space_before = Pt(12)
    heading.paragraph_format.keep_with_next = True
    run = heading.add_run(text)
    run.bold, run.font.size, run.font.color.rgb = True, Pt(12), RGBColor(0x1D, 0x63, 0xB8)
    borders, line = OxmlElement("w:pBdr"), OxmlElement("w:bottom")
    for name, value in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", "1D63B8")):
        line.set(qn(f"w:{name}"), value)
    borders.append(line)
    heading._p.get_or_add_pPr().insert_element_before(
        borders, "w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr"
    )


def main(path: Path = TEMPLATE_PATH) -> None:
    path.parent.mkdir(exist_ok=True)
    build_resume(sample.SAMPLE_NAME, sample.SAMPLE_CONTACT, SAMPLE_SECTIONS).save(path)
    print(f"Template saved: {path}")


if __name__ == "__main__":
    main()
