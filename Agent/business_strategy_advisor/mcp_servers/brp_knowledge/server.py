"""BRP Knowledge MCP Server (stdio JSON-RPC). Read-only RAG retrieval."""

import json
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from strategy_advisor.integrations.knowledge.rag import KnowledgeStore

STORE = KnowledgeStore()

TOOLS = [
    {"name": "search_business_knowledge", "description": "Semantic search of indexed business documents", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "business_scope": {"type": "string"}, "limit": {"type": "integer"}, "document_type": {"type": "string"}}, "required": ["query", "business_scope"]}},
    {"name": "get_business_document", "description": "Retrieve a document's extracted chunks by ID", "inputSchema": {"type": "object", "properties": {"document_id": {"type": "string"}, "business_scope": {"type": "string"}}, "required": ["document_id", "business_scope"]}},
    {"name": "list_business_knowledge_sources", "description": "List indexed business documents for a scope", "inputSchema": {"type": "object", "properties": {"business_scope": {"type": "string"}}, "required": ["business_scope"]}},
]


def send(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def handle(name, args):
    scope = args.get("business_scope") or "default"
    if name == "search_business_knowledge":
        return STORE.search(args.get("query", ""), scope, args.get("limit", 5), args.get("document_type"))
    if name == "get_business_document":
        return STORE.get_document(args.get("document_id", ""), scope)
    if name == "list_business_knowledge_sources":
        return STORE.list_sources(scope)
    return {"status": "error", "error": f"Unknown tool: {name}"}


def main():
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
        rid, method = req.get("id"), req.get("method")
        params = req.get("params") or {}
        try:
            if method == "initialize":
                send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "brp-knowledge", "version": "0.1.0"}}})
            elif method == "notifications/initialized":
                pass
            elif method == "tools/list":
                send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                data = handle(params.get("name"), params.get("arguments") or {})
                send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}], "isError": data.get("status") == "error"}})
            else:
                send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})
        except Exception as exc:  # noqa: BLE001
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": str(exc)}})


if __name__ == "__main__":
    main()