"""Interview Agent skills -- each skill encapsulates one preparation mode."""

from agent.skills.mock_interview import MockInterviewSkill
from agent.skills.question_gen import QuestionGenerator
from agent.skills.answer_coach import AnswerCoach
from agent.skills.company_research import CompanyResearcher
from agent.skills.salary_prep import SalaryPrepSkill

__all__ = [
    "MockInterviewSkill",
    "QuestionGenerator",
    "AnswerCoach",
    "CompanyResearcher",
    "SalaryPrepSkill",
]
