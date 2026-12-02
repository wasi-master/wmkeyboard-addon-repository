# Tests for Markdown to HTML, run by tools/test_plugins.py under wmpy.

import base64
import json

import main
import markdown


def body(source):
    """The HTML for [source], without the page around it."""
    return "".join(markdown.to_html(source, "x", page=False))


def request(text, **options):
    return {"id": "html", "to": "html", "options": options, "name": "notes.md", "stem": "notes",
            "extension": "md", "mime": "text/markdown", "size": len(text), "text": text}


def saved(reply):
    assert len(json.dumps({"value": reply})) < 100000, "reply too long"
    if "text" in reply:
        return reply["text"]
    return base64.b64decode(reply["data"]).decode("utf-8")


def test_headings_and_paragraphs():
    assert body("# Title #\n\nSome *text*\non two lines.\n\n### C#") == \
        "<h1>Title</h1>\n<p>Some <em>text</em>\non two lines.</p>\n<h3>C#</h3>\n"
    assert body("Big\n===\nSmall\n---\n") == "<h1>Big</h1>\n<h2>Small</h2>\n"
    assert body("#hashtag") == "<p>#hashtag</p>\n"


def test_inline():
    got = body("**bold** __also__ *it* _it_ ~~gone~~ `a <b>` snake_case_name 2 * 3 * 4")
    assert got == ("<p><strong>bold</strong> <strong>also</strong> <em>it</em> <em>it</em> <del>gone</del> "
                   "<code>a &lt;b&gt;</code> snake_case_name 2 * 3 * 4</p>\n"), got


def test_links_and_pictures():
    got = body('[site](https://example.com "Home") ![cat](cat.png) <https://a.b/c> see https://x.org/p.')
    assert got == ('<p><a href="https://example.com" title="Home">site</a> <img src="cat.png" alt="cat"> '
                   '<a href="https://a.b/c">https://a.b/c</a> see <a href="https://x.org/p">https://x.org/p</a>.</p>\n'), got
    assert body("[x](javascript:alert(1))") == '<p><a href="#">x</a>)</p>\n'
    assert body("![x](data:image/svg+xml,abc)") == '<p><img src="#" alt="x"></p>\n'
    assert body("[![a](i.png)](https://e.com)") == '<p><a href="https://e.com"><img src="i.png" alt="a"></a></p>\n'
    assert body("[under_score](https://e.com/a_b_c)") == '<p><a href="https://e.com/a_b_c">under_score</a></p>\n'


def test_html_is_shown_as_text():
    assert body("<script>alert(1)</script> & co") == "<p>&lt;script&gt;alert(1)&lt;/script&gt; &amp; co</p>\n"


def test_html_can_be_kept():
    got = "".join(markdown.to_html('<div align="center">\n<img src="i.png">\n</div>\n\nA&nbsp;b <b>x</b> < 3', "x", page=False, html_tags=True))
    assert got == '<p><div align="center">\n<img src="i.png">\n</div></p>\n<p>A&nbsp;b <b>x</b> &lt; 3</p>\n', got
    assert body("<b>x</b>") == "<p>&lt;b&gt;x&lt;/b&gt;</p>\n"


def test_escapes_and_breaks():
    assert body("\\*not italic\\*") == "<p>*not italic*</p>\n"
    assert body("one  \ntwo\\\nthree") == "<p>one<br>\ntwo<br>\nthree</p>\n"


def test_code_blocks():
    got = body("```python\nif a < b:\n    pass\n```\nafter")
    assert got == '<pre><code class="language-python">if a &lt; b:\n    pass\n</code></pre>\n<p>after</p>\n', got
    assert body("~~~\n# not a heading\n~~~") == "<pre><code># not a heading\n</code></pre>\n"


def test_lists():
    got = body("- one\n- two\n  - inner\n- three\n\n1. a\n2. b\n\n3) c")
    assert got == ("<ul>\n<li>one</li>\n<li>two\n<ul>\n<li>inner</li>\n</ul></li>\n<li>three</li>\n</ul>\n"
                   "<ol>\n<li>a</li>\n<li>b</li>\n</ol>\n<ol start=\"3\">\n<li>c</li>\n</ol>\n"), got


def test_loose_list_and_tasks():
    got = body("- a\n\n- b\n")
    assert got == "<ul>\n<li><p>a</p></li>\n<li><p>b</p></li>\n</ul>\n", got
    got = body("- [ ] todo\n- [x] done")
    assert got == ('<ul>\n<li><input type="checkbox" disabled> todo</li>\n'
                   '<li><input type="checkbox" disabled checked> done</li>\n</ul>\n'), got


def test_a_year_is_not_a_list():
    assert body("It was\n2024. A year.") == "<p>It was\n2024. A year.</p>\n"


def test_quote_and_rule():
    assert body("> quoted *text*\n> - item\n\n***") == \
        "<blockquote>\n<p>quoted <em>text</em></p>\n<ul>\n<li>item</li>\n</ul>\n</blockquote>\n<hr>\n"


def test_table():
    got = body("| Name | Qty |\n|:-----|----:|\n| Tea | 2 |\n| A \\| B |")
    assert got == ('<table>\n<thead>\n<tr><th style="text-align:left">Name</th><th style="text-align:right">Qty</th></tr>\n'
                   '</thead>\n<tbody>\n<tr><td style="text-align:left">Tea</td><td style="text-align:right">2</td></tr>\n'
                   '<tr><td style="text-align:left">A | B</td><td style="text-align:right"></td></tr>\n</tbody>\n</table>\n'), got


def test_whole_page():
    html = saved(main.to_html(request("Intro\n\n# My *notes*\n", page=True, style=True)))
    assert html.startswith("<!DOCTYPE html>\n<html>\n<head>\n<meta charset=\"utf-8\">"), html[:80]
    assert "<title>My notes</title>" in html and "<style>" in html and html.endswith("</body>\n</html>\n")
    plain = saved(main.to_html(request("text", page=True, style=False)))
    assert "<title>notes</title>" in plain and "<style>" not in plain


def test_body_only():
    assert saved(main.to_html(request("# Hi", page=False, style=True))) == "<h1>Hi</h1>\n"


def test_refusals():
    for r, words in ((request("  \n"), "empty"),
                     ({"id": "html", "to": "html", "options": {}, "name": "big.md", "stem": "big", "size": 90000}, "32 KB")):
        try:
            main.to_html(r)
            raise AssertionError("not refused")
        except ValueError as e:
            assert words in str(e), str(e)


def test_a_long_file_fits():
    text = ("## Section\n\nSome **bold** text with a [link](https://example.com/page) and `code`.\n\n"
            "- one\n- two\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n") * 230
    assert len(text.encode("utf-8")) <= 32768
    html = saved(main.to_html(request(text, page=True, style=True)))
    assert html.count("<h2>Section</h2>") == 230
