"""Add a starting list of skills. Safe to run again: existing skills are left alone.

Usage, from the Backend folder:
    python -m uv run python -m scripts.seed_skills
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.database import get_session_factory
from src.models import Skill, SkillAlias

# Skill name -> other names that mean the same thing.
STARTING_SKILLS: dict[str, list[str]] = {
    "Python": ["Python3", "Python 3"],
    "Java": [],
    "JavaScript": ["JS", "ECMAScript"],
    "TypeScript": ["TS"],
    "C": [],
    "C++": ["CPP"],
    "C#": ["CSharp", "C Sharp"],
    "Go": ["Golang"],
    "R": [],
    "PHP": [],
    "Kotlin": [],
    "Swift": [],
    "SQL": [],
    "MySQL": [],
    "PostgreSQL": ["Postgres"],
    "MongoDB": ["Mongo"],
    "SQLite": [],
    "Redis": [],
    "HTML": ["HTML5"],
    "CSS": ["CSS3"],
    "Tailwind CSS": ["Tailwind", "TailwindCSS"],
    "React": ["ReactJS", "React.js"],
    "Angular": ["AngularJS"],
    "Vue.js": ["Vue", "VueJS"],
    "Next.js": ["NextJS"],
    "Node.js": ["NodeJS", "Node"],
    "Express.js": ["ExpressJS"],
    "Django": [],
    "Flask": [],
    "FastAPI": [],
    "Spring Boot": ["SpringBoot"],
    ".NET": ["DotNet", "ASP.NET"],
    "REST API": ["REST APIs", "RESTful API", "RESTful APIs"],
    "GraphQL": [],
    "Git": [],
    "Docker": [],
    "Kubernetes": ["K8s"],
    "Linux": [],
    "AWS": ["Amazon Web Services"],
    "Azure": ["Microsoft Azure"],
    "Google Cloud": ["GCP", "Google Cloud Platform"],
    "Machine Learning": ["ML"],
    "Pandas": [],
    "NumPy": [],
    "TensorFlow": [],
    "PyTorch": [],
    "Power BI": ["PowerBI"],
    "Excel": ["MS Excel", "Microsoft Excel"],
    "AutoCAD": [],
    "SolidWorks": [],
}


def seed_skills(session: Session) -> int:
    """Return how many skills were added."""
    taken = {name.lower() for name in session.scalars(select(Skill.name))}
    taken |= {alias.lower() for alias in session.scalars(select(SkillAlias.alias))}
    added = 0
    for name, aliases in STARTING_SKILLS.items():
        if name.lower() in taken:
            continue
        skill = Skill(name=name)
        session.add(skill)
        session.flush()
        free = [alias for alias in aliases if alias.lower() not in taken]
        session.add_all(SkillAlias(skill_id=skill.id, alias=alias) for alias in free)
        taken |= {name.lower(), *(alias.lower() for alias in free)}
        added += 1
    session.flush()
    return added


def main() -> None:
    with get_session_factory().begin() as session:
        print(f"Skills added: {seed_skills(session)}")


if __name__ == "__main__":
    main()
