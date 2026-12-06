# Research MCP Implementation

## Status
Research providers (Tavily, Google Places, Brave, Weather) exist as Python interfaces but are NOT live-configured (no credentials). Firecrawl owner toggle is implemented and backend-enforced.

## Provider states
- not_configured: no API key/URL.
- configured_not_verified: credentials present but not tested.
- available: live smoke test passed.
- disabled: owner disabled (Firecrawl).
- unavailable: provider request failed.

## Firecrawl toggle
- Backend: `FirecrawlSettingRepository` (SQLite), endpoints `/v1/settings/firecrawl`.
- Frontend: toggle in BusinessAdvisor page.
- Enforced: Firecrawl tools excluded from effective tool set when disabled.

## Live verification
BLOCKED: no Tavily/Google/Firecrawl credentials available.