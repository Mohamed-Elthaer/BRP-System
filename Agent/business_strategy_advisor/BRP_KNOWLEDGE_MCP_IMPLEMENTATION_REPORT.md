# BRP Knowledge MCP Implementation Report

## Status: COMPLETED AND VERIFIED (local Qdrant)

## Files
- `src/strategy_advisor/integrations/knowledge/rag.py` — Docling ingestion, chunking, fastembed embeddings, Qdrant local storage.
- `mcp_servers/brp_knowledge/server.py` — stdio JSON-RPC MCP server, 3 read-only tools.
- `src/strategy_advisor/research/mcp/hub_instance.py` — registered brp_knowledge.

## Tools
search_business_knowledge, get_business_document, list_business_knowledge_sources.

## Configuration
- Document processing: Docling (PDF, DOCX, XLSX, PPTX, TXT, MD, CSV).
- Embedding: fastembed `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dim, multilingual).
- Qdrant: local embedded mode at `data/knowledge/qdrant`.

## Verification
- Ingested a TXT document with English + Arabic content → 1 chunk indexed. PASS.
- English query "food cost policy" → 1 result. PASS.
- Arabic query "سياسة تكلفة الطعام" → 1 result. PASS.
- Business scope filter applied in retrieval. PASS.
- Document administration (upload/delete) is outside MCP tools (no destructive tool exposed). PASS.

## Limitation
Qdrant runs in local embedded mode (not a hosted service). No large production corpus tested.
