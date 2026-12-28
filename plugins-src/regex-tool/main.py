# Regex: write a regular expression on the phone and see what it does.
#
# The pattern and its flags stay at the top. Under them, one page at a time:
# the matches in your text with their groups, the text with every match
# replaced, the pattern explained piece by piece, keys to build one with, the
# common and saved patterns, and the syntax to look up. Nothing leaves the
# phone.
#
# rx.py runs the pattern, with a limit, so one that would take for ever ends
# in a message. All the work is done when something changes and kept in `view`;
# drawing only reads it.

import json

from wm import plugin, ui, field, clipboard, storage

import explain
import library
import rx

SAMPLE = ("Order 1024 left on 2026-03-14 at 09:30.\n"
          "Questions? Write to sam.lee@example.com or see https://example.com/help.\n"
          "Call +44 20 7946 0958, ask for the the front desk.")
PAGES = ["Test", "Replace", "Explain", "Build", "Patterns", "Syntax"]
FLAGS = [("i", "Ignore case"), ("m", "Multiline"), ("s", "Dot takes line ends"), ("x", "Verbose"), ("a", "ASCII only")]
MOST_PATTERN = 1000
MOST_REPLACEMENT = 1000
MOST_SHOWN = 30
# What "Matches in the text" draws: so many characters, and so many matches.
MOST_MARKED = 6000
MOST_MARKS = 1000
MOST_SAVED = 200
MOST_NAME = 60
FIELD_REACH = 4000
UNDO_SECONDS = 8

# `sample` is only what was typed here. Text read out of an app's field stays
# in view.borrowed and is never written to storage.
work = plugin.state(persist=True, key="work", pattern="", flags=[], replacement="", sample=SAMPLE, page="Test", editing=None)
saved = plugin.state(persist=True, key="saved", order=[], next_id=1)
view = plugin.state(borrowed=None, taken=None, pattern=None, problem=None, found=None, marks=[], output=None,
                    output_problem="", parts=None, words="", literal="", name="", undo=None, naming=None,
                    importing="", trail=[])


def say(text):
    ui.toast(text)


def units(text):
    """A text's length as the panel counts it. It draws 2,048 of these in one widget."""
    if text.isascii():
        return len(text)
    return sum(2 if c > 0xFFFF else 1 for c in rx.code_points(text))


def fits(text):
    return units(text) <= 2000


def cut(text):
    """The start of a text too long to draw."""
    return text if fits(text) else "".join(chr(c) for c in rx.codes(text)[:1000]) + "…"


# ------------------------------------------------------------ the work ----

def current_text():
    return work.sample if view.borrowed is None else view.borrowed


def try_pattern():
    """Reads the pattern, runs it on the text and works out what the pages show."""
    view.update(pattern=None, problem=None, found=None, marks=[], parts=None)
    if work.pattern:
        try:
            if len(rx.codes(work.pattern)) > MOST_PATTERN:
                raise rx.Bad("the pattern is longer than " + str(MOST_PATTERN) + " characters", 0)
            view.pattern = rx.Pattern(work.pattern, "".join(work.flags))
        except rx.Bad as e:
            view.problem = e
    if view.pattern is not None:
        view.found = view.pattern.search(current_text())
    view.marks = marked()
    try_replacement()


def try_replacement():
    view.output = None
    view.output_problem = ""
    if view.found is None:
        return
    if view.found.stopped:
        view.output_problem = "The search was stopped, so nothing is replaced."
        return
    if len(rx.codes(current_text())) > rx.MOST_TEXT:
        view.output_problem = "Only the first " + str(rx.MOST_TEXT) + " characters are searched, so nothing is replaced."
        return
    try:
        view.output = rx.replace(view.found, rx.template(work.replacement, view.pattern))
    except rx.Bad as e:
        view.output_problem = e.message
        return
    if view.output is None:
        view.output_problem = "The result is too large to work out here."


def markdown_text(chars, bold):
    """Characters as the panel's Markdown, drawn as they are. It has no escape
    character, so a * or _ goes in as code and a ` in bold."""
    out = []
    i, n = 0, len(chars)
    special = "*" if bold else "*_"
    while i < n:
        j = i
        if chars[i] in special:
            while j < n and chars[j] in special:
                j += 1
            out.append("`" + "".join(chars[i:j]) + "`")
        elif chars[i] == "`" and not bold:
            while j < n and chars[j] == "`":
                j += 1
            out.append("**" + "".join(chars[i:j]) + "**")
        else:
            while j < n and chars[j] not in special and (bold or chars[j] != "`"):
                j += 1
            piece = "".join(chars[i:j])
            out.append("**" + piece + "**" if bold else piece)
        i = j
    return "".join(out)


def marked():
    """The text with each match in bold between ⟦ and ⟧, as pieces of Markdown."""
    found = view.found
    if found is None:
        return []
    lines, line, size = [], [], [0]

    def end_line():
        lines.append("".join(line))
        line.clear()
        size[0] = 0

    def put(chars, bold):
        start = 0
        while start < len(chars):
            if chars[start] == "\n":
                end_line()
                start += 1
                continue
            # A line is broken before it is more than one widget can draw.
            end = start
            while end < len(chars) and end - start < 700 and chars[end] != "\n":
                end += 1
            piece = markdown_text(chars[start:end], bold)
            if size[0] + units(piece) > 1900:
                end_line()
            line.append(piece)
            size[0] += units(piece)
            start = end

    most = MOST_MARKED
    if len(found.matches) > MOST_MARKS:
        most = min(most, found.matches[MOST_MARKS].start)
    chars = found.chars[:most]
    at = 0
    for m in found.matches[:MOST_MARKS]:
        if m.start >= most:
            break
        put(chars[at:m.start], False)
        put(["⟦"] + chars[m.start:m.end] + ["⟧"], True)
        at = m.end
    put(chars[at:], False)
    end_line()
    if len(found.chars) > most:
        lines.append("…")
    out, block, used = [], [], 0
    for one in lines:
        if one[:1] == "#" or one[:1] == "-":
            # Not a heading or a list.
            one = "\u200b" + one
        length = units(one) + 1
        if block and used + length > 1950:
            out.append("\n".join(block))
            block, used = [], 0
        block.append(one)
        used += length
    out.append("\n".join(block))
    return out


# ----------------------------------------------------------- the boxes ----

def set_pattern(value):
    work.pattern = value.replace("\r\n", "\n")
    view.trail = []
    try_pattern()


def set_flags(chosen):
    work.flags = [key for key, _ in FLAGS if key in chosen]
    try_pattern()


def set_text(value):
    value = value.replace("\r\n", "\n")
    if view.borrowed is not None:
        # Typing in the box after taking an app's text: still that app's text.
        view.borrowed = value
        view.taken = None
    else:
        work.sample = value
    try_pattern()


def set_replacement(value):
    work.replacement = value[:MOST_REPLACEMENT]
    try_replacement()


def set_page(value):
    work.page = value


def read_field():
    """The selected text, or the text around the cursor. None when it can't be read."""
    try:
        chosen = field.selection()
        if chosen:
            return {"kind": "selection", "before": chosen, "after": ""}
        return {"kind": "field", "before": field.text_before(FIELD_REACH), "after": field.text_after(FIELD_REACH)}
    except PermissionError:
        say("To use the text you're writing, allow Regex to read the text around the cursor.")
        return None


def take_field():
    got = read_field()
    if got is None:
        return
    text = got["before"] + got["after"]
    if not text:
        say("The text field is empty.")
        return
    if len(rx.codes(text)) > rx.MOST_TEXT:
        text = "".join(chr(c) for c in rx.codes(text)[:rx.MOST_TEXT])
        got = None
        say("Only the first " + str(rx.MOST_TEXT) + " characters are used.")
    view.borrowed = text.replace("\r\n", "\n")
    view.taken = got
    try_pattern()


def own_text():
    view.borrowed = None
    view.taken = None
    try_pattern()


def clear_text():
    set_text("")


def put_back():
    """Puts the replaced text where the text was read from, if it's still there."""
    if view.output is None or view.taken is None:
        return
    now = read_field()
    if now is None:
        return
    if now != view.taken:
        say("The text field has changed. Take its text again first.")
        return
    if now["kind"] == "field":
        field.delete(before=len(rx.codes(now["before"])), after=len(rx.codes(now["after"])))
    field.insert(view.output)
    own_text()
    say("Replaced")


def copy_pattern():
    clipboard.set(work.pattern)
    say("Pattern copied")


def type_pattern():
    field.insert(work.pattern)


def clear_pattern():
    work.pattern = ""
    work.editing = None
    view.trail = []
    try_pattern()


# ------------------------------------------------------------ building ----

def change_pattern(value):
    """A change made by a key rather than by typing, which Undo takes back."""
    view.trail = (view.trail + [work.pattern])[-50:]
    work.pattern = value
    try_pattern()


def add_piece(piece):
    change_pattern(work.pattern + piece)


def undo_piece():
    if view.trail:
        work.pattern = view.trail[-1]
        view.trail = view.trail[:-1]
        try_pattern()


def add_literal(value=None):
    text = view.literal if value is None else value
    if text:
        add_piece(rx.escape(text))
        view.literal = ""


def set_literal(value):
    view.literal = value


def wrap_all():
    if work.pattern:
        change_pattern("(" + work.pattern + ")")


def wrap_last():
    """Brackets around the pattern's last piece, with its repeat if it has one."""
    if view.pattern is None:
        say("The pattern has a mistake to put right first.")
        return
    items = view.pattern.tree.items
    if view.pattern.tree.kind == "alt":
        items = items[-1].items
    if not items:
        say("There is nothing to put brackets around.")
        return
    chars = view.pattern.chars
    a, b = items[-1].a, items[-1].b
    change_pattern("".join(chars[:a]) + "(" + "".join(chars[a:b]) + ")" + "".join(chars[b:]))


# ------------------------------------------------------ saved patterns ----

def saved_item(item_id):
    item = storage.get("p:" + str(item_id))
    return item if isinstance(item, dict) else None


def store(item_id, item):
    """Saves one pattern. False, and a message, when there's no room."""
    try:
        storage.set("p:" + str(item_id), item)
        return True
    except ValueError:
        say("There is no room for more saved patterns. Delete some first.")
        return False


def clean_name(name):
    name = " ".join(name.split())
    return name[:MOST_NAME].strip() or work.pattern[:MOST_NAME].replace("\n", " ")


def as_item(name):
    return {"name": clean_name(name), "pattern": work.pattern, "flags": "".join(work.flags), "replacement": work.replacement}


def add_saved(item):
    if len(saved.order) >= MOST_SAVED:
        say("There is room for " + str(MOST_SAVED) + " saved patterns. Delete some first.")
        return None
    new = saved.next_id
    if not store(new, item):
        return None
    saved.next_id = new + 1
    saved.order = saved.order + [new]
    return new


@plugin.command("Save", icon="bookmark_add", id="save")
def start_save():
    if not work.pattern:
        say("Write a pattern first.")
        return
    view.naming = None
    item = saved_item(work.editing) if work.editing in saved.order else None
    view.name = item["name"] if item else ""
    plugin.push(name_page, title="Save pattern")


def start_rename(item_id):
    item = saved_item(item_id)
    if item is not None:
        view.naming = item_id
        view.name = item["name"]
        plugin.push(name_page, title="Rename")


def set_name(value):
    view.name = value


def save_new(value=None):
    if value is not None:
        view.name = value
    new = add_saved(as_item(view.name))
    if new is not None:
        work.editing = new
        say("Saved")
    plugin.back()


def save_over():
    if store(work.editing, as_item(view.name)):
        say("Saved")
    plugin.back()


def save_name(value=None):
    if value is not None:
        view.name = value
    item = saved_item(view.naming)
    if item is not None and view.name.strip():
        item["name"] = " ".join(view.name.split())[:MOST_NAME]
        store(view.naming, item)
    plugin.back()


def name_page():
    renaming = view.naming is not None
    changing = not renaming and work.editing in saved.order
    ui.input(label="Name", value=view.name, placeholder="What it finds", on_change=set_name,
             on_submit=save_name if renaming else save_over if changing else save_new, key="name")
    if not renaming:
        ui.label(work.pattern)
        ui.caption("The flags and the replacement are saved with it.")
    if renaming:
        ui.row(ui.button("Cancel", on_click=plugin.back, key="cancel"),
               ui.button("Rename", primary=True, on_click=save_name, key="rename"))
    elif changing:
        ui.row(ui.button("Save as new", on_click=save_new, key="save-new"),
               ui.button("Save changes", primary=True, on_click=save_over, key="save-over"))
    else:
        ui.row(ui.button("Cancel", on_click=plugin.back, key="cancel"),
               ui.button("Save", primary=True, on_click=save_new, key="save-new"))


def load(pattern, flags, replacement, item_id=None):
    work.pattern = pattern
    work.flags = [key for key, _ in FLAGS if key in flags]
    work.replacement = replacement
    work.editing = item_id
    work.page = "Test"
    view.trail = []
    try_pattern()


def use_saved(item_id):
    item = saved_item(item_id)
    if item is not None:
        load(item["pattern"], item["flags"], item["replacement"], item_id)


def copy_saved(item_id):
    item = saved_item(item_id)
    if item is not None:
        clipboard.set(item["pattern"])
        say("Pattern copied")


def delete_saved(item_id):
    item = saved_item(item_id)
    if item_id not in saved.order:
        return
    at = saved.order.index(item_id)
    saved.order = [one for one in saved.order if one != item_id]
    storage.remove("p:" + str(item_id))
    if work.editing == item_id:
        work.editing = None
    if item is not None:
        view.undo = {"at": at, "id": item_id, "item": item}
        plugin.after(UNDO_SECONDS, forget_undo, name="undo")


def forget_undo():
    view.undo = None


def undo_delete():
    gone = view.undo
    view.undo = None
    plugin.cancel("undo")
    if gone is not None and store(gone["id"], gone["item"]):
        order = list(saved.order)
        order.insert(min(gone["at"], len(order)), gone["id"])
        saved.order = order


# A saved list as text: one pattern a line, so a list cut short still reads.

def copy_all():
    lines, size = [], 0
    for item_id in saved.order:
        item = saved_item(item_id)
        if item is not None:
            line = json.dumps(item, ensure_ascii=False)
            size += len(line) + 1
            if size > 60000:
                say("Only the first " + str(len(lines)) + " fit in one copy.")
                break
            lines.append(line)
    clipboard.set("\n".join(lines))
    if len(lines) == len(saved.order):
        say("Copied " + counted(len(lines), "pattern", "patterns"))


def start_import():
    view.importing = ""
    plugin.push(import_page, title="Add from text")


def set_importing(value):
    view.importing = value


def read_line(line):
    """One line of a copied list as an item, or None."""
    try:
        got = json.loads(line)
    except ValueError:
        return None
    if not isinstance(got, dict) or not isinstance(got.get("pattern"), str) or not got["pattern"]:
        return None
    pattern = got["pattern"]
    if len(rx.codes(pattern)) > MOST_PATTERN:
        return None
    flags = "".join(key for key, _ in FLAGS if key in str(got.get("flags", "")))
    name = " ".join(str(got.get("name") or pattern).split())[:MOST_NAME]
    return {"name": name, "pattern": pattern, "flags": flags, "replacement": str(got.get("replacement") or "")[:MOST_REPLACEMENT]}


def import_all():
    have = []
    for item_id in saved.order:
        have.append(saved_item(item_id))
    added, skipped, bad = 0, 0, 0
    for line in view.importing.splitlines():
        if not line.strip():
            continue
        item = read_line(line.strip())
        if item is None:
            bad += 1
        elif item in have:
            skipped += 1
        elif add_saved(item) is None:
            break
        else:
            have.append(item)
            added += 1
    told = ["Added " + counted(added, "pattern", "patterns")]
    if skipped:
        told.append(str(skipped) + " already here")
    if bad:
        told.append(counted(bad, "line", "lines") + " couldn't be read")
    view.importing = ""
    plugin.back()
    say(", ".join(told))


def import_page():
    ui.caption("Paste a list that Copy all made. A box holds about 8,000 characters, so add a long list in parts.")
    ui.input(value=view.importing, multiline=True, placeholder='{"name": "Email", "pattern": "…"}',
             on_change=set_importing, key="importing")
    ui.row(ui.button("Cancel", on_click=plugin.back, key="cancel"),
           ui.button("Add", primary=True, on_click=import_all, enabled=bool(view.importing.strip()), key="import"))


# -------------------------------------------------------- one match ----

def match_page(index):
    def draw():
        found = view.found
        if found is None or index >= len(found.matches):
            ui.empty("This match is gone.", icon="search")
            return
        m = found.matches[index]
        for label, span in zip(["all"] + view.pattern.group_labels(), m.spans):
            name = "Whole match" if label == "all" else "Group " + label.replace(" ", ": ", 1)
            ui.caption(name if span is None else name + " · " + place(span))
            text = found.text(span)
            if span is None:
                ui.label("Not part of this match", color="muted")
            else:
                ui.output(cut(text), mono=True, insertable=fits(text), copyable=fits(text), key="g" + label)
        ui.row(ui.button("Back", on_click=plugin.back, key="back"),
               ui.button("Next match", on_click=lambda: next_match(index), enabled=index + 1 < len(found.matches),
                         key="next"))
    return draw


def open_match(index):
    plugin.push(match_page(index), title="Match " + str(index + 1))


def next_match(index):
    plugin.back()
    open_match(index + 1)


def place(span):
    return "empty, at " + str(span[0]) if span[0] == span[1] else str(span[0]) + " to " + str(span[1])


# ----------------------------------------------------------- the panel ----

def counted(n, one, many):
    return str(n) + " " + (one if n == 1 else many)


def shown(text, most=80):
    """Text on one line, with its line ends and tabs in sight."""
    text = text[:most + 1].replace("\n", "↵").replace("\t", "⇥")
    return text[:most] + "…" if len(text) > most else text


def verdict():
    """What came of the pattern, in a few words and their color."""
    if view.problem is not None:
        e = view.problem
        return explain.capital(e.message) + ", at character " + str(e.at + 1), "danger"
    found = view.found
    n = len(found.matches)
    if found.stopped:
        return "Stopped: takes too long", "danger"
    return (counted(n, "match", "matches"), "success") if n else ("No match", "muted")


def status():
    if not work.pattern:
        ui.caption("Python's regex syntax. Write a pattern, or start from one under Patterns.")
        return
    words, color = verdict()
    ui.row(ui.label(words, color=color),
           ui.icon_button("content_copy", on_click=copy_pattern, label="Copy the pattern", key="copy-pattern"),
           ui.icon_button("keyboard_return", on_click=type_pattern, label="Type the pattern", key="type-pattern"),
           ui.icon_button("close", on_click=clear_pattern, label="Clear the pattern", key="clear-pattern"))
    if view.problem is not None:
        if view.problem.hint:
            ui.caption(view.problem.hint)
    elif view.found.stopped:
        n = len(view.found.matches)
        ui.caption((counted(n, "match", "matches") + " found before that. " if n else "")
                   + "Try a shorter text, or a repeat that can't match in so many ways.")
    else:
        for note in view.pattern.notes:
            ui.caption(note)


def text_box():
    mine = view.borrowed is None
    ui.input(label="Text to try it on" if mine else "Text from the app", value=current_text(), multiline=True,
             on_change=set_text, key="text")
    ui.row(ui.button("Use field text", icon="input", on_click=take_field, key="take"),
           ui.button("Clear", icon="close", on_click=clear_text, key="clear-text") if mine
           else ui.button("My text", icon="undo", on_click=own_text, key="own"))


def test_page():
    text_box()
    found = view.found
    if found is None:
        return
    if len(rx.codes(current_text())) > rx.MOST_TEXT:
        ui.caption("Only the first " + str(rx.MOST_TEXT) + " characters are searched.")
    if not found.matches:
        return
    ui.card(*[ui.markdown(block) for block in view.marks], title="Matches in the text")
    labels = view.pattern.group_labels()
    rows = []
    for i, m in enumerate(found.matches[:MOST_SHOWN]):
        groups = []
        for label, span in zip(labels[:8], m.spans[1:9]):
            groups.append(label + ": " + ("–" if span is None else shown(found.text(span), 30)))
        rows.append(ui.item(shown(found.text(m.spans[0])) or "(empty)", subtitle=" · ".join(groups) or None,
                            trailing=place(m.spans[0]).replace("empty, at ", "at "),
                            on_click=lambda i=i: open_match(i), key="m" + str(i)))
    ui.list(rows, key="matches")
    if len(found.matches) > MOST_SHOWN:
        ui.caption("The first " + str(MOST_SHOWN) + " are listed. Tap one for its groups.")
    else:
        ui.caption("Tap a match for its groups. Places are counted from 0.")


def replace_page():
    ui.input(label="Replace with", value=work.replacement, placeholder="Empty takes the matches out",
             on_change=set_replacement, key="replacement")
    ui.caption("$1 is group 1, ${name} a named group, $& the whole match, \\n a line end.")
    text_box()
    if view.output_problem:
        ui.label(view.output_problem, color="danger")
        return
    if view.output is None:
        return
    long = not fits(view.output)
    whole = bool(view.output) and not long
    ui.caption("Result")
    ui.output(cut(view.output) or "(nothing left)", insertable=whole, copyable=whole, key="result")
    buttons = []
    if long:
        buttons.append(ui.button("Copy it all", icon="content_copy", on_click=copy_result, key="copy-result"))
    if view.taken is not None:
        buttons.append(ui.button("Put it back", primary=True, icon="find_replace", on_click=put_back, key="put-back"))
    if buttons:
        ui.row(*buttons)


def copy_result():
    if view.output is not None:
        clipboard.set(view.output)
        say("Copied")


def explain_page():
    if view.pattern is None:
        ui.empty("Write a pattern and each part of it is explained here." if view.problem is None
                 else "The pattern has a mistake to put right first.", icon="lightbulb")
        return
    if view.parts is None:
        view.parts = explain.parts(view.pattern)
    rows = []
    for i, (depth, source, words) in enumerate(view.parts):
        inset = "\u2003" * min(depth, 6)
        rows.append(ui.item(inset + shown(source, 60), subtitle=inset + words, key="e" + str(i)))
    ui.list(rows, key="parts", empty="An empty pattern matches at every place in the text.")
    if view.pattern.flags:
        ui.caption("Flags on: " + explain.flag_list(view.pattern.flags) + ".")
    if len(rows) >= explain.MOST_PARTS:
        ui.caption("The first " + str(explain.MOST_PARTS) + " parts are listed.")


def build_page():
    ui.caption("A key adds its piece to the end of the pattern. For the middle, type in the box above.")
    ui.row(ui.button("Undo", icon="undo", on_click=undo_piece, enabled=bool(view.trail), key="undo-piece"),
           ui.button("( ) last piece", on_click=wrap_last, enabled=bool(work.pattern), key="wrap-last"),
           ui.button("( ) all of it", on_click=wrap_all, enabled=bool(work.pattern), key="wrap-all"))
    ui.row(ui.input(value=view.literal, placeholder="Words to find as they are", on_change=set_literal,
                    on_submit=add_literal, key="literal"),
           ui.button("Add", on_click=add_literal, enabled=bool(view.literal), key="add-literal"))
    for heading, rows in library.PIECES:
        ui.caption(heading)
        ui.keys(rows, on_press=add_piece, key="k:" + heading)


def patterns_page():
    if view.undo is not None:
        ui.row(ui.label("Deleted " + view.undo["item"]["name"], color="muted"),
               ui.button("Undo", on_click=undo_delete, key="undo"))
    rows = []
    for item_id in saved.order:
        item = saved_item(item_id)
        if item is None:
            continue
        rows.append(ui.item(item["name"], subtitle=shown(item["pattern"]), icon="bookmark",
                            trailing=item["flags"], selected=item_id == work.editing,
                            on_click=lambda k=item_id: use_saved(k), key="s" + str(item_id),
                            actions={"Rename": lambda k=item_id: start_rename(k), "Copy": lambda k=item_id: copy_saved(k),
                                     "Delete": lambda k=item_id: delete_saved(k)}))
    ui.caption("Saved")
    ui.list(rows, key="saved", empty="None yet. Save, at the top, keeps the pattern you're on.")
    if rows:
        ui.caption("Tap one to use it. Hold it to rename, copy or delete it. After a change, Save writes it back.")
    ui.row(ui.button("Copy all", icon="content_copy", on_click=copy_all, enabled=bool(rows), key="copy-all"),
           ui.button("Add from text", icon="content_paste", on_click=start_import, key="start-import"))
    ui.caption("Common")
    ui.list([ui.item(name, subtitle=what, on_click=lambda p=pattern, f=flags, r=replacement: load(p, f, r), key="c:" + name)
             for name, pattern, flags, replacement, what, _ in library.PATTERNS], key="common")


def set_words(value):
    view.words = value


def syntax_page():
    ui.search("Search the syntax", value=view.words, on_change=set_words, key="words")
    found = library.look_up(view.words)
    if not found:
        ui.empty("Nothing about that. Try a word such as digit, start or group.", icon="search")
    for heading, rows in found:
        ui.caption(heading)
        into = heading != "In a replacement"
        ui.list([ui.item(piece, subtitle=what, on_click=(lambda p=piece: add_from_list(p)) if into else None,
                         key="y:" + heading + piece) for piece, what in rows], key="l:" + heading)
    ui.caption("This is Python's flavor of regex. Tap a row to add it to the pattern.")


def add_from_list(piece):
    add_piece(piece)
    say("Added " + piece)


DRAW = {"Test": test_page, "Replace": replace_page, "Explain": explain_page, "Build": build_page,
        "Patterns": patterns_page, "Syntax": syntax_page}


def render():
    ui.input(label="Pattern", value=work.pattern, placeholder=r"\d+", on_change=set_pattern, key="pattern")
    ui.chips(FLAGS, value=work.flags, multi=True, on_change=set_flags, key="flags")
    status()
    ui.select(PAGES, value=work.page, on_change=set_page, style="segmented", key="page")
    DRAW.get(work.page, test_page)()


@plugin.on_open
def opened():
    try_pattern()


@plugin.keyword("regex")
def by_keyword(words):
    """`@regex \\d+` opens on that pattern."""
    if words.strip():
        load(words.strip(), "".join(work.flags), work.replacement)


# ---------------------------------------------------- over a selection ----

@plugin.action("replace")
def replace_selected(text):
    """The selected text with the matches of the tool's pattern replaced. None leaves it alone."""
    if not work.pattern:
        say("Write a pattern and a replacement in the tool first.")
        return None
    try:
        pattern = rx.Pattern(work.pattern, "".join(work.flags))
        parts = rx.template(work.replacement, pattern)
    except rx.Bad as e:
        say("The tool's pattern or replacement has a mistake: " + e.message)
        return None
    text = text.replace("\r\n", "\n")
    if len(rx.codes(text)) > rx.MOST_TEXT:
        say("The selection is longer than " + str(rx.MOST_TEXT) + " characters.")
        return None
    found = pattern.search(text)
    if found.stopped:
        say("The pattern takes too long on this text.")
        return None
    if not found.matches:
        say("No match for " + shown(work.pattern, 60))
        return None
    out = rx.replace(found, parts)
    if out is None:
        say("The result is too long.")
    return out
