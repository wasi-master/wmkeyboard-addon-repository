# A small Markdown to HTML converter: the parts of Markdown people write in
# notes and READMEs, not all of CommonMark.
#
# Blocks: # headings (and underlined ones), paragraphs, > quotes, - and 1.
# lists (nested by indenting, with [ ] and [x] tasks), ``` code blocks,
# | tables |, and --- rules.
# Inline: `code`, **bold**, *italic*, ~~struck~~, [links](url), ![pictures](url),
# <https://autolinks>, bare https:// addresses, \escapes, and a line ending in
# two spaces or a backslash for a line break.
#
# HTML written in the Markdown is shown as text, unless the user asks to keep
# it, and a link may only go to http, https, mailto, tel, ftp or a relative
# address: the page this makes can be opened in a browser without surprises.

import html
import re

# Lists and quotes inside lists and quotes, at most this deep; deeper is text.
MAX_DEPTH = 12

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*([^`\s]*)")
HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*")
CLOSING_HASHES = re.compile(r"(^|[ \t]+)#+[ \t]*$")
UNDERLINE = re.compile(r" {0,3}(=+|-+)[ \t]*")
RULE = re.compile(r" {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*")
QUOTE = re.compile(r" {0,3}> ?(.*)")
ITEM = re.compile(r"( {0,3})([-*+]|[0-9]{1,9}[.)])([ \t]+(.*))?")
TASK = re.compile(r"\[([ xX])\][ \t]+")
TABLE_RULE = re.compile(r" {0,3}\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*")
CELL_SPLIT = re.compile(r"(?<!\\)\|")

CODE_SPAN = re.compile(r"(`+)(.+?)\1", re.S)
ESCAPE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|<>~])")
AUTOLINK = re.compile(r"<((?:https?|mailto|ftp):[^\s<>]+)>")
IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]*)>?(?:\s+\"([^\"]*)\")?\s*\)")
LINK = re.compile(r"\[([^\]]+)\]\(\s*<?([^)\s>]*)>?(?:\s+\"([^\"]*)\")?\s*\)")
BARE_URL = re.compile(r"https?://[^\s<>\"']*[^\s<>\"'.,;:!?)\]*_~]")
STRONG = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|(?<![A-Za-z0-9_])__(?=\S)(.+?)(?<=\S)__(?![A-Za-z0-9_])")
EMPHASIS = re.compile(r"\*(?=[^\s*])(.+?)(?<=[^\s*])\*|(?<![A-Za-z0-9_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![A-Za-z0-9_])")
STRUCK = re.compile(r"~~(?=\S)(.+?)(?<=\S)~~")
SLOT = re.compile("\x02([0-9]+)\x03")
RAW_HTML = re.compile(r"<!--.*?-->|</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>|&(?:#[0-9]{1,7}|#[xX][0-9A-Fa-f]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});", re.S)
SCHEME = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*):")
SAFE_SCHEMES = ("http", "https", "mailto", "tel", "ftp")

# Stands for a hard line break until the text around it is escaped.
BREAK = "\x01"

# Whether tags and entities written in the Markdown go into the page as they
# are. Set by to_html; each conversion runs in a fresh interpreter.
keep_html = False


def text(s):
    """Text for the page: &, < and > escaped."""
    return html.escape(s, quote=False)


def attribute(s):
    """A value for inside an attribute's quotes."""
    return html.escape(s, quote=True)


def safe_url(url):
    """[url], or "#" when its scheme could run something (javascript:, data:)."""
    url = url.strip()
    m = SCHEME.match(url)
    if m and m.group(1).lower() not in SAFE_SCHEMES:
        return "#"
    return url


# ---- Inline -------------------------------------------------------------------


def inline(s):
    """One block's text as HTML."""
    slots = []

    def keep(markup):
        # Finished HTML is set aside behind a token, so later steps don't touch it.
        slots.append(markup)
        return "\x02" + str(len(slots) - 1) + "\x03"

    def code(m):
        body = m.group(2)
        if len(body) > 2 and body.startswith(" ") and body.endswith(" ") and body.strip():
            body = body[1:-1]
        return keep("<code>" + text(body) + "</code>")

    def image(m):
        title = ' title="' + attribute(m.group(3)) + '"' if m.group(3) else ""
        return keep('<img src="' + attribute(safe_url(m.group(2))) + '" alt="' + attribute(m.group(1)) + '"' + title + ">")

    def link(m):
        title = ' title="' + attribute(m.group(3)) + '"' if m.group(3) else ""
        return keep('<a href="' + attribute(safe_url(m.group(2))) + '"' + title + ">" + styled(text(m.group(1))) + "</a>")

    def address(m):
        url = m.group(1) if m.groups() else m.group(0)
        return keep('<a href="' + attribute(url) + '">' + text(url) + "</a>")

    s = CODE_SPAN.sub(code, s)
    s = ESCAPE.sub(lambda m: keep(text(m.group(1))), s)
    if keep_html:
        s = RAW_HTML.sub(lambda m: keep(m.group(0)), s)
    s = AUTOLINK.sub(address, s)
    s = IMAGE.sub(image, s)
    s = LINK.sub(link, s)
    s = BARE_URL.sub(address, s)
    s = styled(text(s)).replace(BREAK, "<br>")
    # A slot can hold another (a picture inside a link), so restore until none are left.
    for _ in range(4):
        if "\x02" not in s:
            break
        s = SLOT.sub(lambda m: slots[int(m.group(1))], s)
    return s


def styled(s):
    """Bold, italic and struck-through text, on text already escaped."""
    s = STRONG.sub(lambda m: "<strong>" + (m.group(1) or m.group(2)) + "</strong>", s)
    s = EMPHASIS.sub(lambda m: "<em>" + (m.group(1) or m.group(2)) + "</em>", s)
    return STRUCK.sub(lambda m: "<del>" + m.group(1) + "</del>", s)


def paragraph_text(lines):
    """A paragraph's lines joined, with a line break where a line ends in two spaces or a backslash."""
    out = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if i < len(lines) - 1:
            if line.endswith("  "):
                stripped = stripped + BREAK
            elif stripped.endswith("\\") and not stripped.endswith("\\\\"):
                stripped = stripped[:-1] + BREAK
        out.append(stripped)
    return "\n".join(out)


# ---- Blocks -------------------------------------------------------------------


def starts_block(line):
    """Whether [line] begins something other than paragraph text."""
    return bool(
        FENCE.match(line) or HEADING.fullmatch(line) or RULE.fullmatch(line)
        or QUOTE.match(line) or ITEM.fullmatch(line)
    )


def blocks(lines, depth=0):
    """[lines] as a list of HTML blocks."""
    out = []
    para = []
    n = len(lines)
    i = 0

    def flush():
        if para:
            out.append("<p>" + inline(paragraph_text(para)) + "</p>")
            del para[:]

    while i < n:
        line = lines[i]
        if not line.strip():
            flush()
            i += 1
            continue

        m = FENCE.match(line)
        if m:
            flush()
            i = code_block(lines, i, m, out)
            continue

        m = HEADING.fullmatch(line)
        if m:
            flush()
            level = len(m.group(1))
            title = CLOSING_HASHES.sub("", m.group(2) or "").strip()
            out.append("<h" + str(level) + ">" + inline(title) + "</h" + str(level) + ">")
            i += 1
            continue

        m = UNDERLINE.fullmatch(line)
        if m and para:
            # Text with === or --- under it is a heading.
            level = "1" if m.group(1)[0] == "=" else "2"
            out.append("<h" + level + ">" + inline(paragraph_text(para)) + "</h" + level + ">")
            del para[:]
            i += 1
            continue

        if RULE.fullmatch(line):
            flush()
            out.append("<hr>")
            i += 1
            continue

        if depth < MAX_DEPTH and QUOTE.match(line):
            flush()
            quoted = []
            while i < n and QUOTE.match(lines[i]):
                quoted.append(QUOTE.match(lines[i]).group(1))
                i += 1
            out.append("<blockquote>\n" + "\n".join(blocks(quoted, depth + 1)) + "\n</blockquote>")
            continue

        m = ITEM.fullmatch(line)
        # A list breaks into a paragraph only with a bullet or "1.", so "2024. A year" stays text.
        if depth < MAX_DEPTH and m and (not para or not m.group(2)[0].isdigit() or m.group(2)[:-1] == "1"):
            flush()
            i = list_block(lines, i, out, depth)
            continue

        if not para and "|" in line and i + 1 < n and "|" in lines[i + 1] and TABLE_RULE.fullmatch(lines[i + 1]):
            i = table_block(lines, i, out)
            continue

        para.append(line)
        i += 1
    flush()
    return out


def code_block(lines, i, m, out):
    """A ``` or ~~~ block, from line [i]. Returns the line after it."""
    fence = m.group(1)
    language = m.group(2)
    indent = len(lines[i]) - len(lines[i].lstrip(" "))
    closing = re.compile(" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*")
    body = []
    i += 1
    while i < len(lines) and not closing.fullmatch(lines[i]):
        line = lines[i]
        # Take away as much indent as the opening fence had.
        strip = min(indent, len(line) - len(line.lstrip(" ")))
        body.append(line[strip:])
        i += 1
    css = ' class="language-' + attribute(language) + '"' if language else ""
    out.append("<pre><code" + css + ">" + text("\n".join(body)) + ("\n" if body else "") + "</code></pre>")
    return i + 1


def marker_kind(marker):
    """What must stay the same for items to be one list: the bullet, or the "." or ")" after a number."""
    return marker[-1] if marker[0].isdigit() else marker


def list_block(lines, i, out, depth):
    """A list of items, from line [i]. Returns the line after it."""
    first = ITEM.fullmatch(lines[i])
    ordered = first.group(2)[0].isdigit()
    kind = marker_kind(first.group(2))
    items = []
    loose = False
    n = len(lines)
    while i < n:
        m = ITEM.fullmatch(lines[i])
        if not m or marker_kind(m.group(2)) != kind:
            break
        # The item's text starts here; lines indented this far belong to it.
        gap = len(m.group(3)) - len(m.group(4)) if m.group(3) else 1
        if gap > 4:
            gap = 1
        indent = len(m.group(1)) + len(m.group(2)) + gap
        body = [m.group(4) or ""]
        i += 1
        blank = False
        while i < n:
            line = lines[i]
            if not line.strip():
                blank = True
                body.append("")
                i += 1
                continue
            lead = len(line) - len(line.lstrip(" "))
            if lead >= indent:
                body.append(line[indent:])
                blank = False
                i += 1
                continue
            if blank or starts_block(line):
                break
            # A line that carries on the item's text without its indent.
            body.append(line.strip())
            i += 1
        while body and not body[-1].strip():
            body.pop()
        if "" in body:
            loose = True
        items.append(body)
        if blank:
            following = ITEM.fullmatch(lines[i]) if i < n else None
            if following and marker_kind(following.group(2)) == kind:
                loose = True
            else:
                break

    if ordered:
        start = int(first.group(2)[:-1])
        out.append("<ol>" if start == 1 else '<ol start="' + str(start) + '">')
    else:
        out.append("<ul>")
    for body in items:
        task = TASK.match(body[0])
        if task:
            body = [body[0][task.end():]] + body[1:]
        inner = blocks(body, depth + 1)
        if not loose:
            # A tight list's items hold their text without <p>.
            inner = [b[3:-4] if b.startswith("<p>") and b.endswith("</p>") else b for b in inner]
        if task:
            box = '<input type="checkbox" disabled' + (" checked" if task.group(1) != " " else "") + "> "
            if inner and inner[0].startswith("<p>"):
                inner[0] = "<p>" + box + inner[0][3:]
            else:
                inner = [box + (inner[0] if inner else "")] + inner[1:]
        out.append("<li>" + "\n".join(inner) + "</li>")
    out.append("</ol>" if ordered else "</ul>")
    return i


def cells(line):
    """A table row's cells: split on | (but not \\|), the outer pipes dropped."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in CELL_SPLIT.split(s)]


def table_block(lines, i, out):
    """A | table | with a |---| line under its header. Returns the line after it."""
    header = cells(lines[i])
    aligns = []
    for rule in cells(lines[i + 1]):
        if rule.startswith(":") and rule.endswith(":"):
            aligns.append(' style="text-align:center"')
        elif rule.endswith(":"):
            aligns.append(' style="text-align:right"')
        elif rule.startswith(":"):
            aligns.append(' style="text-align:left"')
        else:
            aligns.append("")
    while len(aligns) < len(header):
        aligns.append("")
    rows = ["<tr>" + "".join("<th" + aligns[k] + ">" + inline(c) + "</th>" for k, c in enumerate(header)) + "</tr>"]
    i += 2
    while i < len(lines) and lines[i].strip() and "|" in lines[i]:
        row = cells(lines[i])[:len(header)]
        row = row + [""] * (len(header) - len(row))
        rows.append("<tr>" + "".join("<td" + aligns[k] + ">" + inline(c) + "</td>" for k, c in enumerate(row)) + "</tr>")
        i += 1
    out.append("<table>\n<thead>\n" + rows[0] + "\n</thead>\n<tbody>\n" + "\n".join(rows[1:]) + "\n</tbody>\n</table>")
    return i


# ---- The page -----------------------------------------------------------------

STYLE = """body{max-width:46em;margin:2em auto;padding:0 1em;font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#222;background:#fff}
h1,h2,h3{line-height:1.25}
a{color:#0b57d0}
code,pre{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.9em;background:#f3f3f3;border-radius:4px}
code{padding:.1em .3em}
pre{padding:.8em 1em;overflow:auto}
pre code{padding:0;background:none}
blockquote{margin:1em 0;padding:0 1em;color:#555;border-left:4px solid #ddd}
table{border-collapse:collapse}
th,td{border:1px solid #ccc;padding:.3em .6em}
img{max-width:100%}
hr{border:0;border-top:1px solid #ccc}
@media (prefers-color-scheme:dark){body{color:#ddd;background:#121212}a{color:#8ab4f8}code,pre{background:#242424}blockquote{color:#aaa;border-color:#444}th,td,hr{border-color:#444}}
"""


def lines_of(source):
    """The file's lines, with one kind of line end and tabs as four spaces."""
    return source.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ").split("\n")


def title_of(body, fallback):
    """The first heading's text, for <title>; else [fallback]."""
    for block in body:
        if block.startswith("<h1>") or block.startswith("<h2>"):
            plain = re.sub(r"<[^>]+>", "", block).strip()
            if plain:
                return plain
    return text(fallback)


def to_html(source, fallback_title, page=True, style=True, html_tags=False):
    """[source] Markdown as HTML pieces to join: a whole page, or only the body when [page] is false.
    With [html_tags], tags written in the Markdown are kept rather than shown as text."""
    global keep_html
    keep_html = html_tags
    body = blocks(lines_of(source))
    if not page:
        return [b + "\n" for b in body]
    head = [
        "<!DOCTYPE html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n",
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n",
        "<title>" + title_of(body, fallback_title) + "</title>\n",
    ]
    if style:
        head.append("<style>\n" + STYLE + "</style>\n")
    head.append("</head>\n<body>\n")
    return head + [b + "\n" for b in body] + ["</body>\n</html>\n"]
