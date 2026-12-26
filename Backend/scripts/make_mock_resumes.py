"""Create test PDFs with made-up people, to try the upload and for the automatic tests.

Usage, from the Backend folder:
    python -m uv run python -m scripts.make_mock_resumes
"""

from io import BytesIO
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate

from scripts.make_template import SAMPLE_SECTIONS
from src.config.settings import BASE_DIR
from src.utils.resume_format import HEADINGS, SAMPLE_CONTACT, SAMPLE_NAME

MOCK_FOLDER = BASE_DIR.parent / "misc" / "sample_resumes"

ASHA = "Email: asha.verma@example.com  |  Phone: +91 98400 12345  |  LinkedIn: linkedin.com/in/asha"
WEB_DEVELOPER = {
    "work_experience": [
        "Frontend Developer | Bluepeak Software | Jan 2023 - Present",
        "- Built the customer dashboard in React and TypeScript, used by 4,000 people every day "
        "across desktop and mobile browsers",
        "- Cut the page load time from 4 seconds to 1.5 seconds",
        "Junior Developer | Orchid Labs | Jun 2021 - Dec 2022",
        "- Maintained REST APIs in Python",
    ],
    "education": ["B.Tech Computer Science | Anna University | 2017 - 2021 | 8.2 CGPA"],
    "skills": ["JavaScript, TypeScript, React, HTML, CSS, Python, SQL, Git"],
    "certificates": ["Meta Front-End Developer | Coursera | 2022"],
    "achievements": ["- Won the 2020 college hackathon", "- Employee of the quarter, 2023"],
}


def build_pdf(name: str, contact: str, sections: dict[str, list[str]], **options) -> bytes:
    """A resume in our format. The keys of `sections` are section names or any other heading."""
    style = ParagraphStyle("line", fontName="Helvetica", fontSize=10.5, leading=15)
    bullet = ParagraphStyle("bullet", style, leftIndent=14, bulletIndent=4)
    heading = ParagraphStyle("heading", style, fontName="Helvetica-Bold", spaceBefore=10)
    parts = [Paragraph(escape(name), heading), Paragraph(escape(contact), style)]
    for section, lines in sections.items():
        parts.append(Paragraph(escape(HEADINGS.get(section, section)).upper(), heading))
        for line in lines:
            if line.startswith("- "):
                parts.append(Paragraph(escape(line[2:]), bullet, bulletText="•"))
            else:
                parts.append(Paragraph(escape(line), style))
    file = BytesIO()
    SimpleDocTemplate(file, pagesize=A4, title="Resume", **options).build(parts)
    return file.getvalue()


def _scanned() -> bytes:
    picture = Image.new("RGB", (1240, 1754), "white")
    ImageDraw.Draw(picture).text((100, 100), "ASHA VERMA\nWORK EXPERIENCE\nEDUCATION", "black")
    file = BytesIO()
    canvas = Canvas(file, pagesize=A4)
    canvas.drawImage(ImageReader(picture), 0, 0, *A4)
    canvas.save()
    return file.getvalue()


def _invoice() -> bytes:
    lines = ["Website design | 1 | 45,000", "Hosting for one year | 1 | 6,000", "Total: 51,000"]
    contact = "Bill to: Orchid Labs, Chennai. Email: billing@example.com. Phone: 044 2345 6789"
    return build_pdf("INVOICE 1043", contact, {"Items": lines, "Payment terms": ["30 days"]})


def make_mock_resumes() -> dict[str, bytes]:
    """File name -> content."""
    good = build_pdf("ASHA VERMA", ASHA, WEB_DEVELOPER)
    without_education = {k: v for k, v in WEB_DEVELOPER.items() if k != "education"}
    skills_heading = {
        ("Skills" if key == "skills" else key): value for key, value in WEB_DEVELOPER.items()
    }
    return {
        "good_match.pdf": good,
        "missing_a_required_skill.pdf": build_pdf(
            "RAVI KUMAR",
            "Email: ravi.kumar@example.com | Phone: 98400 54321",
            {
                "work_experience": [
                    "Backend Developer | Orchid Labs | Mar 2022 - Present",
                    "- Built payment services in Java",
                ],
                "education": ["B.Sc Computer Science | Loyola College | 2018 - 2021 | 79%"],
                "skills": ["Java, SQL, HTML, CSS, Git"],
                "certificates": [],
                "achievements": [],
            },
        ),
        "mechanical_background.pdf": build_pdf(
            "MEENA SUNDAR",
            "Email: meena.s@example.com | Phone: +91-98400-67890",
            {
                "work_experience": [
                    "Design Engineer | Vega Motors | 2020 - 2023",
                    "- Designed gearbox parts and checked drawings",
                ],
                "education": ["B.E Mechanical Engineering | PSG College | 2016 - 2020 | 7.9 CGPA"],
                "skills": ["AutoCAD, SolidWorks, GD&T"],
                "certificates": ["CSWA | Dassault Systemes | 2021"],
                "achievements": ["- Best final year project"],
            },
        ),
        "fresher.pdf": build_pdf(
            "KAVIN RAJ",
            "Email: kavin@example.com | Phone: 9840011223",
            {
                "work_experience": [],
                "education": ["BCA | Madras Christian College | 2021 - 2024 | 8.0 CGPA"],
                "skills": ["React, JavaScript, HTML, CSS"],
                "certificates": [],
                "achievements": [],
            },
        ),
        "skills_heading.pdf": build_pdf("ASHA VERMA", ASHA, skills_heading),
        "missing_education_heading.pdf": build_pdf("ASHA VERMA", ASHA, without_education),
        "headings_only.pdf": build_pdf(
            "ASHA VERMA", "Please see my attached cover letter", dict.fromkeys(HEADINGS, [])
        ),
        "sample_text_left_in.pdf": build_pdf(SAMPLE_NAME, SAMPLE_CONTACT, SAMPLE_SECTIONS),
        "invoice.pdf": _invoice(),
        "scanned.pdf": _scanned(),
        "password_protected.pdf": build_pdf("ASHA VERMA", ASHA, WEB_DEVELOPER, encrypt="secret"),
        "damaged.pdf": good[: len(good) // 3],
        "renamed_text_file.pdf": b"ASHA VERMA\nThis is a text file with a new name.\n",
    }


def main() -> None:
    MOCK_FOLDER.mkdir(parents=True, exist_ok=True)
    for name, content in make_mock_resumes().items():
        (MOCK_FOLDER / name).write_bytes(content)
        print(f"Saved {name}")


if __name__ == "__main__":
    main()
