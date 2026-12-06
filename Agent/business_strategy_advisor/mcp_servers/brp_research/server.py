"""BRP Research MCP Server (stdio JSON-RPC).

Exposes Google Places, Tavily, and Firecrawl tools.
Reads credentials from environment variables.
Returns not_configured when credentials are missing.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

# Add advisor src to path for provider reuse
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


TOOLS = [
    {"name": "search_nearby_competitors", "description": "Search for nearby competitor restaurants using Google Places", "inputSchema": {"type": "object", "properties": {"location": {"type": "string"}, "radius_m": {"type": "integer"}, "category": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["location"]}},
    {"name": "get_place_details", "description": "Get details for a place by ID", "inputSchema": {"type": "object", "properties": {"place_id": {"type": "string"}}, "required": ["place_id"]}},
    {"name": "search_restaurants_by_category", "description": "Search restaurants by category in an area", "inputSchema": {"type": "object", "properties": {"location": {"type": "string"}, "category": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["location", "category"]}},
    {"name": "tavily_search_market", "description": "Search market trends and restaurant industry info via Tavily", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "max_results": {"type": "integer"}}, "required": ["query"]}},
    {"name": "tavily_search_competitors", "description": "Search for competitor restaurants and their online presence via Tavily", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "max_results": {"type": "integer"}}, "required": ["query"]}},
    {"name": "tavily_search_restaurant_trends", "description": "Search restaurant industry trends via Tavily", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "max_results": {"type": "integer"}}, "required": ["query"]}},
    {"name": "tavily_extract_research", "description": "Extract content from a URL via Tavily", "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}},
    {"name": "firecrawl_scrape_page", "description": "Scrape a public web page via Firecrawl (requires owner enablement)", "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}},
]


def _not_configured(provider):
    return {"status": "not_configured", "provider": provider, "results": [], "note": f"{provider} credentials not configured"}


def _google_places_search(location, radius_m=1000, category="restaurant", limit=10):
    key = os.getenv("GOOGLE_MAPS_API_KEY") or os.getenv("GOOGLE_PLACES_API_KEY")
    if not key:
        return _not_configured("google_places")
    # Use Google Places Text Search (New) API
    try:
        url = "https://places.googleapis.com/v1/places:searchText"
        body = {"textQuery": f"{category} near {location}", "maxResultCount": min(limit, 20)}
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": key,
            "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.rating,places.userRatingCount,places.types",
        }, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
        results = []
        for p in (data.get("places") or [])[:limit]:
            loc = p.get("location") or {}
            results.append({
                "business_name": (p.get("displayName") or {}).get("text"),
                "address": p.get("formattedAddress"),
                "coordinates": {"lat": loc.get("latitude"), "lng": loc.get("longitude")},
                "category": (p.get("types") or [None])[0],
                "rating": p.get("rating"),
                "review_count": p.get("userRatingCount"),
                "provider": "google_places",
                "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
        return {"status": "ok", "provider": "google_places", "count": len(results), "results": results}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "provider": "google_places", "error": str(exc), "results": []}


def _tavily_search(query, max_results=5, search_depth="basic"):
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return _not_configured("tavily")
    try:
        url = "https://api.tavily.com/search"
        body = {"query": query, "max_results": max_results, "search_depth": search_depth}
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
        results = []
        for r in (data.get("results") or []):
            results.append({
                "title": r.get("title"),
                "url": r.get("url"),
                "content": (r.get("content") or "")[:500],
                "published_at": r.get("published_date"),
                "provider": "tavily",
                "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
        return {"status": "ok", "provider": "tavily", "count": len(results), "results": results}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "provider": "tavily", "error": str(exc), "results": []}


def _tavily_extract(url):
    ok, msg = _validate_url(url)
    if not ok:
        return {"status": "invalid_url", "provider": "tavily", "error": msg, "results": []}
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return _not_configured("tavily")
    try:
        api_url = "https://api.tavily.com/extract"
        body = {"urls": [url]}
        req = urllib.request.Request(api_url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        return {"status": "ok", "provider": "tavily", "results": data.get("results", [])}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "provider": "tavily", "error": str(exc), "results": []}


def _validate_url(url):
    """Basic URL validation and SSRF protection."""
    if not url or not isinstance(url, str):
        return False, "empty url"
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return False, "url must start with http:// or https://"
    # block localhost/private IPs
    lower = url.lower()
    blocked = ["localhost", "127.0.0.1", "0.0.0.0", "169.254.", "10.", "192.168.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2", "172.30.", "172.31."]
    for b in blocked:
        if b in lower:
            return False, f"blocked host: {b}"
    return True, url


def _firecrawl_scrape(url):
    ok, msg = _validate_url(url)
    if not ok:
        return {"status": "invalid_url", "provider": "firecrawl", "error": msg, "results": []}
    key = os.getenv("FIRECRAWL_API_KEY")
    if not key:
        return _not_configured("firecrawl")
    if os.getenv("FIRECRAWL_ENABLED", "false").lower() not in ("1", "true", "yes", "on"):
        return {"status": "disabled", "provider": "firecrawl", "results": [], "note": "Firecrawl disabled by owner setting"}
    try:
        api_url = "https://api.firecrawl.dev/v1/scrape"
        body = {"url": url}
        req = urllib.request.Request(api_url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        return {"status": "ok", "provider": "firecrawl", "results": [data.get("data", {})]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "provider": "firecrawl", "error": str(exc), "results": []}


def _firecrawl_crawl(url, limit=3):
    ok, msg = _validate_url(url)
    if not ok:
        return {"status": "invalid_url", "provider": "firecrawl", "error": msg, "results": []}
    key = os.getenv("FIRECRAWL_API_KEY")
    if not key:
        return _not_configured("firecrawl")
    if os.getenv("FIRECRAWL_ENABLED", "false").lower() not in ("1", "true", "yes", "on"):
        return {"status": "disabled", "provider": "firecrawl", "results": [], "note": "Firecrawl disabled by owner setting"}
    try:
        api_url = "https://api.firecrawl.dev/v1/crawl"
        body = {"url": url, "limit": min(limit, 10)}
        req = urllib.request.Request(api_url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }, method="POST")
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
        return {"status": "ok", "provider": "firecrawl", "results": data.get("data", [])}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "provider": "firecrawl", "error": str(exc), "results": []}


def handle_tool(name, args):
    if name == "search_nearby_competitors":
        return _google_places_search(args.get("location", ""), args.get("radius_m", 1000), args.get("category", "restaurant"), args.get("limit", 10))
    if name == "get_place_details":
        return {"status": "not_implemented", "note": "place details requires place_id; use search_nearby_competitors first"}
    if name == "search_restaurants_by_category":
        return _google_places_search(args.get("location", ""), 2000, args.get("category", "restaurant"), args.get("limit", 10))
    if name == "tavily_search_market":
        return _tavily_search(args.get("query", ""), args.get("max_results", 5))
    if name == "tavily_search_competitors":
        return _tavily_search(f"competitor restaurants {args.get('query', '')}", args.get("max_results", 5))
    if name == "tavily_search_restaurant_trends":
        return _tavily_search(f"restaurant industry trends {args.get('query', '')}", args.get("max_results", 5))
    if name == "tavily_extract_research":
        return _tavily_extract(args.get("url", ""))
    if name == "firecrawl_scrape_page":
        return _firecrawl_scrape(args.get("url", ""))
    if name == "firecrawl_crawl_site":
        return _firecrawl_crawl(args.get("url", ""), args.get("limit", 3))
    return {"error": f"Unknown tool: {name}"}


def main():
    buf = ""
    sys.stdin.reconfigure(encoding="utf-8")
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        rid = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}
        try:
            if method == "initialize":
                send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "brp-research", "version": "0.1.0"}}})
            elif method == "notifications/initialized":
                pass
            elif method == "tools/list":
                send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                name = params.get("name")
                args = params.get("arguments") or {}
                result = handle_tool(name, args)
                send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(result)}], "isError": False}})
            else:
                send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})
        except Exception as exc:  # noqa: BLE001
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": str(exc)}})


if __name__ == "__main__":
    main()