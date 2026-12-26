"""Importing this package loads every table, which Alembic and the foreign keys rely on."""

from src.models.achievement_model import Achievement
from src.models.application_model import Application
from src.models.application_skill_model import ApplicationSkill
from src.models.base_model import Base
from src.models.certificate_model import Certificate
from src.models.education_model import Education
from src.models.job_opening_model import JobOpening, OpeningStatus
from src.models.job_skill_model import JobSkill
from src.models.personal_info_model import PersonalInfo
from src.models.question_model import Question
from src.models.question_option_model import QuestionOption
from src.models.quiz_answer_model import QuizAnswer
from src.models.quiz_attempt_model import QuizAttempt, QuizStatus
from src.models.quiz_event_model import QuizEvent, QuizEventType
from src.models.resume_model import Resume, ResumeStatus
from src.models.resume_skill_model import ResumeSkill
from src.models.skill_alias_model import SkillAlias
from src.models.skill_model import Skill
from src.models.user_model import User, UserRole
from src.models.work_experience_model import WorkExperience

__all__ = [
    "Achievement",
    "Application",
    "ApplicationSkill",
    "Base",
    "Certificate",
    "Education",
    "JobOpening",
    "JobSkill",
    "OpeningStatus",
    "PersonalInfo",
    "Question",
    "QuestionOption",
    "QuizAnswer",
    "QuizAttempt",
    "QuizEvent",
    "QuizEventType",
    "QuizStatus",
    "Resume",
    "ResumeSkill",
    "ResumeStatus",
    "Skill",
    "SkillAlias",
    "User",
    "UserRole",
    "WorkExperience",
]
