"""AI Workspace: a local chat organizer that drives Google AI Mode in a visible browser.

Setup:  pip install playwright
        playwright install chromium
Run:    python ai_workspace.py
"""
import html, json, queue, re, shutil, sqlite3, sys, threading, time, tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import previews

URL = "https://www.google.com/?udm=50"
# Status lines Google shows while working, and the label it adds when finished.
WAIT = re.compile(r"^(AI Mode is (thinking|working|searching|generating).*|(Thinking|Searching|Generating|Looking into it)[ .\u2026]*)$", re.I)
DONE = "AI Mode response is ready"
LABEL = re.compile(r"^(Looking|AI Mode (reply for|conversation:).*|AI Mode response is ready|Skip to previous prompt)$", re.I)
ROOT = Path.home() / "ai_workspace"
ROOT.mkdir(exist_ok=True)


def set_window(visible):
    """Windows only: a hidden window also leaves the taskbar."""
    if sys.platform != "win32":
        return []
    import ctypes, psutil
    from ctypes import wintypes
    profile = str(ROOT / "browser_profile")
    pids = {p.pid for p in psutil.process_iter(["cmdline"])
            if profile in " ".join(p.info["cmdline"] or [])}
    user32 = ctypes.windll.user32
    handles = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        pid, name = wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        user32.GetClassNameW(hwnd, name, 64)
        if (pid.value in pids and name.value == "Chrome_WidgetWin_1"
                and user32.GetWindowTextLengthW(hwnd)):
            user32.ShowWindow(hwnd, 5 if visible else 0)
            handles.append(hwnd)
        return True

    user32.EnumWindows(each, 0)
    return handles


MARK = """() => { window.__aw = new WeakMap(); const w = document.createTreeWalker(document.body, 4);
  for (let n; (n = w.nextNode()); ) window.__aw.set(n, n.textContent); }"""

# Rebuilds only the new part of the page as a small set of safe HTML tags.
GRAB = r"""([prompt, create]) => {
  const skip = 'script,style,noscript,svg,textarea,input,nav,header,footer,[role=navigation]';
  const esc = s => s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const hidden = e => { const s = getComputedStyle(e); return s.display == 'none' || s.visibility == 'hidden'; };
  const fresh = n => !window.__aw || window.__aw.get(n) !== n.textContent;
  const out = e => e.matches(skip) || /^\s*(show all|all items removed from context)\s*$/i.test(e.textContent) || (e.matches('button,[role=button]') && e.querySelector('svg,img')) || hidden(e) || (e.textContent.replace(/\s/g, '') == prompt.replace(/\s/g, ''));
  const size = e => out(e) ? 0 : [...e.childNodes].reduce((n, c) => n + (c.nodeType == 1 ? size(c)
    : c.nodeType == 3 && fresh(c) ? c.textContent.trim().length : 0), 0);
  let root = document.body;
  for (let total = size(root), next; (next = [...root.children].find(c => size(c) > total * .95)); ) root = next;
  const big = i => { const r = i.getBoundingClientRect(); return r.width >= 90 && r.height >= 60 && i.naturalWidth > 40; };
  const source = i => {
    if (/^(https:|data:image)/.test(i.src)) return i.src;
    try { const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight;
      c.getContext('2d').drawImage(i, 0, 0); return c.toDataURL(); } catch (x) { return ''; }
  };
  // A small box with one picture and a link becomes a preview card.
  const card = e => {
    const pics = [...e.querySelectorAll('img')].filter(big), r = e.getBoundingClientRect();
    if (pics.length != 1 || r.width > 380 || r.height > 440 || hidden(e)) return '';
    const a = e.querySelector('a[href^="http"]') || e.closest('a[href^="http"]');
    const lines = e.innerText.split('\n').map(x => x.trim()).filter(Boolean), src = source(pics[0]);
    if (!a || !src || !lines.length || lines.join('').length > 220) return '';
    const name = lines.length > 1 ? `<span>${esc(lines[0])}</span>` : '';
    return `<figure><a href="${esc(a.href)}"><img src="${esc(src)}">${name}<b>${esc(lines.slice(name ? 1 : 0).join(' '))}</b></a></figure>`;
  };
  const walk = e => {
    if (e.tagName == 'IMG') return create && big(e) && source(e) ? `<img class="made" src="${esc(source(e))}">` : '';
    const preview = e != root && card(e);
    if (preview) return preview;
    // Source lists lay an empty link over the text, with the headline as its label.
    const over = e.tagName == 'LI' && e.querySelector('a[href]');
    if (over && !over.innerText.trim() && /^https?:/.test(over.href)) {
      const parts = [], w = document.createTreeWalker(e, 4);
      while (w.nextNode()) { const x = w.currentNode.textContent.trim(); if (x) parts.push(x); }
      const label = (over.getAttribute('aria-label') || '').replace(/\.?\s*Opens in new tab\.?$/i, '').trim();
      const title = label || parts.find(x => x.length >= 20) || parts[0] || over.hostname;
      let at = parts.findIndex(x => title.startsWith(x.replace(/\s*(\.\.\.|…)$/, '')) && x.length >= 12);
      if (at < 0) at = Math.min(1, parts.length - 1);
      const site = parts.slice(0, at).join(' · '), about = parts.slice(at + 1).join(' ');
      return `<figure class="extra"><a href="${esc(over.href)}"><b>${esc(title)}</b><small>${esc(about)}</small><span>${esc(site || over.hostname)}</span></a></figure>`;
    }
    if (out(e)) return '';
    if (e.tagName == 'PRE') return size(e) ? `<pre>${esc(e.innerText)}</pre>` : '';
    const inner = [...e.childNodes].map(c => c.nodeType == 1 ? walk(c)
      : c.nodeType == 3 && fresh(c) ? esc(c.textContent) : '').join('');
    const t = e.tagName.toLowerCase(), s = getComputedStyle(e);
    if (t == 'br') return '<br>';
    if (!inner.trim() && !inner.includes('<img')) return inner ? ' ' : '';
    if (t == 'a' && /^https?:/.test(e.href)) return `<a href="${esc(e.href)}">${inner}</a>`;
    if (/^h[1-6]$/.test(t) || e.getAttribute('role') == 'heading') return `<h3>${inner}</h3>`;
    if ((t == 'ul' || t == 'ol') && inner.trim().startsWith('<figure')) return `<div class="cards">${inner}</div>`;
    if (['ul','ol','li','table','tr','td','th','pre','code'].includes(t)) return `<${t}>${inner}</${t}>`;
    if (+s.fontWeight >= 600 && +getComputedStyle(e.parentElement).fontWeight < 600) return `<strong>${inner}</strong>`;
    if (/mono/i.test(s.fontFamily) && s.display == 'inline') return `<code>${inner}</code>`;
    if (s.display == 'block' && !/<(p|h3|ul|ol|table|pre|figure|img)\b/.test(inner)) return `<p>${inner}</p>`;
    return inner;
  };
  return walk(root)
    .replace(/(?:<figure>(?:(?!<\/figure>)[\s\S])*<\/figure>\s*){2,}/g, '<div class="cards">$&</div>')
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
        "left": pos, "top": 80, "width": 1000, "height": 880}})
    cdp.detach()
    set_window(visible)


# True once a verification box has been answered.
SOLVED = """() => [...document.querySelectorAll('[name=g-recaptcha-response],[name=cf-turnstile-response]')]
  .some(e => e.value)"""


def blocked(page):
    """Spots a CAPTCHA page or an "I am human" box as soon as it is on screen."""
    try:
        if "/sorry/" in page.url or "consent.google." in page.url:
            return True
        for frame in page.frames:
            url = frame.url
            if (re.search(r"challenges\.cloudflare|turnstile|hcaptcha|recaptcha/(api2|enterprise)/(anchor|bframe)", url)
                    and "size=invisible" not in url):
                box = frame.frame_element().bounding_box()
                if box and box["width"] > 100 and box["height"] > 40 and frame.frame_element().is_visible():
                    return not page.evaluate(SOLVED)
        text = page.inner_text("body")
        return len(text) < 2000 and bool(re.search(
            r"i.?m not a robot|i am human|verify (that )?you.{0,10}human|unusual traffic", text, re.I))
    except Exception:
        return False  # the page is in the middle of loading


def captcha_box(page):
    """Where the CAPTCHA is inside the page: the picture challenge, else its dialog."""
    anchor = None
    for frame in page.frames:
        try:
            if re.search(r"recaptcha/(api2|enterprise)/bframe", frame.url):
                element = frame.frame_element()
                box = element.bounding_box()
                if element.is_visible() and box and box["y"] >= 0 and box["height"] > 200:
                    return box
            elif re.search(r"recaptcha/(api2|enterprise)/anchor", frame.url) and "size=invisible" not in frame.url:
                anchor = frame
        except Exception:
            pass
    if not anchor:
        return None
    try:
        if anchor.parent_frame != page.main_frame:  # the dialog is its own frame
            return anchor.parent_frame.frame_element().bounding_box()
        return anchor.frame_element().evaluate("""e => {
          let best = e;
          while (e.parentElement && e.parentElement !== document.body) {
            e = e.parentElement;
            const r = e.getBoundingClientRect();
            if (r.width > 600 || r.height > innerHeight) break;
            best = e;
          }
          const r = best.getBoundingClientRect();
          return {x: r.x, y: r.y, width: r.width, height: r.height};
        }""")
    except Exception:
        return None


def crop(page, box):
    """Windows only: trims the browser window to the box, hiding everything else."""
    handles = set_window(True)
    if not handles:
        return
    import ctypes
    from ctypes import wintypes
    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    user32.FindWindowExW.restype = wintypes.HWND
    user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    gdi32.CreateRectRgn.restype = wintypes.HANDLE
    try:  # measure in real pixels on scaled screens
        user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError, OSError):
        pass
    for hwnd in handles:
        if box is None:
            user32.SetWindowRgn(hwnd, None, True)
            user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 3)  # no longer on top
            continue
        view = user32.FindWindowExW(hwnd, None, "Chrome_RenderWidgetHostHWND", None)
        if not view:
            continue
        outer, inner = wintypes.RECT(), wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(outer))
        user32.GetWindowRect(view, ctypes.byref(inner))
        scale = page.evaluate("devicePixelRatio")
        x = inner.left - outer.left + round(box["x"] * scale)
        y = inner.top - outer.top + round(box["y"] * scale)
        w, h = round(box["width"] * scale), round(box["height"] * scale)
        user32.SetWindowRgn(hwnd, gdi32.CreateRectRgn(x, y, x + w, y + h), True)
        # Put the visible part in the middle of the screen, above Oxygen.
        left = max(0, (user32.GetSystemMetrics(0) - w) // 2) - x
        top = max(0, (user32.GetSystemMetrics(1) - h) // 2) - y
        user32.SetWindowPos(hwnd, -1, left, top, 0, 0, 1)


def solve(page):
    """Shows a small window while Google waits for the person. Returns True if it did."""
    if not blocked(page):
        return False
    place(page.context, page, True)
    page.bring_to_front()
    try:
        shown = None
        for _ in range(360):
            page.wait_for_timeout(500)
            box = captcha_box(page)
            if box and box != shown:  # follows the switch to the picture challenge
                crop(page, box)
                shown = box
            if not blocked(page):
                page.wait_for_timeout(2000)
                return True
        raise RuntimeError("The verification was not completed in time. Send your message again.")
    finally:
        if not page.is_closed():
            crop(page, None)
            place(page.context, page, False)


def menu(page, label, act):
    """Opens Google's + menu and runs act on the entry matching label."""
    item = page.get_by_text(re.compile(label, re.I)).locator("visible=true")
    named = page.get_by_role("button", name=re.compile(
        r"upload|attach|add|more input|input options|plus|\+", re.I)).locator("visible=true")
    buttons = [named.nth(n) for n in range(named.count())]
    # The + may have any label, so also try buttons at the lower left of the prompt box.
    area = page.locator("textarea:visible").first.bounding_box()
    every = page.locator("button:visible, [role=button]:visible")
    for n in range(every.count()):
        spot = every.nth(n).bounding_box()
        if (area and spot and area["x"] - 60 <= spot["x"] <= area["x"] + 80
                and area["y"] <= spot["y"] <= area["y"] + area["height"] + 100):
            buttons.insert(0, every.nth(n))
    for button in buttons:
        try:
            button.click(timeout=2000)
            item.first.wait_for(timeout=2000)
            act(item.first)
            return True
        except Exception:
            page.keyboard.press("Escape")
    return False


def upload(page, files):
    images = [f for f in files if Path(f).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif")]
    for group, label in ((images, "images?"), ([f for f in files if f not in images], "files?")):
        if not group:
            continue

        def choose(item):
            with page.expect_file_chooser(timeout=5000) as chooser:
                item.click(timeout=2000)
            chooser.value.set_files(group)

        if not menu(page, r"^\s*(add|upload)\s+(an\s+)?" + label + r"\s*$", choose):
            raise RuntimeError("Could not attach through Google's + menu, so nothing was sent.")
        page.wait_for_timeout(3000)


def download_buttons(page):
    return page.get_by_role("button", name=re.compile(r"download", re.I)).or_(
        page.locator('a[download], [aria-label*="download" i], [title*="download" i]'))


def add_files(page, chat, rich, text, had):
    """Downloads files AI Mode made in this reply and adds a card for each."""
    buttons = download_buttons(page)
    if re.search(r"here(.s| is| are) your .{0,20}(file|pdf|document)", text, re.I):
        for _ in range(60):  # the file can arrive after the words do
            if buttons.count() > had:
                break
            page.wait_for_timeout(500)
    folder, cards, seen = ROOT / "attachments" / str(chat), "", set()
    for n in range(had, buttons.count()):
        try:
            with page.expect_download(timeout=15000) as info:
                buttons.nth(n).click(timeout=2000)
            name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", info.value.suggested_filename).strip(". ")
            if not name or name in seen:
                continue
            folder.mkdir(parents=True, exist_ok=True)
            info.value.save_as(folder / name)
        except Exception:
            page.keyboard.press("Escape")
            continue
        seen.add(name)
        e = html.escape
        cards += (f'<div class="file" data-chat="{chat}" data-name="{e(name)}"><div><b>{e(Path(name).stem)}</b>'
                  f'<span>{e(Path(name).suffix[1:].upper() or "FILE")}</span></div>'
                  '<button class="get" aria-label="Download">\u2913</button></div>')
    if not cards:
        return rich
    marked, count = re.subn(r"(<p>[^<]*here(?:.s| is| are) your [^<]*</p>)",
                            lambda m: m[1] + cards, rich, count=1, flags=re.I)
    return marked if count else rich + cards


class Browser(threading.Thread):
    """Playwright must stay on one thread, so all browser work happens here."""

    def __init__(self):
        super().__init__(daemon=True)
        self.jobs, self.results = queue.Queue(), queue.Queue()
        self.chat = None  # chat currently open in the browser
        self.partial, self.fresh = "", False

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
                if "warm" in job:
                    page.goto(URL)
                    self.fresh = True
                    continue
                answer = self.ask(page, job)
                self.results.put((job["chat"], answer, page.url, None))
            except Exception as e:
                self.chat = None
                self.results.put((job.get("chat"), None, None, str(e))) if "show" not in job and "warm" not in job else None

    def ask(self, page, job):
        prompt = job["prompt"]
        self.partial = ""
        fresh, self.fresh = self.fresh, False
        if self.chat != job["chat"]:
            if job["url"] or not fresh:
                page.goto(job["url"] or URL)
            solve(page)
            if job["url"]:
                for _ in range(10):  # continue as soon as the old thread is back
                    if job["last_user"][:60] in page.inner_text("body"):
                        break
                    page.wait_for_timeout(200)
            last = job["last_user"]
            restored = last and last[:60] in page.inner_text("body")
            if job["recap"] and not restored:
                page.goto(URL)
                solve(page)
                prompt = (f"Earlier in our conversation:\n{job['recap']}\n\n"
                          f"My new message:\n{prompt}")
        box = page.locator("textarea:visible").first
        for _ in range(40):  # check for verification while the page loads
            solve(page)
            if box.count():
                break
            page.wait_for_timeout(500)
        else:
            raise RuntimeError("Prompt box not found. Google's page may not have loaded.")
        before = Counter(page.inner_text("body").splitlines())
        page.evaluate(MARK)
        had_files = download_buttons(page).count()
        if job["files"]:
            upload(page, job["files"])
        create = job.get("create")
        if create and not menu(page, r"^\s*create images?\s*$", lambda item: item.click(timeout=2000)):
            raise RuntimeError("Create images is not available. Google may require a signed-in account.")
        pictures = "() => [...document.images].filter(i => i.naturalWidth > 200).length"
        had = page.evaluate(pictures)
        page.evaluate("""done => document.querySelectorAll('[aria-live]').forEach(e => {
          if (e.textContent.trim() === done) e.textContent = ''; })""", DONE)
        box.fill(prompt)
        box.press("Enter")
        self.chat = job["chat"]

        old, stable, start, shown = "", 0, time.time(), False
        while time.time() - start < 180:
            page.wait_for_timeout(300)
            if solve(page):
                # Verification can throw the question away; if so, send it once more.
                if prompt[:60] not in page.inner_text("body") and not job.get("retried"):
                    job["retried"], self.chat = True, None
                    return self.ask(page, job)
                start = time.time()
            seen = before.copy()
            new = []
            for line in page.inner_text("body").splitlines():
                if seen[line]:
                    seen[line] -= 1
                elif line.strip() and line.strip() not in prompt:
                    new.append(line)
            done = page.evaluate("""done => [...document.querySelectorAll('[aria-live]')]
                .some(e => e.textContent.trim() === done)""", DONE)
            waiting = any(WAIT.match(line.strip()) for line in new)
            text = "\n".join(l for l in new
                             if not WAIT.match(l.strip()) and not LABEL.match(l.strip()))
            stable = stable + 1 if text and text == old else 0
            old = text
            self.partial = text  # shown in Oxygen while Google is still writing
            # A hidden window can stall on some PCs, so show it after a long wait.
            if not shown and not done and time.time() - start > 60:
                place(page.context, page, True)
                shown = True
            drawn = create and page.evaluate(pictures) > had + len(job["files"])
            if (not create and done and stable >= 1) or (not waiting and stable >= 14 and len(text) > 10
                                                         and not create) or (drawn and stable >= 8):
                if shown:
                    place(page.context, page, False)
                rich = page.evaluate(GRAB, [prompt, bool(create)])
                if not rich.strip():
                    return text
                source = page.content()
                (ROOT / "last_page.html").unlink(missing_ok=True)  # left by older versions
                return add_files(page, job["chat"], previews.cards("\x01" + rich, source), text, had_files)
        if old:
            if shown:
                place(page.context, page, False)
            return old + "\n\n[Timed out: answer may be incomplete]"
        raise RuntimeError("Google did not return an answer. Check the internet connection, "
                           "look at the browser window, then send again.")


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
