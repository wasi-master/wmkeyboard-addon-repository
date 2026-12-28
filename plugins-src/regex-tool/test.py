# Tests for Regex, run by tools/test_plugins.py under wmpy: the engine on its
# own, then the panel driven as the keyboard drives it, with the phone's
# answers mocked. The engine's rules were also compared with CPython's `re` on
# random patterns; the cases here are the ones worth keeping in sight.

import json

import explain
import library
import rx


def expect(got, want, what):
    assert got == want, what + ": got " + json.dumps(got) + ", want " + json.dumps(want)


def found(pattern, text, flags=""):
    s = rx.Pattern(pattern, flags).search(text)
    assert not s.stopped, pattern + " was stopped"
    return [[s.text(span) for span in m.spans] for m in s.matches]


def whole(pattern, text, flags=""):
    return [m[0] for m in found(pattern, text, flags)]


def bad(pattern, flags=""):
    try:
        rx.Pattern(pattern, flags)
    except rx.Bad as e:
        return e.message, e.at
    return None


# MARK: - matching

def test_matching():
    expect(found(r"(\d{4})-(\d\d)", "2026-03 and 2027-11"), [["2026-03", "2026", "03"], ["2027-11", "2027", "11"]], "groups")
    expect(whole("a*", "baac"), ["", "aa", "", ""], "empty matches, as finditer gives them")
    expect(whole("a+?", "aaa"), ["a", "a", "a"], "lazy")
    expect(whole(r"<.+?>", "<b>x</b>"), ["<b>", "</b>"], "lazy up to a character")
    expect(whole("a{2,3}", "aaaaaaa"), ["aaa", "aaa"], "counted")
    expect(whole("(?:ab)+", "ababxab"), ["abab", "ab"], "a repeated group")
    expect(found("(a|b)+", "abb"), [["abb", "b"]], "a group keeps its last turn")
    expect(found("(a)|(b)", "ab"), [["a", "a", None], ["b", None, "b"]], "a group that took no part")
    expect(whole("(?:a*)*b", "aab"), ["aab"], "a loop round something empty ends")
    expect(whole(r"^\w+$", "one\ntwo", "m"), ["one", "two"], "multiline")
    expect(whole(r"^\w+$", "one\ntwo"), [], "without multiline")
    expect(whole(r"\w+$", "one\n"), ["one"], "$ before a last line end")
    expect(whole(r"\w+\Z", "one\n"), [], "\\Z is the very end")
    expect(whole("a.b", "a\nb", "s"), ["a\nb"], "dot takes line ends")
    expect(whole("STRASSE|é", "Strasse É", "i"), ["Strasse", "É"], "ignore case")
    expect(whole("s", "sSſ", "i"), ["s", "S", "ſ"], "the long s is an s")
    expect(whole("σ", "ςΣ", "i"), ["ς", "Σ"], "both sigmas")
    expect(whole("(?i:a)b", "AbAB"), ["Ab"], "a flag for a part")
    expect(whole("(?i)ab", "AB"), ["AB"], "a flag at the start")
    expect(whole("a b # c", "ab", "x"), ["ab"], "verbose")
    expect(whole(r"\w+", "né ab", "a"), ["n", "ab"], "ASCII only")
    expect(whole(r"(\w)\1", "aabbc"), ["aa", "bb"], "back reference")
    expect(whole(r"(?P<q>['\"]).*?(?P=q)", "'a' \"b'\""), ["'a'", "\"b'\""], "named back reference")
    expect(whole(r"(?<q>\w)\k<q>", "xaab"), ["aa"], "other engines' spelling of names")
    expect(whole(r"\w+(?=!)", "hey you!"), ["you"], "look-ahead")
    expect(whole(r"\b\w+\b(?!!)", "hey you!"), ["hey"], "negative look-ahead")
    expect(whole(r"(?<=\$)\d+", "$15 16"), ["15"], "look-behind")
    expect(whole(r"(?<!\$)\b\d+", "$15 16"), ["16"], "negative look-behind")
    expect(whole("(?>a+)ab", "aaab"), [], "an atomic group gives nothing back")
    expect(whole("a++b|c", "aabc"), ["aab", "c"], "possessive")
    expect(whole(r"(<)?a(?(1)>|!)", "<a> a! a>"), ["<a>", "a!"], "conditional")
    expect(whole("[^a-c]+", "abcxyz"), ["xyz"], "negated set")
    expect(whole("[]a]+", "a]b"), ["a]"], "a ] first in a set")
    expect(whole(r"[\d-]+", "1-2"), ["1-2"], "a - last in a set")
    expect(whole("x{,2}y", "xxxy"), ["xxy"], "{,2}")
    expect(whole("a{b", "a{b"), ["a{b"], "a brace that is only a brace")
    expect(whole(r"\x41\u0042\n", "AB\n"), ["AB\n"], "codes")


def test_text_as_python_counts_it():
    # The keyboard's interpreter has one character per letter drawn; Python has one per code point.
    expect(len(whole(".", "কি")), 2, "a letter and its vowel sign")
    expect(whole("কি+", "কিক"), ["কি"], "Bengali")
    expect(whole(r"\w+", "কিক"), ["ক", "ক"], "a vowel sign is no \\w in Python")
    expect(len(whole(".", "👍🏽")), 2, "an emoji and its skin tone")
    expect(whole(r"\d+", "১২৩ 45"), ["১২৩", "45"], "digits of any language")


def test_mistakes():
    expect(list(bad("(a")), ["missing ), unterminated subpattern", 0], "open group")
    expect(list(bad("a)")), ["unbalanced parenthesis", 1], "close too many")
    expect(list(bad("ab[c")), ["unterminated character set", 2], "open set")
    expect(list(bad("*a")), ["nothing to repeat", 0], "a repeat of nothing")
    expect(list(bad("a**")), ["multiple repeat", 2], "a repeat of a repeat")
    expect(list(bad("[z-a]")), ["bad character range z-a", 1], "a range backwards")
    expect(list(bad(r"a\p{L}")), ["bad escape \\p", 1], "\\p")
    expect(list(bad("(?<=a+)b")), ["look-behind requires fixed-width pattern", 0], "look-behind of any length")
    expect(list(bad(r"\1")), ["invalid group reference 1", 0], "no such group")
    expect(list(bad("(?P<a>.)(?P<a>.)")), ["redefinition of group name 'a' as group 2; was group 1", 8], "a name twice")
    expect(bad("a{3,2}") is None, False, "a range of times backwards")
    expect(bad("a\\") is None, False, "a lone backslash")
    expect(bad("((((a{99}){99}){99}){99})") is None, False, "a pattern that would grow without end")
    expect(bad("(?:(?:(?:(?:(?:){99}){99}){99}){99}){99}") is None, False, "one that grows without a step")
    expect(bad("(" * 60 + ")" * 60) is None, False, "too deep")


# MARK: - patterns that never end

SLOW = [("(a+)+b", "a" * 60), ("(a|a)*b", "a" * 60), ("(.*)*x", "a" * 200), (r"^(\w+\s?)*$", "aaaa " * 40 + "!"),
        ("(?:a?){30}a{30}b", "a" * 30), (r"(x+x+)+y", "x" * 50), ("(?=(a+)+b)", "a" * 60), (".*.*.*.*!", "a" * 3000)]


def test_slow_patterns_stop():
    for pattern, text in SLOW:
        s = rx.Pattern(pattern).search(text)
        assert s.stopped, pattern + " should have been stopped"


# MARK: - replacing

def test_replacing():
    def sub(pattern, to, text, flags=""):
        p = rx.Pattern(pattern, flags)
        return rx.replace(p.search(text), rx.template(to, p))

    expect(sub(r"(\d+)-(\d+)", "$2/$1", "1-2, 3-4"), "2/1, 4/3", "$1")
    expect(sub(r"(\d+)-(\d+)", r"\2/\1", "1-2"), "2/1", "\\1")
    expect(sub(r"(?P<y>\d+)", "${y}!", "7"), "7!", "${name}")
    expect(sub(r"(?P<y>\d+)", r"\g<y>\g<0>", "7"), "77", "\\g")
    expect(sub(r"(\d)", "${1}0", "7"), "70", "${1}")
    expect(sub(r"(\d)", "$10", "7"), "70", "$10 is group 1 when there are not ten")
    expect(sub("a", "$$&", "a"), "$&", "$$")
    expect(sub("a", "<$&>", "aba"), "<a>b<a>", "$&")
    expect(sub("a", r"\n\\", "a"), "\n\\", "escapes")
    expect(sub("(a)|b", "[$1]", "ab"), "[a][]", "a group that took no part is empty")
    expect(sub("x*", "-", "abxd"), "-a-b--d-", "between characters, as re.sub does")
    expect(sub("a", "", "banana"), "bnn", "nothing takes it out")
    for wrong in ("$2", "${nope}", r"\2", r"\g<nope>"):
        try:
            sub("(a)", wrong, "a")
        except rx.Bad:
            continue
        assert False, wrong + " should be refused"
    expect(whole(rx.escape("1+1=2? (a|b)\n[x]"), "1+1=2? (a|b)\n[x]"), ["1+1=2? (a|b)\n[x]"], "escaped text finds itself")


# MARK: - what the pages list

def test_common_patterns():
    for name, pattern, flags, replacement, _, example in library.PATTERNS:
        p = rx.Pattern(pattern, flags)
        rx.template(replacement, p)
        expect(whole(pattern, example, flags), [example], name)
    ip = [p for n, p, f, r, w, e in library.PATTERNS if n == "IPv4 address"][0]
    expect(whole(ip, "256.1.1.1 1.2.3"), [], "not an address")


def test_syntax_list():
    for heading, rows in library.SYNTAX:
        for piece, _ in rows:
            if heading == "In a replacement":
                rx.template(piece, rx.Pattern("(?P<name>a)"))
                continue
            if heading == "How many":
                piece = "a" + piece
            if piece in (r"\1", "(?P=name)", "(?(1)a|b)"):
                piece = "(?P<name>a)" + piece
            expect(bad(piece), None, heading + " " + piece)
    expect([r[0] for h, rows in library.look_up("lazy few") for r in rows], [], "every word has to be there")
    assert library.look_up("digit")[0][1][0][0] == r"\d", "digit finds \\d"
    expect(library.look_up(" "), library.SYNTAX, "nothing typed shows it all")


def test_explaining():
    def lines(pattern, flags=""):
        return ["  " * d + s + " = " + w for d, s, w in explain.parts(rx.Pattern(pattern, flags))]

    expect(lines(r"^(?P<y>\d{4})-(foo|b+)?$"), [
        "^ = The start of the text",
        "(?P<y>\\d{4}) = Group 1 (y), kept",
        "  \\d{4} = A digit, exactly 4 times",
        "- = “-”",
        "(foo|b+)? = Group 2, kept, optional, one of 2 choices",
        "  foo = “foo”",
        "  b+ = “b”, once or more",
        "$ = The end of the text, or just before a last line end",
    ], "a pattern in words")
    expect(lines(r"[^\W\d_]", ""), ["[^\\W\\d_] = A letter, digit or _ except a digit, “_”"], "a set said the other way round")
    expect(lines("ab", "i"), ["ab = “ab” in any case"], "ignore case")
    assert len(lines("(a)" * 90)) == explain.MOST_PARTS, "a long one is cut"
    for _, pattern, flags, _, _, _ in library.PATTERNS:
        assert lines(pattern, flags), pattern


# MARK: - the panel

def walk(node, out):
    if isinstance(node, dict):
        out.append(node)
        for value in node.values():
            walk(value, out)
    elif isinstance(node, list):
        for value in node:
            walk(value, out)
    return out


def widgets(r, kind=None):
    return [w for w in walk(r["ui"], []) if "type" in w and (kind is None or w["type"] == kind)]


def texts(r):
    out = []
    for w in widgets(r):
        for k in ("text", "title", "label", "subtitle", "trailing"):
            if isinstance(w.get(k), str):
                out.append(w[k])
    return " | ".join(out)


def by_id(r, wid):
    for w in widgets(r):
        if w.get("id") == wid:
            return w
    return None


def ok(r, what):
    assert r["ok"], what + ": " + json.dumps(r.get("error"))
    return r


class Panel:
    def __init__(self, **mock):
        answers = {"ui.toast": None, "clipboard.set": None, "field.insert": None, "field.delete": None}
        answers.update(mock)
        self.s = plugin_test.session(mock=answers)
        ok(self.s["load"](), "load")
        self.r = ok(self.s["event"]({"type": "open"}), "open")

    def send(self, kind, wid, value=None):
        e = {"type": kind, "id": wid}
        if value is not None:
            e["value"] = value
        self.r = ok(self.s["event"](e), kind + " " + wid)
        return self.r

    def tap(self, wid):
        return self.send("click", wid)

    def type(self, wid, text):
        return self.send("change", wid, text)

    def page(self, name):
        return self.send("change", "page", name)

    def calls(self, op):
        return [c["args"] for c in self.s["calls"]() if c["op"] == op]

    def said(self):
        return [c["text"] for c in self.calls("ui.toast")]


def test_panel_matches():
    p = Panel()
    p.type("text", "a_b 12 *x* `34`")
    p.type("pattern", r"(\d)(\d)|q")
    assert "2 matches" in texts(p.r), texts(p.r)
    marks = widgets(p.r, "markdown")
    expect(marks[0]["text"], "a`_`b **⟦12⟧** `*`x`*` **`****⟦34⟧****`**", "matches in bold, and the text's own marks kept")
    row = by_id(p.r, "m0")
    expect([row["title"], row["subtitle"], row["trailing"]], ["12", "1: 1 · 2: 2", "4 to 6"], "a match's row")
    p.tap("m0")
    expect([w["text"] for w in widgets(p.r, "output")], ["12", "1", "2"], "a match's page")
    p.tap("next")
    expect([w["text"] for w in widgets(p.r, "output")][0], "34", "the next match")
    p.tap("back")
    p.send("change", "flags", ["i"])
    p.type("pattern", "(a")
    assert "at character 1" in texts(p.r) and "never closed" in texts(p.r), texts(p.r)
    p.type("pattern", "zzz")
    assert "No match" in texts(p.r)


def test_panel_survives_a_slow_pattern():
    p = Panel()
    p.type("text", "a" * 60)
    p.type("pattern", "(a+)+b")
    assert "Stopped" in texts(p.r), texts(p.r)
    p.page("Replace")
    assert "nothing is replaced" in texts(p.r)
    p.type("pattern", "a+")
    assert "1 match" in texts(p.r)


def test_panel_replaces():
    p = Panel()
    p.type("text", "2026-03-14")
    p.type("pattern", r"(\d+)-(\d+)-(\d+)")
    p.page("Replace")
    p.type("replacement", "$3.$2.$1")
    expect(by_id(p.r, "result")["text"], "14.03.2026", "the result")
    p.type("replacement", "$4")
    assert "There is no group 4." in texts(p.r)
    p.type("pattern", "")
    p.type("text", "x" * 3000)
    p.type("pattern", "x")
    p.type("replacement", "yy")
    shown = by_id(p.r, "result")
    assert not shown["copyable"] and not shown["insertable"], "a cut result isn't copied"
    p.tap("copy-result")
    expect(p.calls("clipboard.set")[-1]["text"], "yy" * 3000, "all of it is copied")


def test_field_text():
    p = Panel(**{"field.selection": "", "field.before": "one 1", "field.after": " two 2"})
    p.type("pattern", r"\d")
    p.tap("take")
    assert "2 matches" in texts(p.r)
    assert "one 1" not in json.dumps(p.s["storage"]()), "the app's text is not saved"
    p.page("Replace")
    p.type("replacement", "#")
    p.tap("put-back")
    expect(p.calls("field.delete")[-1], {"before": 5, "after": 6}, "the old text goes")
    expect(p.calls("field.insert")[-1]["text"], "one # two #", "the new text comes")
    assert by_id(p.r, "put-back") is None, "once"


def test_field_selection():
    p = Panel(**{"field.selection": "pick 7"})
    p.type("pattern", r"\d")
    p.tap("take")
    p.page("Replace")
    p.tap("put-back")
    expect(p.calls("field.delete"), [], "typing over a selection replaces it")
    expect(p.calls("field.insert")[-1]["text"], "pick ", "the selection's new text")


def test_building():
    p = Panel()
    p.page("Build")
    p.send("press", "k:Characters", r"\d")
    p.send("press", "k:How many", "+")
    p.type("literal", "a.b")
    p.tap("add-literal")
    expect(by_id(p.r, "pattern")["type"], "input", "the pattern is on top")
    p.tap("copy-pattern")
    expect(p.calls("clipboard.set")[-1]["text"], r"\d+a\.b", "keys and words")
    p.tap("undo-piece")
    p.tap("wrap-last")
    p.send("press", "k:How many", "?")
    p.tap("type-pattern")
    expect(p.calls("field.insert")[-1]["text"], r"(\d+)?", "brackets round the last piece")


def test_saving():
    p = Panel()
    p.type("pattern", r"\d+")
    p.send("change", "flags", ["m", "i"])
    p.send("command", "save")
    p.send("submit", "name", "  My   digits ")
    p.page("Patterns")
    row = by_id(p.r, "s1")
    expect([row["title"], row["subtitle"], row["trailing"]], ["My digits", r"\d+", "im"], "a saved row")
    p.tap("c:Email address")
    p.page("Patterns")
    p.tap("s1")
    p.type("pattern", r"\d\d")
    p.send("command", "save")
    p.tap("save-over")
    p.page("Patterns")
    expect(by_id(p.r, "s1")["subtitle"], r"\d\d", "changed")
    p.tap("copy-all")
    copied = p.calls("clipboard.set")[-1]["text"]
    p.send("item_action", "s1", "Delete")
    assert by_id(p.r, "s1") is None, "deleted"
    p.tap("undo")
    assert by_id(p.r, "s1") is not None, "back"
    p.send("item_action", "s1", "Delete")
    p.tap("start-import")
    p.type("importing", copied + "\nnot a pattern\n")
    p.tap("import")
    expect(p.said()[-1], "Added 1 pattern, 1 line couldn't be read", "what came in")
    expect(by_id(p.r, "s2")["title"], "My digits", "read back")
    p.send("item_action", "s2", "Rename")
    p.type("name", "Two digits")
    p.tap("rename")
    expect(by_id(p.r, "s2")["title"], "Two digits", "renamed")


def test_a_full_list_draws():
    p = Panel()
    p.page("Patterns")
    line = json.dumps({"name": "n", "pattern": "a" * 60, "flags": "", "replacement": ""})
    for part in range(4):
        p.tap("start-import")
        p.type("importing", "\n".join(line.replace('"n"', '"n%d"' % (part * 50 + i)) for i in range(50)))
        p.tap("import")
    expect(len([w for w in widgets(p.r, "item") if str(w.get("id")).startswith("s")]), 200, "all of them")


def test_every_page_draws():
    p = Panel()
    for _, pattern, flags, _, _, _ in library.PATTERNS:
        p.type("pattern", pattern)
        for page in ("Test", "Replace", "Explain", "Build", "Patterns", "Syntax"):
            p.page(page)
    p.type("words", "digit")
    assert by_id(p.r, "y:Characters\\d") is not None
    p.tap("y:Characters\\d")


def test_large_inputs():
    p = Panel()
    p.type("text", "word 12, " * 900)
    for pattern in (r"\w+", ".", r"(\w)(\w)", "x|y|z|d", "", "[^,]*,"):
        p.type("pattern", pattern)
        p.page("Replace")
        p.page("Test")
    p.type("replacement", "$1" * 500)
    p.type("pattern", "()")
    p.type("pattern", "()" * 95 + ".")
    p.type("replacement", "")
    p.type("pattern", "(a|b)" * 90 + "c" * 500)
    p.page("Explain")
    p.type("pattern", "a" * 1001)
    assert "longer than 1000" in texts(p.r)
    p.type("pattern", r"\w+")
    p.type("text", "বাংলা লেখা 👍 " * 500)
    p.type("replacement", "$&$&")
    p.page("Replace")
    p.type("text", "**__``\n" * 1100)
    p.type("pattern", r"[*_`]")


def test_selection_action():
    s = plugin_test.session(mock={"ui.toast": None})
    ok(s["load"](), "load")
    r = ok(s["transform"]("a1", "replace"), "no pattern yet")
    expect(r.get("value"), None, "left alone")
    p = Panel()
    p.type("pattern", r"(\w)(\d)")
    p.page("Replace")
    p.type("replacement", "$2$1")
    r = ok(p.s["transform"]("a1 b2", "replace"), "replace")
    expect(r["value"], "1a 2b", "the selection")
    r = ok(p.s["transform"]("...", "replace"), "nothing there")
    expect(r.get("value"), None, "no match leaves it alone")


def test_keyword():
    p = Panel()
    p.send("keyword", "regex", r"\bthe\b")
    assert "3 matches" in texts(p.r) or "2 matches" in texts(p.r), texts(p.r)
