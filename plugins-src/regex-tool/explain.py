# The Explain page: a pattern's tree, said in words. parts(pattern) gives one
# (depth, piece of the pattern, words) for each line.

import rx

MOST_PARTS = 150

KINDS = {
    "d": "a digit", "D": "anything but a digit",
    "w": "a letter, digit or _", "W": "anything but a letter, digit or _",
    "s": "a space, tab or line end", "S": "anything but a space, tab or line end",
}
NAMES = {9: "tab", 10: "line end", 13: "carriage return", 32: "space", 0xA0: "no-break space", 0x200B: "zero-width space"}
FLAG_WORDS = {rx.IGNORE: "ignore case", rx.MULTI: "multiline", rx.DOTALL: "dot takes line ends", rx.VERBOSE: "verbose",
              rx.ASCII: "ASCII only"}


def name_of(code):
    if code in NAMES:
        return NAMES[code]
    if code < 32:
        return "character " + hex(code)
    return chr(code)


def quoted(chars):
    if len(chars) == 1 and (chars[0] in NAMES or chars[0] < 32):
        name = name_of(chars[0])
        return ("an " if name[0] in "aeiou" else "a ") + name
    return "“" + "".join("↵" if c == 10 else "⇥" if c == 9 else chr(c) for c in chars) + "”"


def set_words(node):
    if len(node.members) == 1 and isinstance(node.members[0], str):
        kind = node.members[0]
        return KINDS[kind.swapcase() if node.negated else kind]
    members = list(node.members)
    base = "any character"
    if node.negated:
        # [^\W\d] is easier said the other way round: \w, except \d.
        for m in members:
            if isinstance(m, str) and m.isupper():
                base = KINDS[m.lower()]
                members.remove(m)
                break
    words = []
    for m in members:
        if isinstance(m, str):
            words.append(KINDS[m])
        elif m[0] == m[1]:
            words.append(name_of(m[0]) if m[0] in NAMES or m[0] < 32 else quoted([m[0]]))
        else:
            words.append(name_of(m[0]) + " to " + name_of(m[1]))
    listed = ", ".join(words[:14]) + (" and " + str(len(words) - 14) + " more" if len(words) > 14 else "")
    if node.negated:
        return base + " except " + listed
    return listed if len(words) == 1 else "one of " + listed


def place_words(node):
    many = node.flags & rx.MULTI
    if node.what == "^":
        return "the start of a line" if many else "the start of the text"
    if node.what == "$":
        return "the end of a line" if many else "the end of the text, or just before a last line end"
    return {"A": "the start of the text", "Z": "the end of the text", "b": "a word's edge",
            "B": "a place that isn't a word's edge"}[node.what]


def times(node):
    lo, hi = node.lo, node.hi
    if lo == hi:
        return "exactly once" if lo == 1 else "exactly " + str(lo) + " times"
    if (lo, hi) == (0, 1):
        words = "optional"
    elif hi is None:
        words = "any number of times, or none" if lo == 0 else "once or more" if lo == 1 else str(lo) + " times or more"
    elif lo == 0:
        words = "up to " + str(hi) + " times"
    else:
        words = str(lo) + " to " + str(hi) + " times"
    if node.mode == "lazy":
        return words + ", as few as will do"
    if node.mode == "possessive":
        return words + ", and it never gives any back"
    return words


def flag_list(mask):
    return ", ".join(word for flag, word in FLAG_WORDS.items() if mask & flag)


def group_called(pattern, index):
    for name, at in pattern.names.items():
        if at == index:
            return "group " + str(index) + " (" + name + ")"
    return "group " + str(index)


def words_for(pattern, node):
    """What a node is, and the nodes inside it that need lines of their own."""
    kind = node.kind
    if kind == "lit":
        any_case = node.flags & rx.IGNORE and len(rx.cases(node.code, bool(node.flags & rx.ASCII))) > 1
        return quoted([node.code]) + (" in any case" if any_case else ""), []
    if kind == "any":
        return "any character" if node.flags & rx.DOTALL else "any character except a line end", []
    if kind == "cat":
        return KINDS[node.what], []
    if kind == "set":
        return set_words(node), []
    if kind == "at":
        return place_words(node), []
    if kind == "ref":
        return "the same text " + group_called(pattern, node.index) + " took", []
    if kind == "group":
        return group_called(pattern, node.index) + ", kept", node.items
    if kind == "atomic":
        return "a group that never gives back what it took", node.items
    if kind == "look":
        return ("not " if node.negated else "only ") + ("after this" if node.behind else "if this comes next") \
            + ", which isn't part of the match", node.items
    if kind == "alt":
        return "one of " + str(len(node.items)) + " choices", node.items
    if kind == "cond":
        return "if " + group_called(pattern, node.index) + " matched, the first of these" \
            + (", or else the second" if len(node.items) > 1 else ""), node.items
    if kind == "rep":
        said, inside = words_for(pattern, node.items[0])
        return said + ", " + times(node), inside
    # A group that isn't kept, with or without flags of its own.
    on, off = getattr(node, "on", 0), getattr(node, "off", 0)
    said = "a group that isn't kept"
    if on:
        said += ", with " + flag_list(on) + " on"
    if off:
        said += ", with " + flag_list(off) + " off"
    return said, node.items


def choices(node):
    """", one of 3 choices" for a bracket whose whole inside is a | b | c."""
    if len(node.items) == 1 and node.items[0].kind == "alt":
        return ", one of " + str(len(node.items[0].items)) + " choices"
    return ""


def capital(text):
    return text[:1].upper() + text[1:]


def parts(pattern):
    out = []

    def line(depth, node_a, node_b, words):
        if len(out) < MOST_PARTS:
            out.append((depth, "".join(pattern.chars[node_a:node_b]), capital(words)))

    def walk(node, depth):
        if len(out) >= MOST_PARTS:
            return
        if node.kind == "seq":
            items = node.items
            if not items and depth > 0:
                line(depth, node.a, node.b, "nothing at all")
            i = 0
            while i < len(items):
                j = i
                while j < len(items) and items[j].kind == "lit" and items[j].flags == items[i].flags:
                    j += 1
                if j - i > 1:
                    run = [n.code for n in items[i:j]]
                    any_case = items[i].flags & rx.IGNORE
                    line(depth, items[i].a, items[j - 1].b, quoted(run) + (" in any case" if any_case else ""))
                    i = j
                else:
                    walk(items[i], depth)
                    i += 1
            return
        said, inside = words_for(pattern, node)
        bracket = node.items[0] if node.kind == "rep" else node
        if bracket.kind in ("group", "plain", "atomic", "look"):
            said += choices(bracket)
        line(depth, node.a, node.b, said)
        for one in inside:
            if one.kind == "alt" and node.kind != "alt":
                # (a|b): the choices go straight under the group.
                for choice in one.items:
                    branch(choice, depth + 1)
            elif node.kind in ("alt", "cond"):
                branch(one, depth + 1)
            else:
                walk(one, depth + 1)

    def branch(node, depth):
        """A choice of an alternation: on one line when it is one piece, else with its pieces under it."""
        plain = all(n.kind == "lit" for n in node.items)
        if len(node.items) < 2 or plain:
            walk(node, depth)
        else:
            line(depth, node.a, node.b, "a choice, made of")
            walk(node, depth + 1)

    walk(pattern.tree, 0)
    return out
