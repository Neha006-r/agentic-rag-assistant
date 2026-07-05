"""
Web search tool: uses the free ddgs (DuckDuckGo search) package.
No API key required.
"""

from ddgs import DDGS


def web_search(query: str, max_results: int = 3) -> str:
    """Search the web for current or real-time information and return a short summary."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return "No web results found."

        formatted = []
        for r in results:
            title = r.get("title", "")
            body = r.get("body", "")
            href = r.get("href", "")
            formatted.append(f"{title}: {body} ({href})")

        return "\n".join(formatted)
    except Exception as e:
        return f"Web search failed: {e}"
