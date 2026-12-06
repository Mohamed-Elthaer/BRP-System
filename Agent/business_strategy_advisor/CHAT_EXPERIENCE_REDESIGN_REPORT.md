# Chat Experience Redesign Report

**Date:** 2026-12-05.

## Design References Studied
assistant-ui (thread/message/composer/threadList, scroll anchor), 21st.dev AI chat components, Shadcn persona states, Framer Motion chat animations. Combined into one coherent premium workspace (no library copied wholesale).

## Chosen Direction
One integrated, viewport-fit chat application window: conversation sidebar + continuous canvas + persistent composer. Framer Motion (already installed) for purposeful motion; CSS for ambient background. No new animation libraries.

## Before → After
- Before: small chat card inside a scrolling page; composer scrolled away; plain text.
- After: `h-[calc(100vh-4rem)]` integrated window; only the message timeline scrolls (`min-h-0` flex); composer + header stable; premium message composition.

## Components
- New `Components/ui/AdvisorChat.jsx` — immersive workspace (sidebar, canvas, composer, persona, welcome, jump-to-latest, mobile drawer).
- `Components/ui/PlanDocument.jsx`, `Markdown.jsx` — rich rendering.
- `Pages/BusinessAdvisor.jsx` — renders `<AdvisorChat businessId onOpenPlan>`.
- Slice/API: `renameAdvisorConversation`; backend `PATCH /v1/conversations/{id}`.

## Animation
Framer Motion: message entrance (fade+rise), persona breathing/rotation states (idle/thinking), typing dots, ambient gradient pulse, drawer spring, hover transitions. `useReducedMotion` disables non-essential motion.

## Scroll Architecture
`flex` column with `min-h-0`; timeline `overflow-y-auto`; independent sidebar scroll; floating "Jump to latest" when scrolled up; no forced scroll while reading; auto-scroll on new message only when at bottom.

## Conversation Navigation
New chat, search, grouping (Today/Yesterday/Previous 7 Days/Older), active highlight, rename + delete (hover), timestamps, mobile drawer.

## Composer
Auto-resizing textarea (max 200px), Enter sends / Shift+Enter newline, focus glow, loading/disabled states, send animation.

## Responsive
Desktop: 288px sidebar + canvas. Tablet: drawer. Mobile: full-width canvas + drawer. No horizontal scroll.

## RTL/LTR
Markdown + PlanDocument set `dir` from Arabic detection; bubbles align with flex.

## Tests
- Frontend `node --test`: **17 passed**; `npm run build`: **PASS**; lint: warnings only.
- Backend `pytest -q`: 69 passed (prior) — rename endpoint verified live.
- Live: chat + rename + list verified; delete requires business_id (isolation).

## Remaining Limitations
No browser E2E runner (no screenshots); auth off by default; ambient background subtle by design.

## Startup
```
D:\BRP-System\Agent\business_strategy_advisor\.venv\Scripts\python.exe .\scripts\run.py
npm run dev --prefix D:\BRP-System\frontend
```
Advisor running PID 22636. No ERP data/secrets modified.