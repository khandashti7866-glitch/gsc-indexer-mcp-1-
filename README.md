# GSC Indexer — Custom MCP Connector for Claude

A tiny remote MCP server with 3 tools:
- `list_sitemaps` — lists sitemaps submitted to a Search Console property
- `get_sitemap_urls` — downloads a sitemap.xml and returns the URLs in it
- `request_indexing` — submits URLs to Google's Indexing API

It only needs one secret: a Google service account key. Nothing else touches your data.

---

## Part 1 — Google Cloud setup (10 min)

1. Go to https://console.cloud.google.com and create a new project (or reuse one).
2. Enable two APIs for that project:
   - **Search Console API**: https://console.cloud.google.com/apis/library/searchconsole.googleapis.com
   - **Web Search Indexing API**: https://console.cloud.google.com/apis/library/indexing.googleapis.com
3. Create a service account:
   - APIs & Services > Credentials > Create Credentials > Service account
   - Give it any name (e.g. `gsc-indexer`), no roles needed, click Done
4. Create a key for it:
   - Click the new service account > Keys tab > Add Key > Create new key > JSON
   - A `.json` file downloads. **Keep this private — it's the only credential this whole setup uses.**
5. Add the service account as an Owner on your Search Console property:
   - Go to https://search.google.com/search-console
   - Select your property > Settings > Users and permissions > Add user
   - Paste the service account's email (looks like `gsc-indexer@yourproject.iam.gserviceaccount.com`)
   - Permission level: **Owner** (Indexing API requires Owner, not just full/restricted user)

---

## Part 2 — Deploy the server (so it has a public HTTPS URL)

Claude's custom connectors run from Anthropic's cloud, so the server needs to be reachable on the public internet — it can't stay on your laptop. Render.com's free tier is the easiest path (no Docker needed).

### Deploy on Render.com
1. Create a free account at https://render.com
2. Push this folder to a new GitHub repo (or use Render's "Deploy from a public repo" with your own fork)
3. In Render: New > Web Service > connect your repo
4. Settings:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `python server.py`
5. Add an environment variable:
   - Key: `GOOGLE_SERVICE_ACCOUNT_JSON`
   - Value: paste the **entire contents** of the service account `.json` file you downloaded (as one line/string)
6. Deploy. Render gives you a URL like `https://gsc-indexer.onrender.com`
7. Your MCP endpoint is that URL + `/mcp`, e.g. `https://gsc-indexer.onrender.com/mcp`

### Alternative: Google Cloud Run
If you'd rather keep everything inside Google Cloud, Cloud Run also works — same env var, just containerize with a basic Dockerfile (`CMD ["python", "server.py"]`) and deploy via `gcloud run deploy`. Ask me if you want the Dockerfile for this path instead.

> Security note: this server ships with no authentication — anyone with the URL could call your tools. That's an acceptable tradeoff for a personal/low-stakes tool with a not-easily-guessable Render subdomain, but don't share the URL publicly. Let me know if you want a bearer-token check added.

---

## Part 3 — Add it to Claude

1. In claude.ai, go to **Settings > Connectors**
2. Click the **+** button > **Add custom connector**
3. Name it (e.g. "Search Console Indexer") and paste your URL: `https://your-app.onrender.com/mcp`
4. Click **Add** (no OAuth needed since there's no auth on the server)
5. In any conversation, click the **+** button in the chat box > **Connectors** > toggle it on

---

## Part 4 — Use it

Once enabled in a conversation, just ask Claude things like:
- "List the sitemaps for https://example.com/"
- "Pull the URLs from https://example.com/sitemap.xml and submit them all for indexing"
- "Request indexing for https://example.com/new-post"

Claude will call the tools directly — no manual clicking in Search Console required.
