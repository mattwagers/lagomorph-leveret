#!/usr/bin/env python3
"""Minimal Python 3 stand-in for Ibex's server.py, enough to run a PennController 2.0 experiment locally.
Layout under ROOT: www/ (Ibex static files), js_includes/, css_includes/, data_includes/, chunk_includes/,
other_includes/main.js. Results POSTs are appended (raw JSON, one per line) to ROOT/results/raw.jsonl.
  python3 serve_ibex.py ROOT PORT
Open http://localhost:PORT/experiment.html?withsquare=N  (N = Latin-square counter value)."""
import http.server, json, os, sys, urllib.parse, time

ROOT, PORT = sys.argv[1], int(sys.argv[2])

def cat(dirname, ext):
    d = os.path.join(ROOT, dirname); out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(ext):
            out.append(open(os.path.join(d, f), encoding="utf-8").read())
    return "\n;\n".join(out) if ext == ".js" else "\n".join(out)

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        path = u.path.lstrip("/")
        if path == "experiment.html":
            html = open(os.path.join(ROOT, "www", "experiment.html"), encoding="utf-8").read()
            ws = q.get("withsquare", [None])[0]
            if ws is not None:
                html = html.replace("server.py?include=main.js", f"server.py?include=main.js&withsquare={int(ws)}")
            return self.send(html, "text/html; charset=UTF-8")
        if path == "server.py":
            inc = q.get("include", [None])[0]
            if inc == "serverinfo_js": return self.send('var __server_py_script_name__ = "server.py";\n', "text/javascript")
            if inc == "js": return self.send(cat("js_includes", ".js"), "text/javascript")
            if inc == "data": return self.send(cat("data_includes", ".js"), "text/javascript")
            if inc == "css": return self.send(cat("css_includes", ".css"), "text/css")
            if inc == "main.js":
                ws = int(q.get("withsquare", ["0"])[0])
                body = f"var __counter_value_from_server__ = {ws};\n" + open(os.path.join(ROOT, "other_includes", "main.js"), encoding="utf-8").read()
                return self.send(body, "text/javascript")
            if "allchunks" in q:
                d = os.path.join(ROOT, "chunk_includes")
                return self.send(json.dumps({f: open(os.path.join(d, f), encoding="utf-8").read() for f in os.listdir(d)
                                             if os.path.isfile(os.path.join(d, f))}), "text/plain; charset=UTF-8")
            if "resource" in q:
                p = os.path.join(ROOT, "chunk_includes", q["resource"][0])
                return self.send(open(p, "rb").read(), "application/octet-stream")
        self.path = "/www/" + path
        return super().do_GET()
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); data = self.rfile.read(n).decode("utf-8", "ignore")
        os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
        with open(os.path.join(ROOT, "results", "raw.jsonl"), "a") as f:
            f.write(json.dumps({"t": time.time(), "body": data}) + "\n")
        self.send("OK", "text/plain")
    def translate_path(self, path):
        return os.path.join(ROOT, urllib.parse.urlparse(path).path.lstrip("/"))

http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
