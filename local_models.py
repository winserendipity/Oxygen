"""Talks to Ollama and Unsloth on this computer. Keep beside ai_workspace_ui.py."""
import base64, http.client, socket, sys, threading, urllib.parse, html, json, mimetypes, os, re, shutil, subprocess, time, urllib.request
from pathlib import Path
from ai_workspace import ROOT

FILE = ROOT / "settings.json"
OLLAMA = "http://127.0.0.1:11434"
# No proxy: these requests must stay on this computer.
_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


def settings():
    base = {"context": 8192, "model_dir": os.environ.get("OLLAMA_MODELS")
            or str(Path.home() / ".ollama" / "models"),
            "unsloth_url": "http://127.0.0.1:8888", "unsloth_key": ""}
    if FILE.exists():
        base.update(json.loads(FILE.read_text(encoding="utf-8")))
    return base


def save(new):
    FILE.write_text(json.dumps({**settings(), **new}), encoding="utf-8")


def call(url, body=None, key="", timeout=600):
    head = {"Content-Type": "application/json"}
    if key:
        head["Authorization"] = f"Bearer {key}"
    data = json.dumps(body).encode() if body else None
    try:
        with _open(urllib.request.Request(url, data, head), timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code}: {e.read().decode(errors='ignore')[:300]}")


stopping, _sock = threading.Event(), None


class Stopped(Exception):
    pass


def stop():
    """Cuts the connection, which also tells the model server to stop."""
    stopping.set()
    sock = _sock
    if sock:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def post(url, body, key=""):
    global _sock
    u = urllib.parse.urlsplit(url)
    cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    conn = cls(u.hostname, u.port, timeout=600)
    head = {"Content-Type": "application/json"}
    if key:
        head["Authorization"] = f"Bearer {key}"
    try:
        conn.connect()
        _sock = conn.sock
        if stopping.is_set():
            raise Stopped
        conn.request("POST", u.path, json.dumps(body), head)
        r = conn.getresponse()
        data = r.read()
        if stopping.is_set():
            raise Stopped
        if r.status >= 400:
            raise RuntimeError(f"{r.status}: {data.decode(errors='ignore')[:300]}")
        return json.loads(data)
    except (OSError, ValueError, http.client.HTTPException):
        if stopping.is_set():
            raise Stopped
        raise
    finally:
        _sock = None
        conn.close()


def check_unsloth():
    cfg = settings()
    try:
        data = call(cfg["unsloth_url"].rstrip("/") + "/v1/models",
                    key=cfg["unsloth_key"], timeout=5)["data"]
        return f"Saved. Unsloth is connected and lists {len(data)} model(s)."
    except Exception as e:
        return f"Saved, but Unsloth did not connect: {e}"


def clipboard():
    cmd = (["powershell", "-NoProfile", "-Command", "Get-Clipboard"] if sys.platform == "win32"
           else ["pbpaste"] if sys.platform == "darwin" else ["xclip", "-o", "-selection", "clipboard"])
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
    except Exception:
        return ""


def ollama_tags():
    try:
        return call(OLLAMA + "/api/tags", timeout=3)["models"]
    except Exception:
        exe = shutil.which("ollama")
        if not exe:
            return []
        subprocess.Popen([exe, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         env={**os.environ, "OLLAMA_MODELS": settings()["model_dir"]},
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(10):
            time.sleep(0.5)
            try:
                return call(OLLAMA + "/api/tags", timeout=2)["models"]
            except Exception:
                pass
        return []


def models():
    cfg = settings()
    # Ollama "cloud" models run on remote servers, so they are left out.
    found = [{"src": "Ollama", "name": m["name"]} for m in ollama_tags()
             if not m.get("remote_host") and not m["name"].endswith("cloud")]
    try:
        data = call(cfg["unsloth_url"].rstrip("/") + "/v1/models",
                    key=cfg["unsloth_key"], timeout=3)["data"]
        found += [{"src": "Unsloth", "name": m["id"]} for m in data]
    except Exception:
        pass
    return found


def room_for(cfg):
    return cfg["context"] * 2


def chat(model, history, prompt, images):
    """history is a list of (is_user, plain_text)."""
    cfg = settings()
    room, kept = cfg["context"] * 3 - len(prompt), []  # rough characters-per-token budget
    for is_user, text in reversed(history):
        room -= len(text)
        if room < 0:
            break
        kept.insert(0, {"role": "user" if is_user else "assistant", "content": text})
    pics = []
    for p in images:
        kind = mimetypes.guess_type(p)[0] or ""
        data = Path(p).read_bytes()
        if kind.startswith("image/"):
            pics.append((kind, base64.b64encode(data).decode()))
        elif b"\0" in data:
            raise RuntimeError("Local models can read images and plain text files only.")
        else:
            prompt += f"\n\nFile {Path(p).name}:\n{data.decode(errors='replace')[:room_for(cfg)]}"
    if model["src"] == "Ollama":
        msg = {"role": "user", "content": prompt}
        if pics:
            msg["images"] = [d for _, d in pics]
        reply = post(OLLAMA + "/api/chat", {
            "model": model["name"], "messages": kept + [msg], "stream": False,
            "options": {"num_ctx": cfg["context"]}})["message"]["content"]
    else:
        content = prompt if not pics else [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": f"data:{t};base64,{d}"}} for t, d in pics]
        reply = post(cfg["unsloth_url"].rstrip("/") + "/v1/chat/completions", {
            "model": model["name"], "stream": False,
            "messages": kept + [{"role": "user", "content": content}]},
            key=cfg["unsloth_key"])["choices"][0]["message"]["content"]
    return markdown(re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip())


def inline(text):
    parts = re.split(r"(`[^`]+`)", html.escape(text))
    for i, p in enumerate(parts):
        if i % 2:
            parts[i] = f"<code>{p[1:-1]}</code>"
        else:
            p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
            parts[i] = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', p)
    return "".join(parts)


def markdown(text):
    """Small, safe Markdown to HTML: everything is escaped first."""
    out, code, in_list = [], None, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            if in_list:
                out.append("</ul>")
                in_list = False
            if code is None:
                code = []
            else:
                out.append(f"<pre>{html.escape(chr(10).join(code))}</pre>")
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        item = re.match(r"\s*(?:[-*+]|\d+\.)\s+(.*)", line)
        if bool(item) != in_list:
            out.append("<ul>" if item else "</ul>")
            in_list = bool(item)
        head = re.match(r"#{1,6}\s+(.*)", line)
        if item:
            out.append(f"<li>{inline(item[1])}</li>")
        elif head:
            out.append(f"<h3>{inline(head[1])}</h3>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if code is not None:
        out.append(f"<pre>{html.escape(chr(10).join(code))}</pre>")
    return "\x01" + "".join(out) + ("</ul>" if in_list else "")
