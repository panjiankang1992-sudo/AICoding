"""
LLM File Tagging Service

Provides AI-powered file tagging using LLM vision and text analysis.
"""

from src.services.llm_tagger.service import LLMTaggingService
from src.services.llm_tagger.models import FileType, TagResult, BatchTagResult, LLMConfig

__all__ = ["LLMTaggingService", "FileType", "TagResult", "BatchTagResult", "LLMConfig"]
