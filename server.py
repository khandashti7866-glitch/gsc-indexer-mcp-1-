"""
Minimal remote MCP server for Google Search Console indexing.

Exposes 3 tools to Claude:
  - list_sitemaps(site_url): lists sitemaps submitted for a property
  - get_sitemap_urls(sitemap_url): downloads & parses a sitemap.xml, returns the URL list
  - request_indexing(urls): submits one or more URLs to Google's Indexing API

Auth: a single Google Cloud service account, provided as a full JSON string
in the GOOGLE_SERVICE_ACCOUNT_JSON environment variable. That service account
must be added as an Owner on the Search Console property (Settings > Users
and permissions > Add user) for both the Search Console API and Indexing API
calls to succeed.
"""

import os
import json
import xml.etree.ElementTree as ET

import requests
from google.oauth2 import service_account
from googleapiclient.discovery import build
from mcp.server.fastmcp import FastMCP

SCOPES_SEARCH_CONSOLE = ["https://www.googleapis.com/auth/webmasters.readonly"]
SCOPES_INDEXING = ["https://www.googleapis.com/auth/indexing"]
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

mcp = FastMCP(
    "gsc-indexer",
    instructions="Tools for listing Search Console sitemaps and submitting URLs to Google's Indexing API.",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
    stateless_http=True,
)


def _get_credentials(scopes: list[str]):
    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not raw:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON environment variable is not set")
    info = json.loads(raw)
    return service_account.Credentials.from_service_account_info(info, scopes=scopes)


@mcp.tool()
def list_sitemaps(site_url: str) -> dict:
    """List all sitemaps submitted for a Search Console property.

    Args:
        site_url: the property as it appears in Search Console,
            e.g. "https://www.example.com/" or "sc-domain:example.com"
    """
    creds = _get_credentials(SCOPES_SEARCH_CONSOLE)
    service = build("searchconsole", "v1", credentials=creds)
    return service.sitemaps().list(siteUrl=site_url).execute()


@mcp.tool()
def get_sitemap_urls(sitemap_url: str) -> dict:
    """Download a sitemap.xml file and return every <loc> URL it lists.

    Args:
        sitemap_url: direct URL to the sitemap, e.g. "https://example.com/sitemap.xml"
    """
    resp = requests.get(sitemap_url, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    urls = [el.text.strip() for el in root.findall(".//sm:url/sm:loc", SITEMAP_NS) if el.text]
    return {"count": len(urls), "urls": urls}


@mcp.tool()
def request_indexing(urls: list[str], notification_type: str = "URL_UPDATED") -> dict:
    """Submit one or more URLs to Google's Indexing API for (re)crawling.

    Args:
        urls: list of fully-qualified URLs to submit
        notification_type: "URL_UPDATED" (default) or "URL_DELETED"
    """
    creds = _get_credentials(SCOPES_INDEXING)
    service = build("indexing", "v3", credentials=creds)
    results = {}
    for url in urls:
        try:
            body = {"url": url, "type": notification_type}
            response = service.urlNotifications().publish(body=body).execute()
            results[url] = {"status": "submitted", "response": response}
        except Exception as exc:  # noqa: BLE001 - we want per-url errors, not a hard failure
            results[url] = {"status": "error", "detail": str(exc)}
    return results


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
