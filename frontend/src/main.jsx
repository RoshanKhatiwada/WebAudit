import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
const sample = `<!doctype html>
<html lang="en">
<head><title>Sample design studio</title></head>
<body><h1>Studio North</h1><img src="hero.jpg"><a href="/about">About us</a></body>
</html>`;
function App() {
    const [mode, setMode] = useState("url");
    const [url, setUrl] = useState("");
    const [html, setHtml] = useState(sample);
    const [probe, setProbe] = useState(false);
    const [history, setHistory] = useState([]);
    const [report, setReport] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    async function refresh() {
        const response = await fetch("/api/audits");
        if (!response.ok)
            throw new Error("History is unavailable.");
        setHistory(await response.json());
    }
    useEffect(() => { refresh().catch(e => setError(e.message)); }, []);
    async function audit(event) {
        event.preventDefault();
        setBusy(true);
        setError("");
        try {
            const response = await fetch("/api/audits", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(mode === "url" ? { url, check_links: probe } : { html }) });
            const result = await response.json();
            if (!response.ok)
                throw new Error(typeof result.detail === "string" ? result.detail : "Check the input and try again.");
            setReport(result);
            await refresh();
        }
        catch (e) {
            setError(e.message);
        }
        finally {
            setBusy(false);
        }
    }
    function exportReport() {
        const blob = new Blob([JSON.stringify(report, null, 4)], { type: "application/json" });
        const objectUrl = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = objectUrl;
        link.download = `webaudit-${report.id}.json`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
    }
    return <div className="shell">
        <header>
            <div className="brand"><span>▧</span> WebAudit<span className="brand-dot">.</span></div>
            <span className="header-label">WEB QUALITY / LAB</span>
            <a href="/docs">API docs ↗</a>
        </header>
        <main><div className="hero">
            <div>
                <p className="eyebrow">01 / WEBSITE ANALYSIS</p>
                <h1>Clarity for<br />the <em>web.</em></h1>
                <p>Inspect the foundations of a page. Find actionable improvements in structure, metadata and accessibility.</p>
            </div>
            <div className="hero-card">
                <div>STATIC HTML ANALYSIS</div>
                <strong>8</strong>
                <span>baseline checks · no browser execution</span>
            </div>
        </div>
            <section className="panel form-panel">
                <div className="tabs">
                    <button className={mode === "url" ? "active" : ""} onClick={() => setMode("url")}>Public URL</button>
                    <button className={mode === "html" ? "active" : ""} onClick={() => setMode("html")}>Paste HTML</button>
                </div>
                <form onSubmit={audit}>
                    {mode === "url" ? <>
                        <label>Website address<input type="url" required maxLength={2048} value={url} onChange={e => setUrl(e.target.value)} placeholder="https://example.com" /></label>
                        <label className="check-label"><input type="checkbox" checked={probe} onChange={e => setProbe(e.target.checked)} /> Check up to four same-origin links (HEAD requests)</label>
                    </> : <label>HTML source<textarea required maxLength={5000000} value={html} onChange={e => setHtml(e.target.value)} /></label>}
                    <button className="primary" disabled={busy}>
                        {busy ? "Analysing…" : "Run audit →"}
                    </button>
                </form>
                <p className="muted">Use public sites you own or have permission to test. No scripts are executed. The score is a simple checklist, not a Google ranking, Lighthouse score or WCAG conformance result.</p>
            </section>
            {error && <p className="error" role="alert">
                {error}
            </p>}
            {report && <section className="results"><div className="result-head">
                <div>
                    <p className="eyebrow">AUDIT RESULT</p>
                    <h2>
                        {report.title}
                    </h2>
                    <p className="muted source">
                        {report.url || "Pasted HTML"}
                    </p>
                </div>
                <button onClick={exportReport}>Export JSON ↓</button>
            </div>
                <div className="summary">
                    <div className="score">
                        <div className="ring" style={{ "--score": `${report.score}%` }}>
                            <strong>
                                {report.score}
                                <small>/100</small>
                            </strong>
                        </div>
                        <span>Checklist score</span>
                    </div>
                    {Object.entries(report.counts).map(([name, count]) => <div className="stat" key={name}>
                        <span>
                            {name}
                        </span>
                        <strong>
                            {count}
                        </strong>
                    </div>)}
                </div>
                <div className="checks">
                    {report.checks.map(check => <article className="check" key={check.label}>
                        <span className={check.passed ? "indicator pass" : "indicator review"}>
                            {check.passed ? "✓" : "!"}
                        </span>
                        <div>
                            <span className="eyebrow">
                                {check.group}
                            </span>
                            <h3>
                                {check.label}
                            </h3>
                            <p>
                                {check.detail}
                            </p>
                        </div>
                        <span className="status">
                            {check.passed ? "Pass" : "Review"}
                        </span>
                    </article>)}
                </div>
                {report.links.length > 0 && <div className="panel">
                    <h2>Sample link checks</h2>
                    {report.links.map(link => <div key={link.url} className="link-row">
                        <span>
                            {link.url}
                        </span>
                        <strong>{link.status || "—"} · {link.result}</strong>
                    </div>)}
                    <p className="muted">HEAD responses may differ from GET. Unverified does not mean broken.</p>
                </div>}
            </section>}
            <section className="history panel">
                <h2>Recent audits</h2>
                {history.length ? history.map(item => <button key={item.id} className="history-row" onClick={() => setReport(item)}>
                    <span>
                        <strong>
                            {item.title}
                        </strong>
                        <small>{new Date(item.createdAt).toLocaleString()} · {item.url || "HTML"}</small>
                    </span>
                    <strong>{item.score}/100 →</strong>
                </button>) : <p className="muted">Your completed reports will appear here.</p>}
            </section>
        </main><footer>WebAudit · Python + FastAPI · Portfolio demonstration</footer>
    </div>;
}
createRoot(document.getElementById("root")).render(<App />);
