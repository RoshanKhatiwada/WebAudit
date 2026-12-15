"""Bounded public HTTP fetcher for a local portfolio demonstration."""
import http.client
import ipaddress
import socket
import ssl
from urllib.parse import quote, urljoin, urlsplit

MAX_BYTES = 5_000_000
TIMEOUT = 4

def resolve_public(url):
    if not isinstance(url, str) or len(url) > 2048 or any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError("Enter a valid public HTTP or HTTPS URL.")
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError("Only public HTTP and HTTPS addresses are supported.")
        port = 443 if parsed.scheme == "https" else 80
        if parsed.port not in (None, port):
            raise ValueError("Only standard HTTP and HTTPS ports are allowed.")
        host = parsed.hostname.encode("idna").decode("ascii")
        if host.rstrip(".").lower() == "localhost" or host.lower().endswith((".local", ".internal")):
            raise ValueError("Local network addresses are not allowed.")
        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        ips = [ipaddress.ip_address(record[4][0]) for record in addresses]
        if not ips or any(not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip, "ipv4_mapped", None) for ip in ips):
            raise ValueError("Private, reserved or non-public addresses are not allowed.")
        target = quote(parsed.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if parsed.query:
            target += "?" + quote(parsed.query, safe="/%?:@!$&'()*+,;=-._~")
        return parsed, host, port, str(ips[0]), target
    except (OSError, UnicodeError) as exc:
        raise ValueError("Could not resolve that public hostname.") from exc

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, port):
        super().__init__(host, port=port, timeout=TIMEOUT, context=ssl.create_default_context())
        self.ip = ip

    def connect(self):
        raw = socket.create_connection((self.ip, self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def fetch_public(url, method="GET", redirects=2):
    """Connect to the validated IP, preserving Host and HTTPS SNI. No proxy or cookies."""
    for _ in range(redirects + 1):
        parsed, host, port, ip, target = resolve_public(url)
        connection = PinnedHTTPS(host, ip, port) if parsed.scheme == "https" else http.client.HTTPConnection(ip, port, timeout=TIMEOUT)
        host_header = f"[{host}]" if ":" in host else host
        try:
            connection.request(method, target, headers={"Host": host_header, "User-Agent": "WebAuditPortfolio/1.0", "Accept": "text/html,application/xhtml+xml", "Accept-Encoding": "identity", "Connection": "close"})
            response = connection.getresponse()
            status = response.status
            if status in (301, 302, 303, 307, 308) and response.getheader("Location"):
                url = urljoin(url, response.getheader("Location"))
                continue
            if method == "HEAD":
                return url, status, ""
            if not 200 <= status < 300:
                raise ValueError(f"Website returned HTTP {status}.")
            content_type = response.getheader("Content-Type", "").lower()
            if not any(value in content_type for value in ("text/html", "application/xhtml+xml")):
                raise ValueError("The URL must return an HTML document.")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Compressed responses are not supported in this demo.")
            # Limit memory; total wall-clock and DNS deadlines need stronger production controls.
            data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("HTML exceeds the 5 MB limit.")
            return url, status, data.decode("utf-8", errors="replace")
        except (OSError, http.client.HTTPException) as exc:
            raise ValueError("Could not retrieve the website within the demo limits.") from exc
        finally:
            connection.close()
    raise ValueError("Too many redirects.")
