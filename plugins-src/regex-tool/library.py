# What the plugin knows by heart: the common patterns, the syntax list and the
# Build page's pieces. tests check that every pattern here finds what it says.

# (name, pattern, flags, replacement, what it finds, an example it matches whole)
PATTERNS = [
    ("Email address", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "", "", "Names such as sam.lee+news@mail.example.org",
     "sam.lee+news@mail.example.org"),
    ("Web address", r"https?://[^\s<>\"']+[^\s<>\"'.,;:!?)\]]", "", "", "http and https links, without the full stop after one",
     "https://example.com/a?b=1"),
    ("Phone number", r"(?<![\w.])\+?\d[\d ()-]{6,16}\d(?![\w-])", "", "", "8 to 18 digits, spaces, brackets and dashes",
     "+44 (20) 7946-0958"),
    ("Date, year first", r"\b(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b", "", r"$3/$2/$1", "2026-03-14, turned into 14/03/2026",
     "2026-03-14"),
    ("Date, day first", r"\b(0?[1-9]|[12]\d|3[01])[/.](0?[1-9]|1[0-2])[/.](\d{4})\b", "", r"$3-$2-$1", "14/03/2026 or 14.3.2026",
     "14/03/2026"),
    ("Time", r"\b([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?\b", "", "", "9:05, 21:40 or 21:40:15", "21:40:15"),
    ("IPv4 address", r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b", "", "", "Four numbers from 0 to 255",
     "192.168.1.20"),
    ("Number", r"(?<![\w.])-?\d+(?:[.,]\d+)*(?!\w)", "", "", "12, -3.5 or 1,024.50", "1,024.50"),
    ("Hashtag", r"(?<!\w)#\w+", "", "", "#keyboard", "#keyboard"),
    ("Mention", r"(?<!\w)@\w[\w.]*\w", "", "", "@sam.lee", "@sam.lee"),
    ("Hex color", r"#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3})\b", "i", "", "#1E88E5 or #fff", "#1E88E5"),
    ("UUID", r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b", "i", "", "8-4-4-4-12 letters and digits",
     "123e4567-e89b-12d3-a456-426614174000"),
    ("MAC address", r"\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", "i", "", "00:1A:2B:3C:4D:5E", "00:1A:2B:3C:4D:5E"),
    ("Text in quotes", r"\"([^\"\n]*)\"", "", r"“$1”", "Straight quotes, turned into curly ones", "\"so far\""),
    ("Text in brackets", r"\(([^()\n]*)\)", "", "", "(like this)", "(like this)"),
    ("HTML tag", r"</?[a-z][^<>]*>", "i", "", "<b> and </b>, to take out", "<a href=\"x\">"),
    ("Markdown link", r"\[([^\]\n]+)\]\(([^)\s]+)\)", "", r"$1: $2", "[text](address)", "[docs](https://example.com)"),
    ("Same word twice", r"\b(\w+)\s+\1\b", "i", r"$1", "the the, turned into the", "the the"),
    ("Two spaces or more", r" {2,}", "", " ", "Extra spaces, turned into one", "   "),
    ("Spaces at a line's end", r"[ \t]+$", "m", "", "To take out", "  "),
    ("Empty lines", r"^[ \t]*\n", "m", "", "To take out", "\n"),
]

# (heading, [(what to write, what it means)])
SYNTAX = [
    ("Characters", [
        (".", "Any character except a line end. With Dot takes line ends on, those too."),
        ("\\d", "A digit"),
        ("\\D", "Anything but a digit"),
        ("\\w", "A letter, digit or _, in any language"),
        ("\\W", "Anything but a letter, digit or _"),
        ("\\s", "A space, tab or line end"),
        ("\\S", "Anything but a space, tab or line end"),
        ("[abc]", "One of a, b or c"),
        ("[^abc]", "Anything except a, b or c"),
        ("[a-z]", "One character from a to z"),
        ("[a-zA-Z0-9]", "One letter from A to Z in either case, or a digit"),
    ]),
    ("How many", [
        ("*", "What is before it, any number of times or none"),
        ("+", "What is before it, once or more"),
        ("?", "What is before it, once or not at all"),
        ("{3}", "Exactly 3 times"),
        ("{2,5}", "2 to 5 times"),
        ("{2,}", "2 times or more"),
        ("*?", "As few as will do. +? ?? and {2,5}? too."),
        ("*+", "As many as it can, and never gives any back. ++ ?+ and {2,5}+ too."),
    ]),
    ("Places", [
        ("^", "The start of the text. With Multiline on, of each line."),
        ("$", "The end of the text. With Multiline on, of each line."),
        ("\\b", "A word's edge"),
        ("\\B", "Anywhere but a word's edge"),
        ("\\A", "The start of the text, whatever Multiline is"),
        ("\\Z", "The very end of the text, whatever Multiline is"),
    ]),
    ("Groups and choices", [
        ("a|b", "a or b"),
        ("(abc)", "A group: kept, and numbered from 1 by its opening bracket"),
        ("(?P<name>abc)", "A group with a name. (?<name>abc) works here too."),
        ("(?:abc)", "A group that isn't kept"),
        ("\\1", "The same text group 1 took"),
        ("(?P=name)", "The same text the named group took. \\k<name> works here too."),
        ("(?>abc)", "A group that never gives back what it took"),
        ("(?(1)a|b)", "a if group 1 matched, else b"),
    ]),
    ("Before and after", [
        ("(?=abc)", "Only if abc comes next"),
        ("(?!abc)", "Only if abc doesn't come next"),
        ("(?<=abc)", "Only if abc comes just before. It has to be a fixed length."),
        ("(?<!abc)", "Only if abc doesn't come just before"),
    ]),
    ("Special characters", [
        ("\\.", "A dot. Put \\ before any of . ^ $ * + ? { } [ ] ( ) | \\ to mean the character."),
        ("\\\\", "A backslash"),
        ("\\n", "A line end"),
        ("\\t", "A tab"),
        ("\\x41", "The character with this hex code, here A"),
        ("\\u09e7", "The same with four digits, here ১"),
    ]),
    ("Flags inside the pattern", [
        ("(?i)", "Ignore case, at the very start"),
        ("(?m)", "Multiline, at the very start"),
        ("(?s)", "Dot takes line ends, at the very start"),
        ("(?x)", "Verbose, at the very start: spaces and # comments don't count"),
        ("(?i:abc)", "Ignore case in this part only"),
        ("(?#note)", "A note, which matches nothing"),
    ]),
    ("In a replacement", [
        ("$1", "What group 1 took. ${1} when a digit comes after it."),
        ("${name}", "What the named group took"),
        ("$&", "The whole match"),
        ("$$", "A dollar sign"),
        ("\\1", "Python's way to write group 1. \\g<1> and \\g<name> work too."),
        ("\\n", "A line end. \\t is a tab."),
    ]),
]

# The Build page: rows of keys, and what each adds when it isn't its own label.
PIECES = [
    ("Characters", [[".", "\\d", "\\w", "\\s"], ["[a-z]", "[0-9]", "[abc]", "[^abc]"], ["\\D", "\\W", "\\S", "\\n"]]),
    ("How many", [["*", "+", "?", "{3}"], ["{2,5}", "{2,}", "*?", "+?"]]),
    ("Places", [["^", "$", "\\b", "\\B"]]),
    ("Groups", [["(", "(?:", "(?P<name>", ")"], ["|", "\\1", "(?=", "(?!"], ["(?<=", "(?<!", "(?>", "(?i:"]]),
    ("The character itself", [["\\.", "\\*", "\\+", "\\?", "\\\\"], ["\\(", "\\)", "\\[", "\\$", "\\^"]]),
]


def look_up(words):
    """The syntax list, or the rows of it that hold every word typed."""
    wanted = words.casefold().split()
    if not wanted:
        return SYNTAX
    out = []
    for heading, rows in SYNTAX:
        hits = []
        for row in rows:
            hay = (heading + " " + row[0] + " " + row[1]).casefold()
            if all(w in hay for w in wanted):
                hits.append(row)
        if hits:
            out.append((heading, hits))
    return out
