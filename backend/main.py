from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .audit import analyse
from .fetch import fetch_public
from .storage import history_store

class AuditInput(BaseModel):
    url: str | None = Field(default=None, max_length=2048)
    html: str | None = Field(default=None, max_length=5_000_000)
    check_links: bool = False

def create_app(store=None, fetcher=fetch_public):
    app = FastAPI(title="WebAudit API", version="0.1.0")
    history = store if store is not None else history_store()

    @app.post("/api/audits", status_code=201)
    def create_audit(body: AuditInput):
        if bool(body.url) == bool(body.html):
            raise HTTPException(400, "Provide either a URL or pasted HTML, not both.")
        try:
            final_url = None
            html = body.html
            if body.url:
                final_url, _, html = fetcher(body.url)
            if html is None or len(html.encode("utf-8")) > 5_000_000:
                raise ValueError("HTML exceeds the 5 MB limit.")
            report = analyse(html, final_url, body.check_links)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        report.update(id=str(uuid4()), createdAt=datetime.now(timezone.utc).isoformat())
        history.save(report)
        return report

    @app.get("/api/audits")
    def list_audits():
        return history.list()

    # The built React client is served on the same origin in Docker.
    dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app

app = create_app()
