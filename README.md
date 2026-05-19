# Databricks Newsletter

A small toolkit to **collect** Databricks platform updates from blogs, docs release notes, community announcements, and GitHub releases, then **browse** them in a searchable web UI. The app can run locally or be deployed as a [Databricks App](https://docs.databricks.com/dev-tools/databricks-apps/).

## What it does

1. **Collect** — Reads `config/sources.yaml`, fetches RSS/Atom feeds and GitHub release feeds first, then scrapes HTML index pages and the GitHub org API.
2. **Store** — Writes a single JSON snapshot (`output.json`) with all items and any per-source errors.
3. **Browse** — Serves a static UI with full-text search, tag filters, and sort by date or title.

## Project structure

```
databricks_newsletter/
├── app.py                 # Databricks Apps entry point
├── app.yml                # Apps runtime manifest (command + env)
├── databricks.yml         # DAB bundle (deploy db-newsletter app)
├── config/
│   └── sources.yaml       # URLs and source metadata
├── web/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── src/newsletter/
│   ├── cli.py             # Collection CLI
│   ├── collector.py       # Orchestrates feed → GitHub → HTML order
│   ├── config.py          # YAML loader
│   ├── serve.py           # HTTP server for UI + output.json
│   └── parsers/           # feed, html, github
├── output.json            # Generated data (commit or regenerate before deploy)
├── requirements.txt
└── pyproject.toml
```

## Prerequisites

- **Python 3.10+**
- For local collection: network access to Databricks docs, blog, GitHub, etc.
- For Databricks Apps deploy:
  - [Databricks CLI](https://docs.databricks.com/dev-tools/cli/) **0.250+** (0.294+ recommended for Apps)
  - A workspace with [Databricks Apps](https://docs.databricks.com/dev-tools/databricks-apps/) enabled
  - CLI authenticated: `databricks auth login`

Optional: set `GITHUB_TOKEN` for higher GitHub API rate limits when collecting.

## Installation

```bash
git clone https://github.com/ajiks143/databricks_newsletter.git
cd databricks_newsletter

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -e .
```

## Configure sources

Edit `config/sources.yaml` to add, remove, or disable sources. Each entry has:

| Field | Description |
|-------|-------------|
| `id` | Unique key |
| `type` | `rss`, `atom`, `html_index`, or `github_org` |
| `url` | Feed or page URL |
| `tags` | Labels used in the UI filter chips |
| `enabled` | `true` / `false` |

Global defaults at the top of the file:

- `lookback_days` — only dated items within this window are kept (default: 14)
- `request_timeout_seconds`
- `user_agent`

Some sources are disabled by default (e.g. Learn feed requires login, optional GCP/Azure doc hubs).

## Collect updates

```bash
# Human-readable summary
python -m newsletter

# JSON for the UI
python -m newsletter --json > output.json

# Feeds + GitHub only (faster, skips HTML scrapers)
python -m newsletter --skip-html

# List sources by processing phase
python -m newsletter --list-sources
```

Equivalent console scripts after `pip install -e .`:

```bash
newsletter-collect --json > output.json
```

Regenerate `output.json` before deploying if you want the hosted app to show fresh data.

## Run the UI locally

```bash
newsletter-serve
# Open http://127.0.0.1:8080/
```

Or:

```bash
python -m newsletter.serve
python app.py   # uses DATABRICKS_APP_PORT (default 8000) and 0.0.0.0
```

The server serves the project root: `/` → `web/index.html`, `/output.json` → collected data.

### UI features

- **Search** — title, summary, URL, source, tags (space-separated terms are ANDed)
- **Tags** — click chips to filter (multiple tags = OR)
- **Sort** — newest, oldest, title A–Z
- Collection **errors** from `output.json` appear at the top when present

## Deploy to Databricks Apps

The bundle defines app resource `newsletter` (workspace name: **`db-newsletter`**).

### 1. Prepare data

```bash
python -m newsletter --json > output.json
```

Ensure `output.json` is included in what you deploy (not listed in `.databricksignore`).

### 2. Validate and deploy

```bash
databricks apps validate --profile <PROFILE>

databricks bundle validate --profile <PROFILE>
databricks bundle deploy -t dev --profile <PROFILE>
databricks bundle run newsletter -t dev --profile <PROFILE>
```

Or use the combined Apps deploy command (CLI 0.250+):

```bash
databricks apps deploy -t dev --profile <PROFILE>
```

### 3. Open the app

After deploy, open the app URL from the workspace **Apps** UI or:

```bash
databricks bundle summary --profile <PROFILE>
```

### Runtime configuration

`app.yml` at the repo root tells Databricks Apps how to start the app:

```yaml
command:
  - python
  - app.py
env:
  - name: NEWSLETTER_DATA_FILE
    value: output.json
```

The process binds to `0.0.0.0` and reads `DATABRICKS_APP_PORT` from the platform. See [app runtime docs](https://docs.databricks.com/dev-tools/databricks-apps/app-runtime).

### Local Apps simulation

```bash
databricks apps run-local --prepare-environment --profile <PROFILE>
```

## CLI reference

| Command | Description |
|---------|-------------|
| `python -m newsletter` | Collect and print summary |
| `python -m newsletter --json` | Collect and print JSON |
| `python -m newsletter --skip-html` | Skip HTML index scrapers |
| `python -m newsletter --skip-github-org` | Skip GitHub org API source |
| `python -m newsletter --list-sources` | List sources by phase |
| `newsletter-serve` | Local UI server (port 8080) |
| `databricks bundle deploy` | Upload bundle to workspace |
| `databricks bundle run newsletter` | Start/update the app |

## Environment variables

| Variable | Used by | Purpose |
|----------|---------|---------|
| `GITHUB_TOKEN` | Collector | GitHub API rate limits |
| `DATABRICKS_APP_PORT` | `app.py` | Port assigned by Databricks Apps |
| `NEWSLETTER_DATA_FILE` | `app.py` | JSON filename (default: `output.json`) |

## How collection is ordered

1. **Feeds** — RSS/Atom (blog, docs product feed, community, GitHub `releases.atom`)
2. **GitHub org** — Recent repos under `databricks` (optional token)
3. **HTML** — Index pages when no feed exists (link extraction, capped per source)

Results are deduplicated by URL before being written to `output.json`.

## Known limitations

- HTML scrapers return links without publish dates; sorting uses feed/GitHub dates where available.
- Some URLs may fail (403/404); errors are recorded in `output.json` and shown in the UI.
- `learn.databricks.com/feed` requires authentication and is disabled in config.
- Deployed app data is static until you redeploy with a new `output.json` (scheduled refresh can be added via a Job later).
