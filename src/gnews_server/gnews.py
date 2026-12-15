import os
from typing import Literal
from venv import logger
from mcp.server.transport_security import TransportSecuritySettings

import httpx
from mcp.server.fastmcp import FastMCP

GNEWS_API_BASE_URL = "https://gnews.io/api/v4"
REQUEST_TIMEOUT_SECONDS = 30.0

#Adapted from https://mcpplaygroundonline.com/blog/mcp-localhost-cors-connection-refused#host
mcp = FastMCP(
    "GNews",
    transport_security=TransportSecuritySettings(
        allowed_hosts=["demo-gnews-remotemcp-auth-enn2.onrender.com"],
    ),
)

def get_api_key() -> str:
    """Get the GNews API key from the environment variable GNEWS_API_KEY."""
    api_key = os.getenv("GNEWS_API_KEY")
    if not api_key:
        raise ValueError(
            "GNEWS_API_KEY environment variable is required."
            "Get your free API key at https://gnews.io/ and set it in your environment.",
        )
    return api_key


def _validate_pagination(max_results: int, page: int | None) -> None:
    if not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100.")
    if page is not None and page < 1:
        raise ValueError("page must be at least 1.")


def _error_detail(response: httpx.Response, api_key: str) -> str:
    try:
        body = response.json()
    except ValueError:
        body = None

    detail: object = response.reason_phrase
    if isinstance(body, dict):
        detail = body.get("errors", body.get("message", response.reason_phrase))

    if isinstance(detail, list):
        message = "; ".join(str(item) for item in detail)
    elif isinstance(detail, str):
        message = detail
    else:
        message = str(detail)
    return message.replace(api_key, "[redacted]")


async def _request(
    endpoint: str,
    params: dict[str, str | int | None],
) -> dict[str, object]:
    api_key = get_api_key()

    request_params: dict[str, str | int] = {
        key: value for key, value in params.items() if value is not None
    }
    request_params["apikey"] = api_key

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.get(
                f"{GNEWS_API_BASE_URL}/{endpoint}",
                params=request_params,
            )
    except httpx.RequestError as exc:
        raise RuntimeError("Unable to connect to the GNews API.") from exc

    if response.is_error:
        detail = _error_detail(response, api_key)
        raise RuntimeError(f"GNews API returned HTTP {response.status_code}: {detail}")

    try:
        body = response.json()
    except ValueError as exc:
        raise RuntimeError("GNews API returned invalid JSON.") from exc

    if not isinstance(body, dict):
        raise RuntimeError("GNews API returned an unexpected response.")
    return body


@mcp.tool()
async def search_news(
    query: str,
    language: str | None = None,
    country: str | None = None,
    max_results: int = 10,
    search_in: str | None = None,
    nullable: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    sort_by: Literal["publishedAt", "relevance"] | None = None,
    page: int | None = None,
    truncate: Literal["content"] | None = None,
) -> dict[str, object]:
    """Search GNews articles by query and optional filters."""
    if not query.strip():
        raise ValueError("query must not be empty.")
    if len(query) > 200:
        raise ValueError("query must be at most 200 characters.")
    _validate_pagination(max_results, page)

    return await _request(
        "search",
        {
            "q": query,
            "lang": language,
            "country": country,
            "max": max_results,
            "in": search_in,
            "nullable": nullable,
            "from": from_date,
            "to": to_date,
            "sortby": sort_by,
            "page": page,
            "truncate": truncate,
        },
    )


@mcp.tool()
async def get_top_headlines(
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
    ]= "general",
    language: str | None = None,
    country: str | None = None,
    max_results: int = 10,
    nullable: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    query: str | None = None,
    page: int | None = None,
    truncate: Literal["content"] | None = None,
) -> dict[str, object]:
    """Get top GNews headlines with optional filters."""
    if query is not None and len(query) > 200:
        raise ValueError("query must be at most 200 characters.")
    _validate_pagination(max_results, page)

    return await _request(
        "top-headlines",
        {
            "category": category,
            "lang": language,
            "country": country,
            "max": max_results,
            "nullable": nullable,
            "from": from_date,
            "to": to_date,
            "q": query,
            "page": page,
            "truncate": truncate,
        },
    )
