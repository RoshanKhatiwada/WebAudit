# WebAudit

A Python/FastAPI website inspection MVP with a React dashboard and persistent reports. Examine static HTML metadata, heading structure, image alternative attributes, link labels, viewport and canonical hints. Optional bounded public URL and same-origin HEAD link checks are included.

## Run with Docker

Install Docker Desktop and run:

```bash
docker compose up --build
```

Visit http://localhost:8000. Interactive API documentation: http://localhost:8000/docs. MongoDB stores reports. The API returns the 30 most recent; MongoDB retains all until you remove them.

## Run without Docker / cloud

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
uvicorn backend.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit the Vite URL (usually http://localhost:5173). Without MONGO_URL, a single-process local JSON store retains the last 30 reports. MongoDB is optional.

## Demo workflow

Select Paste HTML, run the supplied sample, inspect each check, export JSON, and reopen the result from history. For sites you own or have permission to test, enter a public HTTP/HTTPS URL; optionally probe up to four same-origin links with HEAD. A 404/410 is potentially broken; redirects, access denials, unsupported HEAD and network errors are unverified. This is not a site-wide crawler.

## Security and limitations

The URL fetcher validates DNS results, rejects non-public IPs and nonstandard ports, pins the connection to an approved IP, verifies TLS hostname, validates redirects, and limits response size. It does not execute JavaScript. It is a local-only educational scanner, not a hardened internet-facing service. Before public deployment, add authenticated access, strict egress firewall/proxy, DNS and total request deadlines, request body/concurrency limits, rate limiting, abuse prevention and review privacy/retention. Audit data may include URLs and metadata: do not enter confidential URLs or credentials. MongoDB is isolated in the local Docker network with no host port and demo-only authentication settings.

The score is a simple equal-weight checklist, not SEO ranking, WCAG compliance or Lighthouse. Dynamic sites, non-UTF-8 documents, bot-protected pages and HEAD-only behavior can affect results. Some checks are heuristics, and valid decorative images may use empty alt attributes. No JavaScript rendering or performance benchmarking is included.

## Tests

`python -m pytest -q` tests HTML analysis, local history, API responses, blocked addresses and pinned DNS resolution using mocks. Live external website fetching, MongoDB and Docker integration were not verified in the creation environment. Install dependencies and generate the frontend lockfile locally before deployment.

## Continuous integration

A GitHub Actions workflow is included. Push to a new repository to run the checks on GitHub. Workflow results have not been verified in this environment. Review failures before claiming a successful build.

## Application Screenshots

### Dashboard
![Dashboard](Screenshots/Dashboard.png)

### Website Audit Results
![Website Audit Results](Screenshots/Search_results.png)

### Recent Audit Activity
![Recent Audit Activity](Screenshots/Recent_activity.png)

### Paste HTML – Manual Code Analysis
![Paste HTML Interface](Screenshots/Paste_HTML.png)