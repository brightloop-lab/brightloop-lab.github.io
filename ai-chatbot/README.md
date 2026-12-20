# Website AI Chatbot Demo — Brightloop Labs

A lightweight, zero-dependency **Node.js** website chatbot demo that answers visitor questions grounded in your own business documentation (`knowledge.md`).

Built by **Brightloop Labs** using a **Bring Your Own API Key (BYOK)** architecture so clients own their billing and API keys stay strictly server-side.

## Features
- **Zero npm dependencies:** Uses Node.js built-in `http`, `fs`, `path`, and `fetch` (Node 18+ / tested on Node 26).
- **Grounded in your docs:** Reads `knowledge.md` (sample FAQ for fictional shop *NordicRoast Coffee & Gear*).
- **Dual Mode:**
  - **Live Gemini Mode:** Automatically activates when `GEMINI_API_KEY` is set on the server (calls `gemini-2.5-flash` by default).
  - **Local Mock Mode:** Runs out-of-the-box without any API key using keyword-matched responses from `knowledge.md`.
- **Secure by default:** `GEMINI_API_KEY` is sent only from the Node server to Google's API via the `x-goog-api-key` header and is **never** exposed to the browser.
- **Embeddable floating widget:** Drop `<script src="/widget.js" defer></script>` onto any page.

## Quick Start (Mock Mode — No API Key Needed)

From the `portfolio/ai-chatbot/` directory:

```bash
node server.js
```

Then open **http://localhost:3000** in your browser and click any sample prompt or the floating chat button.

## Running with Live Gemini API

Set `GEMINI_API_KEY` in your terminal before starting the server.

### Windows (PowerShell)
```powershell
$env:GEMINI_API_KEY="your-gemini-api-key"
node server.js
```

### macOS / Linux (bash/zsh)
```bash
export GEMINI_API_KEY="your-gemini-api-key"
node server.js
```

### Optional Environment Variables
| Variable | Default | Description |
|---|---|---|
| `PORT` | `3000` | Local HTTP port |
| `GEMINI_API_KEY` | *(empty)* | Your Google AI Studio / Gemini API key. If omitted, runs in Mock Mode. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model ID used for `generateContent` |

## API Endpoints
- `GET /api/health` — Returns `{ ok, mode, model, topics }` (never returns the API key).
- `POST /api/chat` — Accepts `{ "message": "How much is shipping?" }` and returns `{ reply, mode, ... }`.

## Files
- `server.js` — Zero-dependency HTTP server + Gemini REST API client + Mock FAQ matcher.
- `knowledge.md` — Editable Markdown FAQ knowledge base.
- `public/widget.js` — Self-contained floating chat widget.
- `public/index.html` — Demo page with one-click sample prompts.
