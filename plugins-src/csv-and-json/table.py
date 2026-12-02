# Reading and writing CSV, and turning JSON records into rows.
#
# The reader is written out by hand rather than taken from the csv module so
# that it walks the text once, in order: the keyboard's strings are made of
# grapheme clusters, where "\r\n" is one character, so line ends are made
# "\n" before anything else looks at them.

import json
import math
import re

# The interpreter's lists hold 10,000 items.
MAX_ROWS = 10_000

# How deep "Nested objects as columns" follows objects inside objects.
MAX_DEPTH = 8

DELIMITERS = [",", ";", "\t", "|"]

_INT = re.compile(r"-?(0|[1-9][0-9]*)")
_FLOAT = re.compile(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][-+]?[0-9]+)?")


def guess_delimiter(text, extension=""):
    """The cell separator: from the extension when it says, else the one the first line uses most."""
    if extension in ("tsv", "tab"):
        return "\t"
    if extension == "psv":
        return "|"
    first = text.split("\n", 1)[0]
    best = ","
    for d in DELIMITERS:
        if first.count(d) > first.count(best):
            best = d
    return best


def read_csv(text, delimiter=","):
    """Rows of cells. Quoted cells may hold the delimiter, line ends and "" for a quote.
    Blank lines are skipped."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    rows = []
    row = []
    cell = []
    quoted = False      # inside "..."
    closed = False      # a quote just closed: a second one is a literal quote
    for ch in text:
        if quoted:
            if ch == '"':
                quoted = False
                closed = True
            else:
                cell.append(ch)
            continue
        if closed and ch == '"':
            cell.append('"')
            quoted = True
            closed = False
            continue
        closed = False
        if ch == '"' and not cell:
            quoted = True
        elif ch == delimiter:
            row.append("".join(cell))
            cell = []
        elif ch == "\n":
            row.append("".join(cell))
            cell = []
            if row != [""]:
                if len(rows) >= MAX_ROWS:
                    raise ValueError("The file has more than 10,000 rows")
                rows.append(row)
            row = []
        else:
            cell.append(ch)
    if quoted:
        raise ValueError("A quoted cell in row " + str(len(rows) + 1) + " never ends")
    if cell or row:
        row.append("".join(cell))
        if row != [""]:
            if len(rows) >= MAX_ROWS:
                raise ValueError("The file has more than 10,000 rows")
            rows.append(row)
    return rows


def typed(cell):
    """A cell as JSON would have it: a number, true, false, or null when empty; else the text.
    Numbers with a leading zero, such as 007, and longer than 16 characters stay text."""
    if cell == "":
        return None
    if cell == "true" or cell == "TRUE" or cell == "True":
        return True
    if cell == "false" or cell == "FALSE" or cell == "False":
        return False
    if len(cell) > 16:
        # Long digit runs are IDs and card numbers: a number would lose digits.
        return cell
    if _INT.fullmatch(cell):
        return int(cell)
    if _FLOAT.fullmatch(cell):
        number = float(cell)
        # 1e999 is not a number JSON can write.
        return cell if math.isinf(number) else number
    return cell


def header_names(row):
    """The header row with blanks named "column 3" and repeats numbered "price 2", so every key is different."""
    names = []
    seen = set()
    for i, raw in enumerate(row):
        name = raw.strip() or "column " + str(i + 1)
        base = name
        n = 2
        while name in seen:
            name = base + " " + str(n)
            n += 1
        seen.add(name)
        names.append(name)
    return names


def records(rows, types):
    """Rows under a header as dicts. A row longer than the header gets "column N" keys; a shorter one, empty cells."""
    header = header_names(rows[0])
    out = []
    for row in rows[1:]:
        while len(header) < len(row):
            header.append("column " + str(len(header) + 1))
        record = {}
        for i, key in enumerate(header):
            cell = row[i] if i < len(row) else ""
            record[key] = typed(cell) if types else cell
        out.append(record)
    return out


# ---- JSON to rows -------------------------------------------------------------


def pick_records(data):
    """The list of records in [data]: the list itself, the longest list of objects
    in an object (as in {"results": [...]}), or the object alone as one record."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        best = None
        for value in data.values():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                if best is None or len(value) > len(best):
                    best = value
        return best if best is not None else [data]
    raise ValueError("The file holds a single value, not a list of records")


def flatten(record, prefix="", depth=0, into=None):
    """{"a": {"b": 1}} as {"a.b": 1}. Lists, and objects past MAX_DEPTH, stay whole."""
    if into is None:
        into = {}
    for key, value in record.items():
        name = prefix + str(key)
        if isinstance(value, dict) and value and depth < MAX_DEPTH:
            flatten(value, name + ".", depth + 1, into)
        else:
            into[name] = value
    return into


def cell_text(value):
    """A JSON value as a cell: text as it is, null empty, lists and objects as JSON."""
    if value is None:
        return ""
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return json.dumps(value)
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def rows_of(items, nested_columns):
    """[items] as a header (or None) and rows of cell text.
    Objects share one header, every key in the order first seen; lists are rows as
    they are; anything else is one "value" column."""
    if len(items) > MAX_ROWS:
        raise ValueError("The file has more than 10,000 records")
    if items and all(isinstance(item, list) for item in items):
        return None, [[cell_text(v) for v in item] for item in items]
    header = []
    known = set()
    flat = []
    for item in items:
        if isinstance(item, dict):
            item = flatten(item) if nested_columns else {str(k): v for k, v in item.items()}
        else:
            item = {"value": item}
        for key in item:
            if key not in known:
                known.add(key)
                header.append(key)
        flat.append(item)
    rows = [[cell_text(item.get(key)) for key in header] for item in flat]
    return header, rows


def csv_line(cells, delimiter):
    """One CSV line: a cell is quoted when it holds the delimiter, a quote or a line end."""
    out = []
    for cell in cells:
        # One kind of line end inside a cell, so the checks below see it.
        cell = cell.replace("\r\n", "\n")
        if delimiter in cell or '"' in cell or "\n" in cell or "\r" in cell:
            cell = '"' + cell.replace('"', '""') + '"'
        out.append(cell)
    return delimiter.join(out) + "\r\n"
