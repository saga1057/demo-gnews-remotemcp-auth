import os
import unittest
from unittest.mock import AsyncMock, patch

from gnews_server import server


class FakeResponse:
    def __init__(
        self,
        body: object,
        *,
        status_code: int = 200,
        reason_phrase: str = "OK",
    ) -> None:
        self.body = body
        self.status_code = status_code
        self.reason_phrase = reason_phrase
        self.is_error = status_code >= 400

    def json(self) -> object:
        return self.body


class FakeAsyncClient:
    def __init__(self, response: FakeResponse, calls: list[dict[str, object]]) -> None:
        self.response = response
        self.calls = calls

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, *_args: object) -> None:
        del _args
        return None

    async def get(
        self,
        url: str,
        *,
        params: dict[str, str | int],
    ) -> FakeResponse:
        self.calls.append({"url": url, "params": params})
        return self.response


class GNewsRequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_fastmcp_exposes_search_and_headlines_tools(self) -> None:
        tools = await server.mcp.list_tools()

        self.assertEqual(
            {tool.name for tool in tools},
            {"search_news", "get_top_headlines"},
        )

    async def test_request_sends_key_and_omits_unset_parameters(self) -> None:
        calls: list[dict[str, object]] = []
        response_body = {"totalArticles": 1, "articles": []}

        def client_factory(*, timeout: float) -> FakeAsyncClient:
            self.assertEqual(timeout, server.REQUEST_TIMEOUT_SECONDS)
            return FakeAsyncClient(FakeResponse(response_body), calls)

        with (
            patch.dict(os.environ, {"GNEWS_API_KEY": "test-key"}),
            patch.object(server.httpx, "AsyncClient", side_effect=client_factory),
        ):
            result = await server._request("search", {"q": "AI", "lang": None})

        self.assertEqual(result, response_body)
        self.assertEqual(calls[0]["url"], f"{server.GNEWS_API_BASE_URL}/search")
        self.assertEqual(calls[0]["params"], {"q": "AI", "apikey": "test-key"})

    async def test_api_error_is_reported_without_exposing_api_key(self) -> None:
        calls: list[dict[str, object]] = []
        response = FakeResponse(
            {"errors": "Invalid key: test-key"},
            status_code=401,
            reason_phrase="Unauthorized",
        )

        def client_factory(*, timeout: float) -> FakeAsyncClient:
            del timeout
            return FakeAsyncClient(response, calls)

        with (
            patch.dict(os.environ, {"GNEWS_API_KEY": "test-key"}),
            patch.object(
                server.httpx,
                "AsyncClient",
                side_effect=client_factory,
            ),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                r"HTTP 401: Invalid key: \[redacted\]",
            ):
                await server._request("search", {"q": "AI"})

    async def test_missing_api_key_fails_before_request(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "GNEWS_API_KEY is not set"):
                await server._request("search", {"q": "AI"})

    def test_pagination_validation_rejects_out_of_range_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_results"):
            server._validate_pagination(101, None)
        with self.assertRaisesRegex(ValueError, "page"):
            server._validate_pagination(10, 0)

    async def test_tools_map_parameters_to_gnews_endpoints(self) -> None:
        with patch.object(server, "_request", new_callable=AsyncMock) as request:
            await server.search_news(
                "AI",
                language="en",
                search_in="title",
                from_date="2026-01-01T00:00:00Z",
                sort_by="relevance",
            )
            request.assert_awaited_once_with(
                "search",
                {
                    "q": "AI",
                    "lang": "en",
                    "country": None,
                    "max": 10,
                    "in": "title",
                    "nullable": None,
                    "from": "2026-01-01T00:00:00Z",
                    "to": None,
                    "sortby": "relevance",
                    "page": None,
                    "truncate": None,
                },
            )

            request.reset_mock()
            await server.get_top_headlines(
                category="business",
                query="economy",
                page=2,
            )
            request.assert_awaited_once_with(
                "top-headlines",
                {
                    "category": "business",
                    "lang": None,
                    "country": None,
                    "max": 10,
                    "nullable": None,
                    "from": None,
                    "to": None,
                    "q": "economy",
                    "page": 2,
                    "truncate": None,
                },
            )


if __name__ == "__main__":
    unittest.main()
