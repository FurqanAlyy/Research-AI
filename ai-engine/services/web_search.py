from ddgs import DDGS
from config import MAX_WEB_RESULTS


def web_search(query: str, max_results: int = MAX_WEB_RESULTS) -> list[dict]:
    try:
        ddgs = DDGS()
        raw = ddgs.text(query, max_results=max_results, region="wt-wt")
        results = list(raw) if raw else []
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
            }
            for r in results
        ]
    except Exception as e:
        return [{"title": "Search unavailable", "url": "", "snippet": str(e)}]
