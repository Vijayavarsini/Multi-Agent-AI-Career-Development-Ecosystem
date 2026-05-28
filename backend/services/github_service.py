"""
GitHub API service - fetch user repos and languages
"""
import logging
from typing import Dict, List, Optional

import httpx
from core.config import settings

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


async def fetch_github_profile(username: str) -> Dict:
    """Fetch user profile, repos, and language stats from GitHub"""
    headers = {"Accept": "application/vnd.github.v3+json"}
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"token {settings.GITHUB_TOKEN}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            # Get user profile
            profile_resp = await client.get(f"{GITHUB_API}/users/{username}", headers=headers)
            if profile_resp.status_code != 200:
                logger.warning(f"GitHub user not found: {username}")
                return {"error": f"GitHub user '{username}' not found", "repos": [], "languages": {}}

            profile = profile_resp.json()

            # Get repos (up to 100)
            repos_resp = await client.get(
                f"{GITHUB_API}/users/{username}/repos",
                headers=headers,
                params={"per_page": 100, "sort": "updated"},
            )
            repos = repos_resp.json() if repos_resp.status_code == 200 else []

            # Aggregate languages across repos
            language_counts: Dict[str, int] = {}
            simplified_repos = []
            for repo in repos[:30]:  # limit to 30 repos
                if isinstance(repo, dict) and not repo.get("fork"):
                    lang = repo.get("language")
                    if lang:
                        language_counts[lang] = language_counts.get(lang, 0) + 1
                    simplified_repos.append({
                        "name": repo.get("name", ""),
                        "description": repo.get("description", "") or "",
                        "language": lang or "Unknown",
                        "stars": repo.get("stargazers_count", 0),
                        "url": repo.get("html_url", ""),
                        "topics": repo.get("topics", []),
                    })

            return {
                "username": username,
                "name": profile.get("name", username),
                "bio": profile.get("bio", ""),
                "public_repos": profile.get("public_repos", 0),
                "followers": profile.get("followers", 0),
                "repos": simplified_repos,
                "languages": language_counts,
                "avatar_url": profile.get("avatar_url", ""),
                "html_url": profile.get("html_url", ""),
            }
        except httpx.TimeoutException:
            logger.error("GitHub API timeout")
            return {"error": "GitHub API timeout", "repos": [], "languages": {}}
        except Exception as e:
            logger.error(f"GitHub fetch failed: {e}")
            return {"error": str(e), "repos": [], "languages": {}}
