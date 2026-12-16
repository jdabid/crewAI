"""Regression tests for HTTP error handling in scrape tools."""

from __future__ import annotations

from unittest.mock import patch

from crewai_tools.tools.scrape_element_from_website.scrape_element_from_website import (
    ScrapeElementFromWebsiteTool,
)
from crewai_tools.tools.scrape_website_tool.scrape_website_tool import ScrapeWebsiteTool
import pytest
import requests


def _make_response(
    status_code: int,
    body: bytes,
    reason: str,
    url: str = "https://example.com/page",
) -> requests.Response:
    """Build a real ``requests.Response`` for HTTP status handling tests."""
    response = requests.Response()
    response.status_code = status_code
    response.reason = reason
    response.url = url
    response._content = body
    response.headers["Content-Type"] = "text/html; charset=utf-8"
    return response


@pytest.mark.parametrize(
    ("status_code", "reason"),
    [(404, "Not Found"), (500, "Internal Server Error")],
)
def test_scrape_website_tool_raises_on_http_error(
    status_code: int, reason: str
) -> None:
    """ScrapeWebsiteTool must raise HTTPError instead of returning an error page."""
    error_response = _make_response(
        status_code,
        f"<html><body><h1>{status_code} {reason}</h1></body></html>".encode(),
        reason,
    )
    tool = ScrapeWebsiteTool()

    with (
        patch(
            "crewai_tools.tools.scrape_website_tool.scrape_website_tool.safe_get",
            return_value=error_response,
        ),
        pytest.raises(requests.HTTPError),
    ):
        tool._run(website_url="https://example.com/page")


def test_scrape_website_tool_returns_text_on_success() -> None:
    """ScrapeWebsiteTool continues to extract visible text on HTTP 200 responses."""
    ok_response = _make_response(
        200,
        b"<html><body><h1>Welcome</h1><p>Real content</p></body></html>",
        "OK",
    )
    tool = ScrapeWebsiteTool()

    with patch(
        "crewai_tools.tools.scrape_website_tool.scrape_website_tool.safe_get",
        return_value=ok_response,
    ):
        result = tool._run(website_url="https://example.com/page")

    assert "Welcome" in result
    assert "Real content" in result


@pytest.mark.parametrize(
    ("status_code", "reason"),
    [(404, "Not Found"), (500, "Internal Server Error")],
)
def test_scrape_element_from_website_tool_raises_on_http_error(
    status_code: int, reason: str
) -> None:
    """ScrapeElementFromWebsiteTool must raise HTTPError instead of scraping error pages."""
    error_response = _make_response(
        status_code,
        f"<html><body><h1>{status_code} {reason}</h1></body></html>".encode(),
        reason,
    )
    tool = ScrapeElementFromWebsiteTool()

    with (
        patch(
            "crewai_tools.tools.scrape_element_from_website.scrape_element_from_website.safe_get",
            return_value=error_response,
        ),
        pytest.raises(requests.HTTPError),
    ):
        tool._run(website_url="https://example.com/page", css_element="h1")


def test_scrape_element_from_website_tool_returns_element_text_on_success() -> None:
    """ScrapeElementFromWebsiteTool continues to extract matching elements on HTTP 200."""
    ok_response = _make_response(
        200,
        b"<html><body><h1>Title</h1><p>Body</p></body></html>",
        "OK",
    )
    tool = ScrapeElementFromWebsiteTool()

    with patch(
        "crewai_tools.tools.scrape_element_from_website.scrape_element_from_website.safe_get",
        return_value=ok_response,
    ):
        result = tool._run(website_url="https://example.com/page", css_element="h1")

    assert result == "Title"
