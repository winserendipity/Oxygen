"""Builds source lists from the data Google embeds in its page. Keep beside ai_workspace.py."""
import html, json, re

# thumbnail, size, size, full image, size, size, article address, headline, -, site
ENTRY = re.compile(r'"(https://encrypted-tbn\d\.gstatic\.com/images\?[^"]*)",\d+,\d+,"https://[^"]*",'
                   r'\d+,\d+,"(https?://[^"]*)","((?:\\.|[^"\\])*)",null,"([^"]*)"')
ITEM = re.compile(r'<p>\s*<a href="[^"]*">(?:(?!</a>)[\s\S])*</a>\s*</p>|<a href="[^"]*">(?:(?!</a>)[\s\S])*</a>|<p>[^<]{1,60}</p>')
RUN = re.compile(f"(?:(?:{ITEM.pattern})\\s*){{2,}}")


def unquote(text):
    try:
        return json.loads(f'"{text}"')
    except ValueError:
        return text


def key(text):
    return re.sub(r"\W", "", html.unescape(re.sub(r"<[^>]+>", "", text))).lower()


def sources(page):
    found = {}
    for thumb, url, title, site in ENTRY.findall(html.unescape(page)):
        title = html.unescape(unquote(title))
        found[key(title)] = (unquote(url), unquote(thumb), title, site)
    return found


def card(url, thumb, title, site):
    e = html.escape
    return (f'<figure><a href="{e(url)}"><img src="{e(thumb)}" referrerpolicy="no-referrer">'
            f"<span>{e(site.removeprefix('www.'))}</span><b>{e(title)}</b></a></figure>")


def cards(answer, page):
    """Swaps each run of bare source links for a row of picture cards."""
    found = sources(page)

    def row(run):
        items = [(m[0], key(m[0])) for m in ITEM.finditer(run[0])]
        match = lambda k: next((t for t in found if k == t or (len(t) >= 12 and k.endswith(t))), None)
        hits = list(dict.fromkeys(filter(None, (match(k) for _, k in items))))
        if not hits:
            return run[0]
        sites = "".join(key(v[3]) for v in found.values())
        kept = "".join(raw for raw, k in items if not match(k) and not (k and k in sites))
        return f'{kept}<div class="cards">{"".join(card(*found[k]) for k in hits)}</div>'

    # The source panel repeats the same articles as a list: drop it.
    answer = re.sub(r"<ul>(?:(?!</?ul>)[\s\S])*</ul>",
                    lambda m: "" if sum(k in key(m[0]) for k in found) >= 2 else m[0], answer)
    answer = RUN.sub(row, answer)
    # Do not list an article twice when it already has a picture entry.
    shown = {key(t) for t in re.findall(r"<figure><a [^>]*><img[^>]*><span>[^<]*</span><b>([^<]*)</b>", answer)}
    answer = re.sub(r'<figure class="extra">[\s\S]*?</figure>',
                    lambda m: "" if key(re.search(r"<b>([^<]*)</b>", m[0])[1]) in shown else m[0], answer)
    return answer.replace('<div class="cards"></div>', "")
