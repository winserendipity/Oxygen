"""AI Workspace: a local chat organizer that drives Google AI Mode in a visible browser.

Setup:  pip install playwright
        playwright install chromium
Run:    python ai_workspace.py
"""
import json, queue, shutil, sqlite3, sys, threading, time, tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

URL = "https://www.google.com/?udm=50"
ROOT = Path.home() / "ai_workspace"
ROOT.mkdir(exist_ok=True)


def set_window(visible):
    """Windows only: a hidden window also leaves the taskbar."""
    if sys.platform != "win32":
        return
    import ctypes, psutil
    from ctypes import wintypes
    profile = str(ROOT / "browser_profile")
    pids = {p.pid for p in psutil.process_iter(["cmdline"])
            if profile in " ".join(p.info["cmdline"] or [])}
    user32 = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        pid, name = wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        user32.GetClassNameW(hwnd, name, 64)
        if (pid.value in pids and name.value == "Chrome_WidgetWin_1"
                and user32.GetWindowTextLengthW(hwnd)):
            user32.ShowWindow(hwnd, 5 if visible else 0)
        return True

    user32.EnumWindows(each, 0)


MARK = """() => { window.__aw = new WeakMap(); const w = document.createTreeWalker(document.body, 4);
  for (let n; (n = w.nextNode()); ) window.__aw.set(n, n.textContent); }"""

# Rebuilds only the new part of the page as a small set of safe HTML tags.
GRAB = r"""(prompt) => {
  const skip = 'script,style,noscript,svg,img,textarea,input,nav,header,footer,[role=navigation]';
  const esc = s => s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const hidden = e => { const s = getComputedStyle(e); return s.display == 'none' || s.visibility == 'hidden'; };
  const fresh = n => !window.__aw || window.__aw.get(n) !== n.textContent;
  const out = e => e.matches(skip) || (e.matches('button,[role=button]') && e.querySelector('svg,img')) || hidden(e) || (e.textContent.trim() == prompt);
  const size = e => out(e) ? 0 : [...e.childNodes].reduce((n, c) => n + (c.nodeType == 1 ? size(c)
    : c.nodeType == 3 && fresh(c) ? c.textContent.trim().length : 0), 0);
  let root = document.body;
  for (let total = size(root), next; (next = [...root.children].find(c => size(c) > total * .95)); ) root = next;
  const walk = e => {
    if (out(e)) return '';
    if (e.tagName == 'PRE') return size(e) ? `<pre>${esc(e.innerText)}</pre>` : '';
    const inner = [...e.childNodes].map(c => c.nodeType == 1 ? walk(c)
      : c.nodeType == 3 && fresh(c) ? esc(c.textContent) : '').join('');
    const t = e.tagName.toLowerCase(), s = getComputedStyle(e);
    if (t == 'br') return '<br>';
    if (!inner.trim()) return inner ? ' ' : '';
    if (t == 'a' && /^https?:/.test(e.href)) return `<a href="${esc(e.href)}">${inner}</a>`;
    if (/^h[1-6]$/.test(t) || e.getAttribute('role') == 'heading') return `<h3>${inner}</h3>`;
    if (['ul','ol','li','table','tr','td','th','pre','code'].includes(t)) return `<${t}>${inner}</${t}>`;
    if (+s.fontWeight >= 600 && +getComputedStyle(e.parentElement).fontWeight < 600) return `<strong>${inner}</strong>`;
    if (/mono/i.test(s.fontFamily) && s.display == 'inline') return `<code>${inner}</code>`;
    if (s.display == 'block' && !/<(p|h3|ul|ol|table|pre)>/.test(inner)) return `<p>${inner}</p>`;
    return inner;
  };
  return walk(root)
    .replace(/(?:<\/p>\s*)?(?:<(?:p|strong)>)*\s*\[Highlight start\]\s*(?:<\/(?:p|strong)>)*\s*(?:<p>)?/gi, ' <mark>')
    .replace(/(?:<\/p>)?\s*(?:<(?:p|strong)>)*\s*\[Highlight end\](?:<\/(?:p|strong)>)*(?:\s*<p>(?=\s*[.,;:]))?/gi, '</mark>')
    .replace(/<\/(a|strong|mark)>(?=[A-Za-z0-9(])/g, '</$1> ');
}"""


def place(ctx, page, visible):
    set_window(visible)
    cdp = ctx.new_cdp_session(page)
    win = cdp.send("Browser.getWindowForTarget")["windowId"]
    pos = 120 if visible else -32000
    cdp.send("Browser.setWindowBounds", {"windowId": win, "bounds": {
        "left": pos, "top": 80, "width": 480, "height": 680}})
    cdp.detach()
    set_window(visible)


def solve(page):
    """Shows a small window only while Google asks for a CAPTCHA or consent."""
    blocked = lambda: "/sorry/" in page.url or "consent.google." in page.url
    if not blocked():
        return
    place(page.context, page, True)
    page.bring_to_front()
    try:
        for _ in range(360):
            page.wait_for_timeout(500)
            if not blocked():
                page.wait_for_timeout(2000)
                return
        raise RuntimeError("The CAPTCHA was not completed in time. Send your message again.")
    finally:
        if not page.is_closed():
            place(page.context, page, False)


class Browser(threading.Thread):
    """Playwright must stay on one thread, so all browser work happens here."""

    def __init__(self):
        super().__init__(daemon=True)
        self.jobs, self.results = queue.Queue(), queue.Queue()
        self.chat = None  # chat currently open in the browser

    def run(self):
        ctx = page = None
        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
        except Exception as e:
            while True:
                job = self.jobs.get()
                self.results.put((job["chat"], None, None, f"Playwright failed: {e}"))
        while True:
            job = self.jobs.get()
            try:
                if page is None or page.is_closed():
                    if ctx:
                        try:
                            ctx.close()
                        except Exception:
                            pass
                    ctx = pw.chromium.launch_persistent_context(
                        str(ROOT / "browser_profile"), headless=False,
                        args=["--window-position=-32000,-32000",
                              "--disable-backgrounding-occluded-windows",
                              "--disable-renderer-backgrounding",
                              "--disable-background-timer-throttling"])
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    self.chat = None
                    page.wait_for_timeout(500)
                    set_window(False)
                if "show" in job:
                    set_window(job["show"])
                    cdp = ctx.new_cdp_session(page)
                    win = cdp.send("Browser.getWindowForTarget")["windowId"]
                    pos = 80 if job["show"] else -32000
                    cdp.send("Browser.setWindowBounds", {"windowId": win, "bounds": {
                        "left": pos, "top": 80, "width": 1100, "height": 800}})
                    cdp.detach()
                    set_window(job["show"])
                    continue
                answer = self.ask(page, job)
                self.results.put((job["chat"], answer, page.url, None))
            except Exception as e:
                self.chat = None
                self.results.put((job.get("chat"), None, None, str(e))) if "show" not in job else None

    def ask(self, page, job):
        prompt = job["prompt"]
        if self.chat != job["chat"]:
            page.goto(job["url"] or URL)
            solve(page)
            if job["url"]:
                page.wait_for_timeout(1500)
            last = job["last_user"]
            restored = last and last[:60] in page.inner_text("body")
            if job["recap"] and not restored:
                page.goto(URL)
                solve(page)
                prompt = (f"Earlier in our conversation:\n{job['recap']}\n\n"
                          f"My new message:\n{prompt}")
        box = page.locator("textarea:visible").first
        try:
            box.wait_for(timeout=20000)
        except Exception:
            raise RuntimeError("Prompt box not found. Google may be showing a "
                               "consent screen or CAPTCHA. Try again later.")
        before = Counter(page.inner_text("body").splitlines())
        page.evaluate(MARK)
        if job["files"]:
            inputs = page.locator("input[type=file]")
            if not inputs.count():
                raise RuntimeError("Upload control not found on the page.")
            inputs.first.set_input_files(job["files"])
            page.wait_for_timeout(2500)
        box.fill(prompt)
        box.press("Enter")
        self.chat = job["chat"]

        old, stable, start = "", 0, time.time()
        while time.time() - start < 180:
            page.wait_for_timeout(500)
            solve(page)
            seen = before.copy()
            new = []
            for line in page.inner_text("body").splitlines():
                if seen[line]:
                    seen[line] -= 1
                elif line.strip() and line.strip() not in prompt:
                    new.append(line)
            text = "\n".join(new)
            stable = stable + 1 if text == old and len(text) > 20 else 0
            old = text
            if stable >= 8:
                rich = page.evaluate(GRAB, prompt)
                return "\x01" + rich if rich.strip() else text
        if old:
            return old + "\n\n[Timed out: answer may be incomplete]"
        raise RuntimeError("No answer detected. Look at the browser window.")


class App:
    def __init__(self, root):
        self.root, self.files, self.chat, self.busy = root, [], None, False
        self.db = sqlite3.connect(ROOT / "workspace.db")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY, title TEXT, url TEXT);
            CREATE TABLE IF NOT EXISTS msgs(id INTEGER PRIMARY KEY, chat INT,
                role TEXT, text TEXT, files TEXT);""")
        self.browser = Browser()
        self.browser.start()

        root.title("AI Workspace")
        root.geometry("1000x680")
        side = ttk.Frame(root, padding=8)
        side.pack(side="left", fill="y")
        ttk.Button(side, text="+ New Chat", command=self.new_chat).pack(fill="x")
        self.list = tk.Listbox(side, width=30, exportselection=False)
        self.list.pack(fill="y", expand=True, pady=8)
        self.list.bind("<<ListboxSelect>>", self.select)

        main = ttk.Frame(root, padding=8)
        main.pack(side="left", fill="both", expand=True)
        bottom = ttk.Frame(main)
        bottom.pack(side="bottom", fill="x")
        self.status = ttk.Label(bottom, text="Ready")
        self.status.pack(anchor="w")
        self.entry = tk.Text(bottom, height=4, wrap="word")
        self.entry.pack(fill="x")
        self.entry.bind("<Control-Return>", lambda e: (self.send(), "break")[1])
        ttk.Button(bottom, text="Attach images", command=self.attach).pack(side="left")
        ttk.Button(bottom, text="Send (Ctrl+Enter)", command=self.send).pack(side="right")
        self.view = ScrolledText(main, wrap="word", state="disabled")
        self.view.pack(fill="both", expand=True)

        self.refresh()
        self.poll()

    def refresh(self):
        self.chats = self.db.execute("SELECT id,title FROM chats ORDER BY id DESC").fetchall()
        self.list.delete(0, "end")
        for _, title in self.chats:
            self.list.insert("end", title)

    def new_chat(self):
        with self.db:
            self.chat = self.db.execute("INSERT INTO chats(title) VALUES('New chat')").lastrowid
        self.files = []
        self.status.config(text="New chat")
        self.refresh()
        self.show()

    def select(self, _):
        if self.list.curselection():
            self.chat = self.chats[self.list.curselection()[0]][0]
            self.files = []
            self.show()

    def show(self):
        self.view.config(state="normal")
        self.view.delete("1.0", "end")
        for role, text, files in self.db.execute(
                "SELECT role,text,files FROM msgs WHERE chat=? ORDER BY id", (self.chat,)):
            names = "".join(f"\n[image: {Path(f).name}]" for f in json.loads(files))
            self.view.insert("end", f"{role}:\n{text}{names}\n\n")
        self.view.config(state="disabled")
        self.view.see("end")

    def attach(self):
        picked = filedialog.askopenfilenames(
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.gif")])
        self.files = list(picked)
        self.status.config(text=f"{len(self.files)} image(s) attached")

    def add(self, chat, role, text, files=()):
        with self.db:
            self.db.execute("INSERT INTO msgs(chat,role,text,files) VALUES(?,?,?,?)",
                            (chat, role, text, json.dumps(list(files))))

    def send(self):
        prompt = self.entry.get("1.0", "end").strip()
        if self.busy or not prompt:
            return
        if self.chat is None:
            files = self.files
            self.new_chat()
            self.files = files
        folder = ROOT / "attachments" / str(self.chat)
        folder.mkdir(parents=True, exist_ok=True)
        saved = []
        for f in self.files:
            target = folder / f"{time.time_ns()}_{Path(f).name}"
            shutil.copy2(f, target)
            saved.append(str(target))
        history = self.db.execute(
            "SELECT role,text FROM msgs WHERE chat=? ORDER BY id", (self.chat,)).fetchall()
        url = self.db.execute("SELECT url FROM chats WHERE id=?", (self.chat,)).fetchone()[0]
        last_user = next((t for r, t in reversed(history) if r == "You"), "")
        recap = "\n".join(f"{r}: {t[:600]}" for r, t in history[-6:])
        if not history:
            with self.db:
                self.db.execute("UPDATE chats SET title=? WHERE id=?",
                                (prompt[:35], self.chat))
            self.refresh()
        self.add(self.chat, "You", prompt, saved)
        self.browser.jobs.put(dict(chat=self.chat, prompt=prompt, files=saved,
                                   url=url, last_user=last_user, recap=recap))
        self.entry.delete("1.0", "end")
        self.files, self.busy = [], True
        self.status.config(text="Waiting for AI Mode...")
        self.show()

    def poll(self):
        try:
            chat, answer, url, error = self.browser.results.get_nowait()
            self.busy = False
            if error:
                self.status.config(text="Failed")
                messagebox.showerror("AI Workspace", error)
            else:
                self.add(chat, "AI Mode", answer)
                with self.db:
                    self.db.execute("UPDATE chats SET url=? WHERE id=?", (url, chat))
                self.status.config(text="Ready")
                self.show()
        except queue.Empty:
            pass
        self.root.after(300, self.poll)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
