# Markdown to HTML: a Markdown file as a web page, for a browser, an email or
# a website. The converting is in markdown.py; this file reads the options.

from wm import plugin

import markdown
from reply import text_reply


@plugin.provider("convert", "html")
def to_html(request):
    if "text" not in request:
        if "data" in request:
            raise ValueError(request["name"] + " is not a text file")
        raise ValueError("This converter reads files of 32 KB or less")
    if not request["text"].strip():
        raise ValueError("The file is empty")
    options = request.get("options", {})
    parts = markdown.to_html(
        request["text"],
        request["stem"],
        page=options.get("page", True),
        style=options.get("style", True),
        html_tags=options.get("html", False),
    )
    return text_reply(parts, too_big="The page would be too big; this converter makes pages of about 70 KB at most")
