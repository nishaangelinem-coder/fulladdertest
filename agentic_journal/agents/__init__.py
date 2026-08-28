"""The agent roster."""

from .base import Agent, HOUSE_RULES
from .planning import IdeaAnalyst, Methodologist, Outliner
from .literature_agent import LiteratureScout, CitationBinder
from .analysis import DataInterpreter, FigurePlanner
from .writing import SectionWriter, AbstractWriter, Polisher
from .review import ReviewerPanel, Reviser, IntegrityAuditor, SubmissionPackager

__all__ = [
    "Agent", "HOUSE_RULES",
    "IdeaAnalyst", "Methodologist", "Outliner",
    "LiteratureScout", "CitationBinder",
    "DataInterpreter", "FigurePlanner",
    "SectionWriter", "AbstractWriter", "Polisher",
    "ReviewerPanel", "Reviser", "IntegrityAuditor", "SubmissionPackager",
]
