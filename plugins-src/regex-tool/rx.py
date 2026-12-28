# A small regular-expression engine: Python's `re` syntax, read into a tree,
# compiled to a list of steps and run with a limit on how many it may take.
#
# Why not `re` itself: the keyboard stops a plugin whose pattern backtracks
# without end, and after two stops it switches the plugin off. A pattern being
# typed is wrong half the time, so (a+)+b must be something this tool can
# report, not something that ends it. Running the steps here makes the stop an
# ordinary exception. The tree is also what the Explain page reads.
#
# The rules are CPython 3.13's, down to its error messages, and were compared
# with it on two hundred thousand random patterns. Text is handled as code
# points, as Python does, so a letter and its vowel sign are two characters here
# even though the keyboard draws one.

import time
import unicodedata

IGNORE, MULTI, DOTALL, VERBOSE, ASCII = 1, 2, 4, 8, 16
FLAGS = {"i": IGNORE, "m": MULTI, "s": DOTALL, "x": VERBOSE, "a": ASCII}

# A search's limits, in turns of its loop and in seconds. An event has 6 million
# of the interpreter's steps and 2 seconds; a turn takes about 60 of them.
MOST_STEPS = 60000
MOST_SECONDS = 0.8
MOST_TEXT = 8192
MOST_PROGRAM = 4000
MOST_REPEAT = 10000
# The interpreter ends a script whose list passes 10,000 items.
MOST_WAITING = 9000
MOST_RESULT = 60000

DIGITS = "0123456789"
OCTAL = "01234567"
HEX = "0123456789abcdefABCDEF"
LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
SIMPLE_ESCAPES = {"a": 7, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11}

# What other engines call things Python has another name for, or none.
ESCAPE_HINTS = {
    "p": "Python has no \\p{…}. Write the letters as a set, such as [A-Za-z].",
    "P": "Python has no \\P{…}. Write the letters as a set, such as [^A-Za-z].",
    "z": "In Python the end of the text is \\Z.",
    "h": "For a space or tab, write [ \\t].",
    "R": "For any line end, write \\r?\\n.",
    "K": "Python has no \\K. Use (?<=…) for what must come before.",
    "G": "Python has no \\G.",
    "Q": "Python has no \\Q…\\E. Build has a box that escapes text for you.",
    "E": "Python has no \\Q…\\E. Build has a box that escapes text for you.",
    "X": "Python has no \\X.",
    "e": "For the escape character, write \\x1b.",
    "c": "For a control character, write its code, such as \\x01.",
}


class Bad(Exception):
    """A pattern that can't be read: what is wrong, and at which character."""

    def __init__(self, message, at, hint=""):
        super().__init__(message)
        self.message = message
        self.at = at
        self.hint = hint


class Stopped(Exception):
    """The search took more steps or time than one key press may."""


def code_points(text):
    """The text as numbers, one for each character as Python counts them."""
    b = text.encode("utf-8")
    if text.isascii():
        return list(b)
    out = []
    i, n = 0, len(b)
    while i < n:
        c = b[i]
        if c < 0x80:
            out.append(c)
            i += 1
        elif c < 0xE0:
            out.append((c - 0xC0) * 64 + b[i + 1] - 0x80)
            i += 2
        elif c < 0xF0:
            out.append((c - 0xE0) * 4096 + (b[i + 1] - 0x80) * 64 + b[i + 2] - 0x80)
            i += 3
        else:
            out.append((c - 0xF0) * 262144 + (b[i + 1] - 0x80) * 4096 + (b[i + 2] - 0x80) * 64 + b[i + 3] - 0x80)
            i += 4
    return out


_last = ["", []]


def codes(text):
    """code_points() for the pattern or the text, which one key press asks about a few times over."""
    if text != _last[0]:
        _last[1] = code_points(text)
        _last[0] = text
    return _last[1][:]


# -------------------------------------------------------------- the tree ----

class Node:
    """One piece of the pattern, which spans [a, b) of its characters."""

    def __init__(self, kind, a, b):
        self.kind = kind
        self.a = a
        self.b = b
        self.flags = 0
        self.items = []


class Parser:
    def __init__(self, chars, flags):
        self.c = chars
        self.n = len(chars)
        self.i = 0
        self.flags = flags
        self.groups = 0
        self.names = {}
        self.open = []
        self.widths = {}
        self.depth = 0
        self.later = []
        # Groups below this one were there before the look-behind being read.
        self.outside = None
        self.notes = []

    def peek(self):
        return self.c[self.i] if self.i < self.n else ""

    def take(self, want):
        if self.i < self.n and self.c[self.i] == want:
            self.i += 1
            return True
        return False

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def parse(self):
        tree = self.alternation(True)
        if self.i < self.n:
            raise Bad("unbalanced parenthesis", self.i, "This ) closes nothing. Write \\) for the character itself.")
        for index, at in self.later:
            if index > self.groups:
                raise Bad("invalid group reference " + str(index), at, "The pattern has no group with this number.")
        return tree

    def alternation(self, top=False):
        self.depth += 1
        if self.depth > 40:
            raise Bad("too many groups inside each other", self.i)
        a = self.i
        branches = [self.sequence(top)]
        while self.take("|"):
            branches.append(self.sequence(False))
        self.depth -= 1
        if len(branches) == 1:
            return branches[0]
        node = Node("alt", a, self.i)
        node.items = branches
        return node

    def skip_verbose(self):
        while self.i < self.n:
            c = self.c[self.i]
            if c in " \t\n\r\x0b\x0c":
                self.i += 1
            elif c == "#":
                while self.i < self.n and self.c[self.i] != "\n":
                    self.i += 1
            else:
                return

    def sequence(self, top):
        a = self.i
        items = []
        while True:
            if self.flags & VERBOSE:
                self.skip_verbose()
            c = self.peek()
            if c == "" or c == "|" or c == ")":
                break
            if c in "*+?" or c == "{":
                if self.quantifier(items):
                    continue
            got = self.atom(top and not items)
            if got is not None:
                items.append(got)
        node = Node("seq", a, self.i)
        node.items = items
        return node

    def number(self):
        a = self.i
        while self.i < self.n and self.c[self.i] in DIGITS:
            self.i += 1
        return "".join(self.c[a:self.i])

    def quantifier(self, items):
        """Applies the repeat here to the last item. False when a { is only a brace."""
        at = self.i
        c = self.c[at]
        self.i += 1
        lo, hi = 0, None
        if c == "+":
            lo = 1
        elif c == "?":
            hi = 1
        elif c == "{":
            if self.peek() == "}":
                self.i = at
                return False
            low = self.number()
            high = low
            if self.take(","):
                high = self.number()
            if not self.take("}"):
                self.i = at
                return False
            if low:
                lo = int(low)
            if high:
                hi = int(high)
                if hi < lo:
                    raise Bad("min repeat greater than max repeat", at, "The first number has to be the smaller one.")
            if max(lo, hi or 0) > MOST_REPEAT:
                raise Bad("a repeat this large is more than the tool can run", at)
        if not items or items[-1].kind == "at":
            raise Bad("nothing to repeat", at, "Write \\" + c + " for the character itself.")
        body = items[-1]
        if body.kind == "rep":
            raise Bad("multiple repeat", at, "Put the first repeat in brackets, such as (?:a+)*.")
        node = Node("rep", body.a, self.i)
        node.lo = lo
        node.hi = hi
        node.mode = "greedy"
        if self.take("?"):
            node.mode = "lazy"
        elif self.take("+"):
            node.mode = "possessive"
        node.b = self.i
        node.items = [body]
        items[-1] = node
        return True

    def leaf(self, kind, a):
        node = Node(kind, a, self.i)
        node.flags = self.flags
        return node

    def literal(self, a, code):
        node = self.leaf("lit", a)
        node.code = code
        return node

    def atom(self, first):
        a = self.i
        c = self.c[a]
        self.i += 1
        if c == ".":
            return self.leaf("any", a)
        if c == "^" or c == "$":
            node = self.leaf("at", a)
            node.what = c
            return node
        if c == "(":
            return self.group(a, first)
        if c == "[":
            return self.char_class(a)
        if c == "\\":
            return self.escape(a)
        return self.literal(a, ord(c))

    # -- escapes

    def hex_code(self, a, letter, size):
        start = self.i
        while self.i < self.n and self.i - start < size and self.c[self.i] in HEX:
            self.i += 1
        text = "".join(self.c[start:self.i])
        if len(text) != size:
            raise Bad("incomplete escape \\" + letter + text, a, "\\" + letter + " takes " + str(size) + " hex digits.")
        code = int(text, 16)
        if code > 0x10FFFF:
            raise Bad("bad escape \\" + letter + text, a)
        return code

    def named_code(self, a):
        if not self.take("{"):
            raise Bad("missing {", self.i)
        start = self.i
        while self.i < self.n and self.c[self.i] != "}":
            self.i += 1
        name = "".join(self.c[start:self.i])
        if not self.take("}"):
            raise Bad("missing }, unterminated name", start)
        try:
            return ord(unicodedata.lookup(name))
        except (KeyError, TypeError):
            raise Bad("undefined character name '" + name + "'", a)

    def shared_escape(self, a, c):
        """The escapes that mean one thing in and out of a set, or None."""
        if c in SIMPLE_ESCAPES:
            return SIMPLE_ESCAPES[c]
        if c == "x":
            return self.hex_code(a, "x", 2)
        if c == "u":
            return self.hex_code(a, "u", 4)
        if c == "U":
            return self.hex_code(a, "U", 8)
        if c == "N":
            return self.named_code(a)
        return None

    def bad_escape(self, a, c):
        return Bad("bad escape \\" + c, a, ESCAPE_HINTS.get(c, "Python doesn't know this one."))

    def octal_code(self, a, text):
        code = int(text, 8)
        if code > 255:
            raise Bad("octal escape value \\" + text + " outside of range 0-0o377", a)
        return code

    def escape(self, a):
        c = self.peek()
        if c == "":
            raise Bad("bad escape (end of pattern)", a, "Write \\\\ for a backslash.")
        self.i += 1
        if c in "dDsSwW":
            node = self.leaf("cat", a)
            node.what = c
            return node
        if c in "AZbB":
            node = self.leaf("at", a)
            node.what = c
            return node
        code = self.shared_escape(a, c)
        if code is not None:
            return self.literal(a, code)
        if c == "0":
            text = c
            while len(text) < 3 and self.peek() != "" and self.peek() in OCTAL:
                text += self.peek()
                self.i += 1
            return self.literal(a, self.octal_code(a, text))
        if c in DIGITS:
            text = c
            if self.peek() != "" and self.peek() in DIGITS:
                text += self.peek()
                self.i += 1
                if text[0] in OCTAL and text[1] in OCTAL and self.peek() != "" and self.peek() in OCTAL:
                    text += self.peek()
                    self.i += 1
                    return self.literal(a, self.octal_code(a, text))
            return self.reference(a, int(text))
        if c == "k" and self.peek() == "<":
            self.i += 1
            name = self.name_until(">")
            self.note("Python writes \\k<" + name + "> as (?P=" + name + "). Both work here.")
            return self.reference(a, self.group_named(name, a))
        if c in LETTERS:
            raise self.bad_escape(a, c)
        return self.literal(a, ord(c))

    def reference(self, a, index):
        if index > self.groups:
            raise Bad("invalid group reference " + str(index), a,
                      "The pattern has no group with this number before this point.")
        if index in self.open:
            raise Bad("cannot refer to an open group", a)
        self.check_behind(index, a)
        node = self.leaf("ref", a)
        node.index = index
        return node

    def check_behind(self, index, a):
        """A look-behind can only use groups that were finished before it."""
        if self.outside is None:
            return
        if index > self.groups or index in self.open:
            raise Bad("cannot refer to an open group", a)
        if index > self.outside:
            raise Bad("cannot refer to group defined in the same lookbehind subpattern", a)

    # -- sets

    def class_member(self):
        """A character's code, or a letter such as "d" for a kind of character."""
        at = self.i
        c = self.c[at]
        self.i += 1
        if c != "\\":
            return ord(c)
        c = self.peek()
        if c == "":
            raise Bad("bad escape (end of pattern)", at, "Write \\\\ for a backslash.")
        self.i += 1
        if c == "b":
            return 8
        if c in "dDsSwW":
            return c
        code = self.shared_escape(at, c)
        if code is not None:
            return code
        if c in OCTAL:
            text = c
            while len(text) < 3 and self.peek() != "" and self.peek() in OCTAL:
                text += self.peek()
                self.i += 1
            return self.octal_code(at, text)
        if c in DIGITS or c in LETTERS:
            raise self.bad_escape(at, c)
        return ord(c)

    def char_class(self, a):
        negated = self.take("^")
        members = []
        start = self.i
        while True:
            if self.i >= self.n:
                raise Bad("unterminated character set", a, "The [ here is never closed. Write \\[ for the character itself.")
            if self.c[self.i] == "]" and self.i > start:
                self.i += 1
                break
            at = self.i
            low = self.class_member()
            if self.peek() == "-" and self.i + 1 < self.n and self.c[self.i + 1] != "]":
                self.i += 1
                high = self.class_member()
                if isinstance(low, str) or isinstance(high, str) or high < low:
                    raise Bad("bad character range " + "".join(self.c[at:self.i]), at,
                              "A range runs from the smaller character to the larger. Put a - last to mean the character.")
                members.append((low, high))
            elif isinstance(low, str):
                members.append(low)
            else:
                members.append((low, low))
        node = self.leaf("set", a)
        node.negated = negated
        node.members = members
        return node

    # -- groups

    def name_until(self, end):
        start = self.i
        while self.i < self.n and self.c[self.i] != end:
            self.i += 1
        name = "".join(self.c[start:self.i])
        if not self.take(end):
            raise Bad("missing " + end + ", unterminated name", start)
        if name == "":
            raise Bad("missing group name", start)
        if not name.isidentifier():
            raise Bad("bad character in group name '" + name + "'", start,
                      "A name is letters, digits and _, and starts with a letter.")
        return name

    def group_named(self, name, a):
        if name not in self.names:
            raise Bad("unknown group name '" + name + "'", a)
        return self.names[name]

    def close(self, a):
        if not self.take(")"):
            raise Bad("missing ), unterminated subpattern", a, "The ( here is never closed. Write \\( for the character itself.")

    def capture(self, a, name):
        self.groups += 1
        index = self.groups
        if index > 100:
            raise Bad("too many groups", a)
        if name is not None:
            if name in self.names:
                raise Bad("redefinition of group name '" + name + "' as group " + str(index) + "; was group "
                          + str(self.names[name]), a, "Two groups can't share a name.")
            self.names[name] = index
        node = Node("group", a, a)
        node.index = index
        node.name = name
        self.open.append(index)
        node.items = [self.scoped()]
        self.open.remove(index)
        self.close(a)
        node.b = self.i
        self.widths[index] = self.width(node.items[0])
        return node

    def scoped(self):
        return self.alternation()

    def wrap(self, kind, a):
        node = Node(kind, a, a)
        node.items = [self.alternation()]
        self.close(a)
        node.b = self.i
        return node

    def group(self, a, first):
        if not self.take("?"):
            return self.capture(a, None)
        c = self.peek()
        if c == "":
            raise Bad("unexpected end of pattern", self.i)
        self.i += 1
        if c == ":":
            return self.wrap("plain", a)
        if c == ">":
            return self.wrap("atomic", a)
        if c == "=" or c == "!":
            return self.look(a, False, c == "!")
        if c == "#":
            while True:
                if self.i >= self.n:
                    raise Bad("missing ), unterminated comment", a)
                self.i += 1
                if self.c[self.i - 1] == ")":
                    return None
        if c == "P":
            if self.take("<"):
                return self.capture(a, self.name_until(">"))
            if self.take("="):
                name = self.name_until(")")
                return self.reference(a, self.group_named(name, a))
            raise Bad("unknown extension ?P" + self.peek(), a)
        if c == "<":
            if self.peek() == "=" or self.peek() == "!":
                self.i += 1
                return self.look(a, True, self.c[self.i - 1] == "!")
            if self.peek() == "" or not (self.peek() == "_" or self.peek().isalpha()):
                raise Bad("unknown extension ?<" + self.peek(), a)
            name = self.name_until(">")
            self.note("Python writes (?<" + name + ">…) as (?P<" + name + ">…). Both work here.")
            return self.capture(a, name)
        if c == "(":
            return self.condition(a)
        if c in "aimsuxLt-":
            return self.set_flags(a, c, first)
        raise Bad("unknown extension ?" + c, a)

    def look(self, a, behind, negated):
        outermost = behind and self.outside is None
        if outermost:
            self.outside = self.groups
        node = self.wrap("look", a)
        if outermost:
            self.outside = None
        node.behind = behind
        node.negated = negated
        node.size = 0
        if behind:
            low, high = self.width(node.items[0])
            if low != high:
                raise Bad("look-behind requires fixed-width pattern", a,
                          "What comes before must always be the same length, so no + * or ? in here.")
            node.size = low
        return node

    def condition(self, a):
        start = self.i
        while self.i < self.n and self.c[self.i] != ")":
            self.i += 1
        name = "".join(self.c[start:self.i])
        if not self.take(")"):
            raise Bad("missing ), unterminated name", start)
        if name.isdecimal() and name.isascii():
            index = int(name)
            if index == 0:
                raise Bad("bad group number", start)
            self.later.append((index, start))
        else:
            index = self.group_named(name, start)
        self.check_behind(index, start)
        node = Node("cond", a, a)
        node.index = index
        node.items = [self.sequence(False)]
        if self.take("|"):
            node.items.append(self.sequence(False))
            if self.peek() == "|":
                raise Bad("conditional backref with more than two branches", self.i)
        self.close(a)
        node.b = self.i
        return node

    def set_flags(self, a, c, first):
        on, off, removing, seen = 0, 0, False, 0
        while True:
            if c == "-" and not removing:
                removing = True
            elif c == ")" or c == ":":
                break
            elif c in FLAGS and c != "a":
                if removing:
                    off |= FLAGS[c]
                else:
                    on |= FLAGS[c]
                seen += 1
            elif (c == "a" or c == "u") and not removing:
                on |= ASCII if c == "a" else 0
                seen += 1
            elif c == "L":
                raise Bad("bad inline flags: cannot use 'L' flag with a str pattern", a)
            elif c == "":
                raise Bad("missing -, : or )", self.i)
            else:
                raise Bad("unknown flag", self.i - 1, "Python's flags are a, i, m, s, u and x.")
            c = self.peek()
            self.i += 1
        if c == ")":
            if removing:
                raise Bad("missing :", self.i - 1)
            if not first:
                raise Bad("global flags not at the start of the expression", a,
                          "Move this to the very start, or write (?i:…) around the part it is for.")
            self.flags |= on
            return None
        if removing and off == 0:
            raise Bad("missing flag", self.i - 1)
        if on & off:
            raise Bad("bad inline flags: flag turned on and off", a)
        before = self.flags
        self.flags = (before | on) & ~off
        node = self.wrap("plain", a)
        self.flags = before
        node.on = on
        node.off = off
        return node

    def width(self, node):
        """The fewest and most characters a node matches; most is None for no end."""
        kind = node.kind
        if kind in ("lit", "any", "set", "cat"):
            return 1, 1
        if kind in ("at", "look"):
            return 0, 0
        if kind == "ref":
            return self.widths.get(node.index, (0, None))
        inner = [self.width(item) for item in node.items]
        if kind == "alt" or kind == "cond":
            if kind == "cond" and len(inner) == 1:
                inner.append((0, 0))
            tops = [high for low, high in inner]
            return min(low for low, high in inner), None if None in tops else max(tops)
        low = sum(one for one, other in inner)
        tops = [other for one, other in inner]
        high = None if None in tops else sum(tops)
        if kind == "rep":
            low = low * node.lo
            if high == 0 or node.hi == 0:
                high = 0
            else:
                high = None if high is None or node.hi is None else high * node.hi
        return low, high


# ------------------------------------------------------------ characters ----

def is_word(code, ascii_only):
    if ascii_only and code > 127:
        return False
    if code < 128:
        return code == 95 or chr(code).isalnum()
    # Not isalnum(): the keyboard's says yes to a vowel sign, and Python's \w doesn't take one.
    return unicodedata.category(chr(code))[0] in "LN"


def is_digit(code, ascii_only):
    if ascii_only and code > 127:
        return False
    return chr(code).isdecimal()


def is_space(code, ascii_only):
    if ascii_only and code > 127:
        return False
    if ascii_only and 28 <= code <= 31:
        return False
    return chr(code).isspace()


KINDS = {"w": is_word, "d": is_digit, "s": is_space}


# Characters with more than one other case, which lower() and upper() don't tell:
# the long s and the Kelvin sign, the two sigmas, the titlecase digraphs.
MORE_CASES = (
    "Ii\u0130\u0131 Kk\u212a Ss\u017f \xb5\u039c\u03bc \xc5\xe5\u212b \xdf\u1e9e \u01c4\u01c5\u01c6 "
    "\u01c7\u01c8\u01c9 \u01ca\u01cb\u01cc \u01f1\u01f2\u01f3 \u0345\u0399\u03b9\u1fbe \u0390\u1fd3 "
    "\u0392\u03b2\u03d0 \u0395\u03b5\u03f5 \u0398\u03b8\u03d1\u03f4 \u039a\u03ba\u03f0 \u03a0\u03c0\u03d6 "
    "\u03a1\u03c1\u03f1 \u03a3\u03c2\u03c3 \u03a6\u03c6\u03d5 \u03a9\u03c9\u2126 \u03b0\u1fe3 "
    "\u0412\u0432\u1c80 \u0414\u0434\u1c81 \u041e\u043e\u1c82 \u0421\u0441\u1c83 \u0422\u0442\u1c84\u1c85 "
    "\u042a\u044a\u1c86 \u0462\u0463\u1c87 \u1c88\ua64a\ua64b \u1e60\u1e61\u1e9b \u1f80\u1f88 \u1f81\u1f89 "
    "\u1f82\u1f8a \u1f83\u1f8b \u1f84\u1f8c \u1f85\u1f8d \u1f86\u1f8e \u1f87\u1f8f \u1f90\u1f98 \u1f91\u1f99 "
    "\u1f92\u1f9a \u1f93\u1f9b \u1f94\u1f9c \u1f95\u1f9d \u1f96\u1f9e \u1f97\u1f9f \u1fa0\u1fa8 \u1fa1\u1fa9 "
    "\u1fa2\u1faa \u1fa3\u1fab \u1fa4\u1fac \u1fa5\u1fad \u1fa6\u1fae \u1fa7\u1faf \u1fb3\u1fbc \u1fc3\u1fcc "
    "\u1ff3\u1ffc \ufb05\ufb06"
)
_more = {}


def cases(code, ascii_only):
    """The codes that are this character in another case, itself included."""
    if code < 128 and ascii_only:
        return [code, code ^ 32] if chr(code).isalpha() else [code]
    if ascii_only:
        return [code]
    if not _more:
        for word in MORE_CASES.split(" "):
            family = code_points(word)
            for one in family:
                _more[one] = family
    if code in _more:
        return _more[code]
    c = chr(code)
    out = [code]
    for other in (c.lower(), c.upper()):
        got = code_points(other)
        if len(got) == 1 and got[0] not in out:
            out.append(got[0])
    return out


def lowered(code, ascii_only):
    """The code in small letters, which is all a \\1 looks at when the case is ignored."""
    if code == 0x130:
        return code if ascii_only else 0x69
    if ascii_only and code > 127:
        return code
    got = code_points(chr(code).lower())
    return got[0] if len(got) == 1 else code


class CharSet:
    """Characters one step takes. Each character is worked out once a search."""

    def __init__(self, members, negated, flags):
        self.members = members
        self.negated = negated
        self.ignore = bool(flags & IGNORE)
        self.ascii = bool(flags & ASCII)
        self.seen = {}

    def holds(self, code):
        for m in self.members:
            if isinstance(m, str):
                if KINDS[m.lower()](code, self.ascii) == (m.islower()):
                    return True
            elif m[0] <= code <= m[1]:
                return True
        return False

    def test(self, code):
        hit = self.holds(code)
        if not hit and self.ignore:
            for other in cases(code, self.ascii):
                if self.holds(other):
                    hit = True
                    break
        hit = hit != self.negated
        self.seen[code] = hit
        return hit


# --------------------------------------------------------------- program ----

# The search asks "one character?" and "a plain jump?" by order, so the order matters.
(CHAR, SET, ANY, LINE, SPLIT, JUMP, SAVE, REPEAT, WHERE, RESET, LOOP, LOOK, ATOMIC, REF, COND, DONE) = range(16)
GREEDY, LAZY, POSSESSIVE = 0, 1, 2
MODES = {"greedy": GREEDY, "lazy": LAZY, "possessive": POSSESSIVE}


class Program:
    """The pattern as steps: parallel lists of an op and its three arguments."""

    def __init__(self, parser, tree):
        self.op = []
        self.x = []
        self.y = []
        self.z = []
        self.groups = parser.groups
        self.width = parser.width
        self.registers = 0
        self.visits = 0
        self.compile(tree)
        self.emit(DONE)
        self.slots = 2 * self.groups + 2 + self.registers
        self.first = self.starts_with()

    def emit(self, op, x=0, y=0, z=0):
        if len(self.op) >= MOST_PROGRAM:
            raise Bad("the pattern is too large for this tool", 0, "A large {number} on a group makes it grow.")
        self.op.append(op)
        self.x.append(x)
        self.y.append(y)
        self.z.append(z)
        return len(self.op) - 1

    def single(self, node):
        """The op and argument for a node that takes one character, or None."""
        while node.kind in ("plain", "seq") and len(node.items) == 1:
            node = node.items[0]
        if node.kind == "lit":
            if node.flags & IGNORE and len(cases(node.code, bool(node.flags & ASCII))) > 1:
                return SET, CharSet([(node.code, node.code)], False, node.flags)
            return CHAR, node.code
        if node.kind == "any":
            return (ANY if node.flags & DOTALL else LINE), 0
        if node.kind == "cat":
            return SET, CharSet([node.what], False, node.flags)
        if node.kind == "set":
            return SET, CharSet(node.members, node.negated, node.flags)
        return None

    def compile(self, node):
        # Counted, as (?:(?:(?:){99}){99}){99} makes no steps however often it is walked.
        self.visits += 1
        if self.visits > 2 * MOST_PROGRAM:
            raise Bad("the pattern is too large for this tool", 0, "A large {number} on a group makes it grow.")
        kind = node.kind
        one = self.single(node)
        if one is not None:
            self.emit(one[0], one[1])
        elif kind == "seq" or kind == "plain":
            for item in node.items:
                self.compile(item)
        elif kind == "alt":
            ends = []
            for item in node.items[:-1]:
                split = self.emit(SPLIT)
                self.x[split] = split + 1
                self.compile(item)
                ends.append(self.emit(JUMP))
                self.y[split] = len(self.op)
            self.compile(node.items[-1])
            for end in ends:
                self.x[end] = len(self.op)
        elif kind == "group":
            self.emit(SAVE, 2 * node.index)
            self.compile(node.items[0])
            self.emit(SAVE, 2 * node.index + 1)
        elif kind == "at":
            self.emit(WHERE, node.what, node.flags)
        elif kind == "ref":
            self.emit(REF, node.index, node.flags)
        elif kind == "look":
            at = self.emit(LOOK, 0, node.negated, node.size)
            self.compile(node.items[0])
            self.emit(DONE)
            self.x[at] = len(self.op)
        elif kind == "atomic":
            self.atomic(lambda: self.compile(node.items[0]))
        elif kind == "cond":
            at = self.emit(COND, node.index)
            self.compile(node.items[0])
            end = self.emit(JUMP)
            self.y[at] = len(self.op)
            if len(node.items) > 1:
                self.compile(node.items[1])
            self.x[end] = len(self.op)
        elif kind == "rep":
            self.repeat(node)

    def atomic(self, body):
        at = self.emit(ATOMIC)
        body()
        self.emit(DONE)
        self.x[at] = len(self.op)

    def repeat(self, node):
        body = node.items[0]
        mode = MODES[node.mode]
        one = self.single(body)
        if one is not None:
            # One character, repeated: a run to measure rather than a loop.
            self.emit(REPEAT, one, (node.lo, node.hi), mode)
        elif mode == POSSESSIVE:
            self.atomic(lambda: self.loop(body, node.lo, node.hi, GREEDY))
        else:
            self.loop(body, node.lo, node.hi, mode)

    def loop(self, body, lo, hi, mode):
        for _ in range(lo):
            self.compile(body)
        if hi == lo:
            return
        # Where this turn began, kept behind the groups' places.
        register = 2 * self.groups + 2 + self.registers
        if hi is None or self.width(body)[0] == 0:
            self.registers += 1
            self.emit(RESET, register)
        if hi is None:
            at = self.emit(LOOP, register, 0, mode)
            self.compile(body)
            self.emit(JUMP, at)
            self.y[at] = len(self.op)
            return
        if self.width(body)[0] == 0:
            # A turn that takes nothing is the last one.
            turns = []
            for _ in range(hi - lo):
                turns.append(self.emit(LOOP, register, 0, mode))
                self.compile(body)
            for turn in turns:
                self.y[turn] = len(self.op)
            return
        splits = []
        for _ in range(hi - lo):
            splits.append(self.emit(SPLIT))
            self.compile(body)
        for split in splits:
            if mode == LAZY:
                self.x[split] = len(self.op)
                self.y[split] = split + 1
            else:
                self.x[split] = split + 1
                self.y[split] = len(self.op)

    def starts_with(self):
        """The one step every match begins with, to skip places it can't start."""
        pc = 0
        while self.op[pc] == SAVE:
            pc += 1
        if self.op[pc] in (CHAR, SET):
            return self.op[pc], self.x[pc]
        if self.op[pc] == REPEAT and self.y[pc][0] > 0 and self.x[pc][0] in (CHAR, SET):
            return self.x[pc]
        return None


# ---------------------------------------------------------------- search ----

class Match:
    """Where one match and its groups are: spans[0] is the whole of it."""

    def __init__(self, spans):
        self.spans = spans
        self.start = spans[0][0]
        self.end = spans[0][1]


class Search:
    """One pattern on one text. The work is counted in turns of the loop in run(),
    each about 60 of the interpreter's steps; anything that costs more than its
    turn counts itself as several."""

    def __init__(self, program, text, steps=MOST_STEPS, seconds=MOST_SECONDS):
        self.p = program
        self.s = codes(text)[:MOST_TEXT]
        self.n = len(self.s)
        self.chars = [chr(c) for c in self.s]
        self.left = steps
        self.deadline = time.monotonic() + seconds
        self.stopped = False
        self.matches = []

    def text(self, span):
        return None if span is None else "".join(self.chars[span[0]:span[1]])

    def find_all(self):
        """Every match, or those found before the limit with `stopped` set."""
        try:
            at, was_empty = 0, False
            while at <= self.n:
                m = self.find(at, was_empty)
                if m is None:
                    break
                self.matches.append(m)
                was_empty = m.start == m.end
                at = m.end
        except Stopped:
            self.stopped = True
        return self.matches

    def find(self, at, moving):
        """The first match from [at] on. With [moving], one at [at] itself must not be empty."""
        first = self.p.first
        blank = (-1,) * self.p.slots
        while at <= self.n:
            if first is not None:
                began = at
                at = self.skip_to(first, at)
                if at > began:
                    moving = False
                if at >= self.n:
                    return None
            got = self.run(0, at, blank, at if moving else -1)
            if got is not None:
                end, caps = got
                spans = [(at, end)]
                for g in range(1, self.p.groups + 1):
                    a, b = caps[2 * g], caps[2 * g + 1]
                    spans.append((a, b) if a >= 0 and b >= 0 else None)
                self.left -= 1 + self.p.groups // 2
                return Match(spans)
            moving = False
            at += 1
        return None

    def skip_to(self, one, at):
        """The next place from [at] on that holds a character a match can start with."""
        s, n = self.s, self.n
        kind, want = one
        began = at
        if kind == CHAR:
            while at < n and s[at] != want:
                at += 1
        else:
            seen = want.seen
            while at < n:
                hit = seen.get(s[at])
                if hit is None:
                    hit = self.new_to(want, s[at])
                if hit:
                    break
                at += 1
        self.left -= 1 + (at - began) // 4
        return at

    def new_to(self, want, code):
        """Asks a set about a character it hasn't seen yet."""
        self.spend((3 if want.ignore else 1) * (2 + len(want.members) // 3))
        return want.test(code)

    def spend(self, turns):
        self.left -= turns
        if self.left <= 0 or time.monotonic() > self.deadline:
            raise Stopped()

    def word(self, at, ascii_only):
        return 0 <= at < self.n and is_word(self.s[at], ascii_only)

    def where(self, what, flags, pos):
        s, n = self.s, self.n
        if what == "^":
            return pos == 0 or (flags & MULTI and s[pos - 1] == 10)
        if what == "$":
            if flags & MULTI:
                return pos == n or s[pos] == 10
            return pos == n or (pos == n - 1 and s[pos] == 10)
        if what == "A":
            return pos == 0
        if what == "Z":
            return pos == n
        if n == 0:
            return False
        ascii_only = bool(flags & ASCII)
        edge = self.word(pos - 1, ascii_only) != self.word(pos, ascii_only)
        return edge == (what == "b")

    def reach(self, one, pos, most):
        """Where a run of one kind of character that starts at [pos] ends, after at most [most]."""
        s, n = self.s, self.n
        stop = n if most is None else min(n, pos + most)
        kind, want = one
        at = pos
        if kind == ANY:
            return max(pos, stop)
        if kind == LINE:
            while at < stop and s[at] != 10:
                at += 1
        elif kind == CHAR:
            while at < stop and s[at] == want:
                at += 1
        else:
            seen = want.seen
            while at < stop:
                hit = seen.get(s[at])
                if hit is None:
                    hit = self.new_to(want, s[at])
                if not hit:
                    break
                at += 1
        self.left -= (at - pos) // 4
        return at

    def run(self, pc, pos, caps, barred):
        """Runs the steps from [pc] at [pos]. Gives (end, groups) or None.
        [barred] is an end not to accept, for a match that has to move on."""
        op, x, y, z = self.p.op, self.p.x, self.p.y, self.p.z
        s, n = self.s, self.n
        # Turns are counted down here and handed in a hundred at a time.
        left = 100
        self.spend(2)
        # What to go back to: (kind, pc, pos, caps, extra). Kind 0 goes on from
        # there; 1 is a greedy run that can end anywhere from extra to pos;
        # 2 is a lazy run that can take extra more (None for no end).
        waiting = []
        while True:
            left -= 1
            if left == 0:
                self.spend(100)
                if len(waiting) > MOST_WAITING:
                    raise Stopped()
                left = 100
            o = op[pc]
            if o < SPLIT:
                if pos < n:
                    if o == CHAR:
                        hit = s[pos] == x[pc]
                    elif o == SET:
                        hit = x[pc].seen.get(s[pos])
                        if hit is None:
                            hit = self.new_to(x[pc], s[pos])
                    else:
                        hit = o == ANY or s[pos] != 10
                    if hit:
                        pos += 1
                        pc += 1
                        continue
            elif o < REPEAT:
                if o == SPLIT:
                    waiting.append((0, y[pc], pos, caps, 0))
                    pc = x[pc]
                    continue
                if o == SAVE:
                    k = x[pc]
                    caps = caps[:k] + (pos,) + caps[k + 1:]
                    pc += 1
                    continue
                pc = x[pc]
                continue
            elif o == REPEAT:
                lo, hi = y[pc]
                self.left -= 1
                if z[pc] == LAZY:
                    end = self.reach(x[pc], pos, lo)
                    if end - pos == lo:
                        waiting.append((2, pc, end, caps, None if hi is None else hi - lo))
                        pos = end
                        pc += 1
                        continue
                else:
                    end = self.reach(x[pc], pos, hi)
                    if end - pos >= lo:
                        if z[pc] != POSSESSIVE and end - pos > lo:
                            waiting.append((1, pc + 1, end - 1, caps, pos + lo))
                        pos = end
                        pc += 1
                        continue
            elif o == LOOP:
                # A turn that took nothing would go round for ever: leave after it.
                k = x[pc]
                if caps[k] == pos:
                    pc = y[pc]
                    continue
                turn = caps[:k] + (pos,) + caps[k + 1:]
                if z[pc] == LAZY:
                    waiting.append((0, pc + 1, pos, turn, 0))
                    pc = y[pc]
                else:
                    waiting.append((0, y[pc], pos, caps, 0))
                    caps = turn
                    pc += 1
                continue
            elif o == DONE:
                if pos != barred:
                    self.left -= 100 - left
                    return pos, caps
            elif o == WHERE:
                self.left -= 1
                if self.where(x[pc], y[pc], pos):
                    pc += 1
                    continue
            elif o == RESET:
                k = x[pc]
                caps = caps[:k] + (-1,) + caps[k + 1:]
                pc += 1
                continue
            elif o == REF:
                a, b = caps[2 * x[pc]], caps[2 * x[pc] + 1]
                if a >= 0 and b >= 0 and self.same(a, b, pos, y[pc]):
                    pos += b - a
                    pc += 1
                    continue
            elif o == COND:
                pc = pc + 1 if caps[2 * x[pc] + 1] >= 0 else y[pc]
                continue
            elif o == ATOMIC:
                got = self.run(pc + 1, pos, caps, -1)
                if got is not None:
                    pos, caps = got
                    pc = x[pc]
                    continue
            elif o == LOOK:
                start = pos - z[pc]
                got = self.run(pc + 1, start, caps, -1) if start >= 0 else None
                if (got is None) == y[pc]:
                    if got is not None:
                        caps = got[1]
                    pc = x[pc]
                    continue
            # Nothing more here: back to the last place with another way on.
            while True:
                if not waiting:
                    self.left -= 100 - left
                    return None
                kind, pc, pos, caps, extra = waiting.pop()
                if kind == 0:
                    break
                if kind == 1:
                    if op[pc] == CHAR:
                        # Straight to the last place in the run that the next step can take.
                        want, began = x[pc], pos
                        while pos >= extra and (pos >= n or s[pos] != want):
                            pos -= 1
                        self.left -= (began - pos) // 3
                        if pos < extra:
                            continue
                    if pos > extra:
                        waiting.append((1, pc, pos - 1, caps, extra))
                    break
                if extra == 0:
                    continue
                self.left -= 1
                if self.reach(x[pc], pos, 1) == pos:
                    continue
                pos += 1
                waiting.append((2, pc, pos, caps, None if extra is None else extra - 1))
                pc += 1
                break

    def same(self, a, b, pos, flags):
        """Whether the text from [a] to [b] is also what comes at [pos]."""
        size = b - a
        if pos + size > self.n:
            return False
        s = self.s
        self.left -= 1
        if not flags & IGNORE:
            return s[a:b] == s[pos:pos + size]
        ascii_only = bool(flags & ASCII)
        for i in range(size):
            if s[a + i] != s[pos + i]:
                self.left -= 3
                if lowered(s[a + i], ascii_only) != lowered(s[pos + i], ascii_only):
                    return False
        self.left -= size // 4
        return True


# --------------------------------------------------------------- pattern ----

class Pattern:
    """A pattern read and ready to run. Raises Bad when it can't be read."""

    def __init__(self, source, flags=""):
        mask = 0
        for f in flags:
            mask |= FLAGS[f]
        self.chars = [chr(c) for c in codes(source)]
        parser = Parser(self.chars, mask)
        self.tree = parser.parse()
        self.flags = parser.flags
        self.names = parser.names
        self.groups = parser.groups
        self.notes = parser.notes
        self.program = Program(parser, self.tree)

    def search(self, text, steps=MOST_STEPS, seconds=MOST_SECONDS):
        found = Search(self.program, text, steps, seconds)
        found.find_all()
        return found

    def source(self, node):
        return "".join(self.chars[node.a:node.b])

    def group_labels(self):
        """Each group's name in the results: "1", or "2 year" for a named one."""
        by_index = {index: name for name, index in self.names.items()}
        return [str(i) + (" " + by_index[i] if i in by_index else "") for i in range(1, self.groups + 1)]


def escape(text):
    """The text as a pattern that matches exactly it."""
    out = []
    for c in codes(text):
        c = chr(c)
        if c == "\n":
            out.append("\\n")
        elif c in "\\.^$*+?{}[]|()":
            out.append("\\" + c)
        else:
            out.append(c)
    return "".join(out)


# ----------------------------------------------------------- replacement ----

def template(source, pattern):
    """A replacement as a list of text and group numbers. $1, ${1}, ${name},
    $& and $$ as most tools write them, and Python's \\1 and \\g<name>."""
    out = []
    chars = [chr(c) for c in codes(source)]
    n = len(chars)

    def add(text):
        if out and isinstance(out[-1], str):
            out[-1] += text
        else:
            out.append(text)

    def group(name, at):
        if name.isdecimal() and name.isascii():
            index = int(name)
            if index > pattern.groups:
                raise Bad("There is no group " + name + ".", at)
        elif name in pattern.names:
            index = pattern.names[name]
        else:
            raise Bad("There is no group called " + (name or "nothing") + ".", at)
        out.append(index)

    def number(at):
        """The digits at [at] that name a group: two when there are that many groups."""
        two = "".join(chars[at:at + 2])
        if len(two) == 2 and two[1] in DIGITS and int(two) <= pattern.groups:
            return two
        return two[0]

    def braced(at, end):
        stop = at
        while stop < n and chars[stop] != end:
            stop += 1
        return stop

    i = 0
    while i < n:
        c = chars[i]
        after = chars[i + 1] if i + 1 < n else ""
        if c == "$" and after != "":
            if after == "$":
                add("$")
                i += 2
                continue
            if after == "&":
                out.append(0)
                i += 2
                continue
            if after in DIGITS:
                digits = number(i + 1)
                group(digits, i)
                i += 1 + len(digits)
                continue
            if after in "{<":
                stop = braced(i + 2, "}" if after == "{" else ">")
                if stop < n:
                    group("".join(chars[i + 2:stop]), i)
                    i = stop + 1
                    continue
        if c == "\\" and after != "":
            if after == "g" and i + 2 < n and chars[i + 2] == "<":
                stop = braced(i + 3, ">")
                if stop < n:
                    group("".join(chars[i + 3:stop]), i)
                    i = stop + 1
                    continue
            if after in DIGITS:
                digits = number(i + 1)
                group(digits, i)
                i += 1 + len(digits)
                continue
            if after in SIMPLE_ESCAPES:
                add(chr(SIMPLE_ESCAPES[after]))
                i += 2
                continue
            if after in "\\$":
                add(after)
                i += 2
                continue
        add(c)
        i += 1
    return out


def replace(found, parts):
    """The text with every match replaced, or None when it comes out too long."""
    if len(found.matches) * len(parts) > MOST_RESULT:
        return None
    done, pieces, size, at = "", [], 0, 0

    def put(text):
        pieces.append(text)
        return len(text)

    for m in found.matches:
        size += put("".join(found.chars[at:m.start]))
        for part in parts:
            if isinstance(part, str):
                size += put(part)
            elif m.spans[part] is not None:
                size += put(found.text(m.spans[part]))
        at = m.end
        if size > MOST_RESULT:
            return None
        if len(pieces) > 4000:
            done += "".join(pieces)
            pieces.clear()
    size += put("".join(found.chars[at:]))
    return None if size > MOST_RESULT else done + "".join(pieces)
