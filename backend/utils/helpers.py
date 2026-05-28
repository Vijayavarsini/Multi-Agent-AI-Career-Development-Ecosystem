"""
Utility helpers
"""
import re
from typing import List


def clean_skills_list(skills: List[str]) -> List[str]:
    """Remove duplicates and normalize skills list"""
    seen = set()
    cleaned = []
    for skill in skills:
        normalized = skill.strip().title()
        if normalized and normalized.lower() not in seen:
            seen.add(normalized.lower())
            cleaned.append(normalized)
    return cleaned


def truncate_text(text: str, max_chars: int = 3000) -> str:
    """Truncate text to max characters"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "..."


def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from filename"""
    return re.sub(r'[^\w\-_\. ]', '_', filename)
