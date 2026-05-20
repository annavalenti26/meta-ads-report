# Meta Ads Lead Report

A small shared web app that turns a Leadinfo CSV (already filtered to Meta Ads traffic) into a hospitality-focused dashboard for the GuestButler marketing team.

## What it does

- A teammate opens the app URL and uploads a Leadinfo CSV export.
- The app classifies every company by industry, prioritizing **hospitality** (our ICP). Obvious hospitality companies — hotels, B&Bs, campings, etc. — are tagged instantly. Ambiguous ones are sent to the Claude API in small batches.
- Every classification is **cached by domain forever**: the same company is never re-classified or re-billed.
- You see how many companies are hospitality, how that's trending week-by-week, and a sortable / filterable table of every company.
- Every upload is saved in the database and listed under **History**. Everyone on the team sees the same history at the same URL.

## Deploying on Render (no coding required)

### Step 1 — Get the code into GitHub

1. Sign up for a free account at https://github.com.
2. Click the **+** in the top-right corner → **New repository**. Give it a name like `meta-ads-report`. Public or Private both work. Click **Create repository**.
3. On the empty repo page, click the **uploading an existing file** link in the middle of the screen.
4. Drag every file and folder from this project (everything next to this README) into the upload area. Click **Commit changes** at the bottom.

### Step 2 — Get an Anthropic API key

1. Sign up at https://console.anthropic.com.
2. Add a small amount of credit. $5 is more than enough — each upload of ~500 companies typically costs under $0.10, and uploads of companies we've already seen cost basically nothing.
3. Go to **API Keys** → **Create Key**. Copy the key (starts with `sk-ant-`). Keep the page open — you'll paste it into Render in a moment.

### Step 3 — Deploy on Render

1. Sign up for a free Render account at https://render.com using your GitHub account.
2. In the Render dashboard click **New +** → **Blueprint**.
3. Connect Render to your GitHub if asked, then choose the repository you created in Step 1.
4. Render reads `render.yaml` and offers to create:
   - a web service called **metaads-report**
   - a Postgres database called **metaads-db**

   Click **Apply**.
5. Render will pause and ask for the value of `ANTHROPIC_API_KEY`. Paste the key from Step 2 and click **Save**.
6. Wait 3–5 minutes for the first deploy. When the web service shows **Live** at the top, click its URL — that's the app.

### Step 4 — Share the link

Bookmark the URL. Everyone on the team uses the same one. Uploads, history, classifications, and keyword tweaks are all shared.

> **Note on Render's free tier**
>
> Render's free Postgres database expires after 90 days. Render emails you a week in advance. To preserve history beyond that, upgrade the database to the cheapest paid tier (~$7/month) before expiry — no code changes needed. The free web service spins down after 15 minutes of inactivity and takes ~30 seconds to wake on the first visit. That's normal.

## Day-to-day usage

1. **Get the CSV.** In Leadinfo, filter the visitor list to Meta Ads traffic (the way the team always exports), then click **Export → CSV**. The required columns are the Leadinfo defaults: `Company Name, Country, URL, Pages, First visit, Last visit, Sessions`.
2. **Open the app URL.**
3. Click **+ New upload**. Type your name if you want it shown in history (optional). Pick the CSV. Click **Upload & classify**.
4. Wait a few seconds. The first upload classifies everything; later uploads are nearly instant because most companies are already cached.
5. The **dashboard** opens automatically:
   - The big number is the hospitality share — what % of Meta-driven visitors are in our target market.
   - The chart shows new Meta-driven companies per week, stacked hospitality vs. other.
   - The table lists every company. You can search, sort by any column, filter to hospitality only, and **click Edit** on any row to correct a wrong classification. Corrections stick for that domain going forward.
6. The **History** page (the home page) lists every past upload. Click any one to re-open its dashboard.
7. **Keywords** lets you add or disable words that instantly tag a company as hospitality (e.g. add `boutique-hotel` if you notice it missing). Whole-word matches only, case-insensitive.

## Cost expectations

- **Render web service:** free tier covers a small always-up service.
- **Render Postgres:** free for 90 days, then ~$7/month if you want history to persist beyond that.
- **Anthropic API:** with the default `claude-haiku-4-5` model, a fresh upload of ~500 companies costs roughly $0.02–$0.10. Subsequent uploads cost a fraction of that because the cache absorbs every repeat company.

## Local development (optional)

```
pip install -r requirements.txt
# .env or shell:
#   ANTHROPIC_API_KEY=sk-ant-...
#   DATABASE_URL=sqlite:///./metaads.db   (or a local Postgres URL)
uvicorn app.main:app --reload
```

Open http://localhost:8000. SQLite is fine for development; Postgres is what Render uses in production.

## File layout

```
app/
  main.py                FastAPI app + lifespan (init DB, seed keywords)
  db.py                  SQLAlchemy engine and session
  models.py              4 tables: uploads, upload_companies, classification_cache, hospitality_keywords
  csv_loader.py          Validate + parse the Leadinfo CSV
  domain.py              URL -> normalized domain + cache_key helper
  keywords.py            Default hospitality keyword seed list
  claude_client.py       Anthropic API wrapper (server-side only, batched)
  classifier.py          Cache lookup -> keyword pass -> Claude batch -> persist
  templating.py          Jinja2 templates instance
  routes/                One FastAPI router per page
  templates/             Jinja2 HTML
static/                  CSS + a small vanilla JS file (table + charts + edit dialog)
render.yaml              Render Blueprint: web service + Postgres + env vars
```
