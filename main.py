import os
from pathlib import Path
import httpx
from typing import Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field, conint, constr

# Initialize FastMCP server
mcp = FastMCP("news-mcp-server")


def load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        if line.startswith("export "):
            line = line[len("export "):]

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()

# Get API key from environment
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")
BASE_URL = "https://gnews.io/api/v4"


class SearchNewsRequest(BaseModel):
    q: constr(min_length=1, max_length=200)
    lang: constr(min_length=2, max_length=2) | None = None
    country: constr(min_length=2, max_length=2) | None = None
    max: conint(ge=1, le=100) = 10
    in_: str | None = Field(default=None, alias="in")
    nullable: str | None = None
    from_: str | None = Field(default=None, alias="from")
    to: str | None = None
    sortby: Literal["publishedAt", "relevance"] = "publishedAt"
    page: conint(ge=1) = 1
    truncate: Literal["content"] | None = None

    model_config = ConfigDict(populate_by_name=True)


class TopHeadlinesRequest(BaseModel):
    category: Literal[
        "general",
        "world",
        "nation",
        "business",
        "technology",
        "entertainment",
        "sports",
        "science",
        "health",
    ] = "general"
    lang: constr(min_length=2, max_length=2) | None = None
    country: constr(min_length=2, max_length=2) | None = None
    q: constr(max_length=200) | None = None
    max: conint(ge=1, le=100) = 10
    nullable: str | None = None
    from_: str | None = Field(default=None, alias="from")
    to: str | None = None
    page: conint(ge=1) = 1
    truncate: Literal["content"] | None = None

    model_config = ConfigDict(populate_by_name=True)


@mcp.tool()
def search_news(
    q: str,
    lang: str | None = None,
    country: str | None = None,
    max: int = 10,
    in_: str | None = None,
    nullable: str | None = None,
    from_: str | None = None,
    to: str | None = None,
    sortby: str = "publishedAt",
    page: int = 1,
    truncate: str | None = None,
) -> dict:
    """
    Search for news articles using keywords and filters.
    
    Args:
        q: Search keywords (required). Supports logical operators (AND, OR, NOT) and phrases in quotes.
        lang: 2-letter language code (e.g., 'en', 'fr', 'de')
        country: 2-letter country code (e.g., 'us', 'gb', 'in')
        max: Number of articles to return (1-100, default 10)
        in_: Search in specific attributes: 'title', 'description', 'content' (comma-separated)
        nullable: Attributes allowed to be null: 'description', 'content', 'image' (comma-separated)
        from_: Filter articles from this date (ISO 8601 format)
        to: Filter articles until this date (ISO 8601 format)
        sortby: Sort by 'publishedAt' or 'relevance' (default: 'publishedAt')
        page: Page number for pagination (default: 1)
        truncate: Set to 'content' to truncate content attribute
    
    Returns:
        dict: API response with articles and metadata
    """
    if not GNEWS_API_KEY:
        raise ValueError("GNEWS_API_KEY environment variable is not set")

    request = SearchNewsRequest(
        q=q,
        lang=lang,
        country=country,
        max=max,
        in_=in_,
        nullable=nullable,
        from_=from_,
        to=to,
        sortby=sortby,
        page=page,
        truncate=truncate,
    )

    params = request.model_dump(by_alias=True, exclude_none=True)
    params["apikey"] = GNEWS_API_KEY

    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/search", params=params)
        response.raise_for_status()
        return response.json()


@mcp.tool()
def top_headlines(
    category: str = "general",
    lang: str | None = None,
    country: str | None = None,
    q: str | None = None,
    max: int = 10,
    nullable: str | None = None,
    from_: str | None = None,
    to: str | None = None,
    page: int = 1,
    truncate: str | None = None,
) -> dict:
    """
    Get current trending/top headline articles by category.
    
    Args:
        category: News category - 'general' (default), 'world', 'nation', 'business', 'technology', 
                  'entertainment', 'sports', 'science', 'health'
        lang: 2-letter language code (e.g., 'en', 'fr', 'de')
        country: 2-letter country code (e.g., 'us', 'gb', 'in')
        q: Optional search keywords to filter top headlines
        max: Number of articles to return (1-100, default 10)
        nullable: Attributes allowed to be null: 'description', 'content', 'image' (comma-separated)
        from_: Filter articles from this date (ISO 8601 format)
        to: Filter articles until this date (ISO 8601 format)
        page: Page number for pagination (default: 1)
        truncate: Set to 'content' to truncate content attribute
    
    Returns:
        dict: API response with top headline articles and metadata
    """
    if not GNEWS_API_KEY:
        raise ValueError("GNEWS_API_KEY environment variable is not set")

    request = TopHeadlinesRequest(
        category=category,
        lang=lang,
        country=country,
        q=q,
        max=max,
        nullable=nullable,
        from_=from_,
        to=to,
        page=page,
        truncate=truncate,
    )

    params = request.model_dump(by_alias=True, exclude_none=True)
    params["apikey"] = GNEWS_API_KEY

    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/top-headlines", params=params)
        response.raise_for_status()
        return response.json()


def main():
    """Start the MCP server."""
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
