# GNews MCP Server

An MCP server that exposes GNews search and top-headlines endpoints as tools.
It uses the Python MCP SDK's `FastMCP` interface and communicates with GNews
through its v4 API.

## Setup

1. Get an API key from [GNews](https://gnews.io/).
2. Set it in the environment:

   ```powershell
   $env:GNEWS_API_KEY = "your-api-key"
   ```

3. Install dependencies and start the server over stdio:

   ```powershell
   uv sync --no-editable
   uv run --no-sync gnews-server
   ```

The MCP host must launch the command in this project directory and provide
`GNEWS_API_KEY` in the server process environment.
The non-editable install supports Windows workspaces under paths containing
non-ASCII characters; rerun `uv sync --no-editable` after changing the source.

## Tools

### `search_news`

Searches articles by query. Supports language, country, result count, fields,
date range, sort order, pagination, and content truncation. API `from`, `to`,
`sortby`, and `in` parameters are exposed as `from_date`, `to_date`, `sort_by`,
and `search_in`.

### `get_top_headlines`

Returns top headlines, optionally filtered by category, language, country,
query, and date range. Also supports result count, pagination, and content
truncation.

Both tools return the GNews API response, including article data and the
`totalArticles` count. GNews API errors are returned as tool errors.

See the [Search endpoint](https://docs.gnews.io/endpoints/search-endpoint) and
[Top headlines endpoint](https://docs.gnews.io/endpoints/top-headlines-endpoint)
for parameter details and plan limits.