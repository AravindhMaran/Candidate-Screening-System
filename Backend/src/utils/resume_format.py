"""Our sample resume format. The Word template and the parser both use this file, so they agree."""

import re

BAR = "|"

# Section -> its heading in the template.
HEADINGS = {
    "work_experience": "Work Experience",
    "education": "Education",
    "skills": "Technical Skills",
    "certificates": "Certificates",
    "achievements": "Achievements and Awards",
}

# Other headings that mean the same thing. All lower case, with "and" instead of "&".
OTHER_HEADINGS = {
    "work_experience": (
        "experience",
        "professional experience",
        "employment history",
        "work history",
    ),
    "education": (
        "educational qualification",
        "educational qualifications",
        "academic qualification",
        "academic qualifications",
        "academic background",
    ),
    "skills": ("skills", "technical skill", "key skills", "skill set"),
    "certificates": (
        "certificate",
        "certification",
        "certifications",
        "courses and certifications",
        "certifications and courses",
    ),
    "achievements": (
        "achievements",
        "awards",
        "awards and achievements",
        "honors and awards",
        "honours and awards",
    ),
}

# Common extra headings. Their text is kept, but it must not be read as part of our sections.
UNUSED_HEADINGS = (
    "career objective",
    "objective",
    "summary",
    "profile",
    "professional summary",
    "projects",
    "academic projects",
    "personal projects",
    "internships",
    "languages",
    "languages known",
    "hobbies",
    "interests",
    "hobbies and interests",
    "personal details",
    "personal information",
    "references",
    "declaration",
    "volunteering",
    "publications",
    "soft skills",
    "strengths",
    "extracurricular activities",
)

# What the template shows in place of real details. A resume that still has any is refused.
SAMPLE_NAME = "Your Full Name"
SAMPLE_CONTACT = (
    "Email: your.email@example.com  |  Phone: +91 00000 00000  |  "
    "LinkedIn: linkedin.com/in/your-profile"
)
SAMPLE_JOB = "Job Title | Company Name | Jan 2023 - Present"
SAMPLE_JOB_DETAILS = ("Describe what you did here", "Describe a result you are proud of")
SAMPLE_EDUCATION = "Degree Name | College Name | 2019 - 2023 | 8.2 CGPA"
SAMPLE_SKILLS = "Skill One, Skill Two, Skill Three"
SAMPLE_CERTIFICATE = "Certificate Name | Issuer Name | 2024"
SAMPLE_ACHIEVEMENT = "Describe an achievement or award here"

SAMPLE_TEXTS = (
    SAMPLE_NAME,
    "your.email@example.com",
    "+91 00000 00000",
    "linkedin.com/in/your-profile",
    "Job Title | Company Name",
    *SAMPLE_JOB_DETAILS,
    "Degree Name | College Name",
    "Skill One",
    "Skill Two",
    "Skill Three",
    "Certificate Name | Issuer Name",
    SAMPLE_ACHIEVEMENT,
)


def heading_key(line: str) -> str:
    """The same key for "TECHNICAL SKILLS:", "Technical Skills" and "technical  skills"."""
    return re.sub(r"\s+", " ", line.lower().replace("&", " and ")).strip(" :-_.")


SECTION_BY_HEADING: dict[str, str | None] = {
    **{heading_key(heading): section for section, heading in HEADINGS.items()},
    **{name: section for section, names in OTHER_HEADINGS.items() for name in names},
    **dict.fromkeys(UNUSED_HEADINGS),
}
