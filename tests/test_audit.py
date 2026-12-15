import socket
import pytest
from fastapi.testclient import TestClient
from backend.audit import analyse
from backend.fetch import resolve_public
from backend.main import create_app
from backend.storage import LocalHistory

def test_html_checks():
    result = analyse('<html lang="en"><head><title>Sample</title></head><body><h1>Hi</h1><img src="a"><img src="b" alt=""><a href="/x">More</a></body></html>')
    checks = {check["label"]: check["passed"] for check in result["checks"]}
    assert checks["Page title"] is True
    assert checks["Image alt attributes"] is False
    assert result["counts"]["images"] == 2
    assert checks["Link labels"] is True
    assert checks["Meta description"] is False

@pytest.mark.parametrize("url", ["http://localhost/", "file:///etc/passwd", "http://127.0.0.1/", "http://169.254.169.254/", "http://[::1]/", "https://example.com:444/", "http://a:b@example.com/"])
def test_reject_unsafe_urls(url):
    with pytest.raises(ValueError):
        resolve_public(url)

def test_public_resolution_pins_ip(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))])
    _, host, port, ip, target = resolve_public("https://example.com/path?q=1")
    assert (host, port, ip, target) == ("example.com", 443, "93.184.216.34", "/path?q=1")

def test_api_and_history(tmp_path):
    store = LocalHistory(tmp_path)
    client = TestClient(create_app(store=store, fetcher=lambda url: (url, 200, "<title>Public demo</title><h1>Hi</h1>")))
    response = client.post("/api/audits", json={"html": "<title>Sample</title><h1>Hello</h1>"})
    assert response.status_code == 201
    assert client.post("/api/audits", json={"url": "https://example.com"}).status_code == 201
    assert len(client.get("/api/audits").json()) == 2
    assert client.post("/api/audits", json={"html": "x", "url": "https://example.com"}).status_code == 400
    assert LocalHistory(tmp_path).list()[0]["title"] == "Public demo"
