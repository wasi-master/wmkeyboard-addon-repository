# Tests for CSV and JSON, run by tools/test_plugins.py under wmpy.

import base64
import json

import main
import table


def file(name, text=None, data=None, **options):
    stem, _, ext = name.rpartition(".")
    r = {"id": "x", "to": "x", "options": options, "name": name, "stem": stem, "extension": ext,
         "mime": "", "size": len(text or "")}
    if text is not None:
        r["text"] = text
    if data is not None:
        r["data"] = data
    return r


def out(reply):
    """The text a reply saves, from "text" or from base64 "data"; and it must fit the answer."""
    assert len(json.dumps({"value": reply})) < 100000, "reply too long"
    if "text" in reply:
        return reply["text"]
    return base64.b64decode(reply["data"]).decode("utf-8")


def refused(fn, request):
    try:
        fn(request)
    except ValueError as e:
        return str(e)
    raise AssertionError("not refused")


# ---- CSV to JSON --------------------------------------------------------------

def test_csv_to_records():
    text = out(main.csv_to_json(file("people.csv", "name,age\nAsha,31\nBen,4\n", header=True, types=False)))
    assert json.loads(text) == [{"name": "Asha", "age": "31"}, {"name": "Ben", "age": "4"}], text
    assert text.startswith("[\n  {\n    \"name\"")


def test_quotes_commas_and_line_ends():
    csv = 'a,b\r\n"x, y","say ""hi""\r\nagain"\r\n"",z\r\n'
    rows = json.loads(out(main.csv_to_json(file("q.csv", csv, header=True))))
    assert rows == [{"a": "x, y", "b": 'say "hi"\nagain'}, {"a": "", "b": "z"}], rows


def test_delimiter_is_guessed():
    rows = json.loads(out(main.csv_to_json(file("eu.csv", "name;price\nTee;12,50\n", header=True))))
    assert rows == [{"name": "Tee", "price": "12,50"}], rows
    rows = json.loads(out(main.csv_to_json(file("t.tsv", "a\tb,c\n1\t2,3\n", header=True))))
    assert rows == [{"a": "1", "b,c": "2,3"}], rows


def test_reading_types():
    csv = "n,f,big,zip,t,e,s\n42,-1.5e3,12345678901234567890,007,TRUE,,x\n"
    rows = json.loads(out(main.csv_to_json(file("t.csv", csv, header=True, types=True))))
    assert rows == [{"n": 42, "f": -1500.0, "big": "12345678901234567890", "zip": "007", "t": True, "e": None, "s": "x"}], rows


def test_without_header_rows_are_lists():
    rows = json.loads(out(main.csv_to_json(file("r.csv", "1,2\n3,4\n", header=False, types=True))))
    assert rows == [[1, 2], [3, 4]], rows


def test_one_record_per_line():
    text = out(main.csv_to_json(file("p.csv", "a,b\n1,2\n3,4\n", header=True, layout="One record per line")))
    assert text == '[\n  {"a": "1", "b": "2"},\n  {"a": "3", "b": "4"}\n]\n', text


def test_header_names_are_made_unique():
    rows = json.loads(out(main.csv_to_json(file("h.csv", "x,,x\n1,2,3,4\n5\n", header=True))))
    assert rows == [{"x": "1", "column 2": "2", "x 2": "3", "column 4": "4"},
                    {"x": "5", "column 2": "", "x 2": "", "column 4": ""}], rows


def test_blank_lines_are_skipped():
    rows = json.loads(out(main.csv_to_json(file("b.csv", "a\n\n1\n\n", header=True))))
    assert rows == [{"a": "1"}], rows


def test_csv_refusals():
    assert "never ends" in refused(main.csv_to_json, file("u.csv", 'a\n"open\n', header=True))
    assert "nothing under it" in refused(main.csv_to_json, file("h.csv", "a,b\n", header=True))
    assert "no rows" in refused(main.csv_to_json, file("e.csv", "\n\n", header=True))
    assert "32 KB" in refused(main.csv_to_json, file("big.csv"))
    assert "not a text file" in refused(main.csv_to_json, file("bin.csv", data="AAE="))


def test_text_in_other_scripts_fits_the_answer():
    # 500 rows of Bengali, just under 32 KB. The keyboard's Python writes
    # these letters as they are, so the JSON fits as text there; CPython
    # escapes each as \\uXXXX, which is too long, so it goes back as UTF-8
    # bytes. Either way the rows arrive whole and the answer fits.
    row = "নাম,শহর\n" + "আশা রহমান,ঢাকা বাংলাদেশ\n" * 500
    assert len(row.encode("utf-8")) <= 32768
    reply = main.csv_to_json(file("bn.csv", row, header=True))
    assert "text" in reply or "data" in reply, list(reply)
    rows = json.loads(out(reply))
    assert len(rows) == 500 and rows[0] == {"নাম": "আশা রহমান", "শহর": "ঢাকা বাংলাদেশ"}


def test_too_big_a_result_is_refused():
    csv = "a,b,c,d,e,f,g,h\n" + "1,2,3,4,5,6,7,8\n" * 2000
    assert "One record per line" in refused(main.csv_to_json, file("w.csv", csv, header=True))
    assert "too big" in refused(main.csv_to_json, file("w.csv", csv, header=True, layout="One record per line"))


# ---- JSON to CSV --------------------------------------------------------------

def test_records_to_csv():
    data = [{"name": "Asha", "age": 31, "address": {"city": "Dhaka"}, "tags": ["a", "b"]},
            {"name": "Ben, Jr.", "ok": True, "note": 'say "hi"', "age": None}]
    text = out(main.json_to_csv(file("p.json", json.dumps(data), delimiter="Comma", nested=True, excel=False)))
    assert text == ('name,age,address.city,tags,ok,note\r\n'
                    'Asha,31,Dhaka,"[""a"",""b""]",,\r\n'
                    '"Ben, Jr.",,,,true,"say ""hi"""\r\n'), text


def test_nested_off_keeps_objects_whole():
    text = out(main.json_to_csv(file("p.json", '[{"a": {"b": 1}}]', nested=False)))
    assert text == 'a\r\n"{""b"":1}"\r\n', text


def test_semicolon_and_excel_mark():
    text = out(main.json_to_csv(file("p.json", '[{"a": "1,5", "b": "x;y"}]', delimiter="Semicolon", excel=True)))
    assert text == '﻿a;b\r\n1,5;"x;y"\r\n', text


def test_records_inside_an_object():
    text = out(main.json_to_csv(file("api.json", '{"count": 2, "results": [{"id": 1}, {"id": 2}]}')))
    assert text == "id\r\n1\r\n2\r\n", text


def test_lists_and_values():
    assert out(main.json_to_csv(file("m.json", "[[1, 2], [3, \"x\"]]"))) == "1,2\r\n3,x\r\n"
    assert out(main.json_to_csv(file("v.json", '["a", 2]'))) == "value\r\na\r\n2\r\n"
    assert out(main.json_to_csv(file("o.json", '{"a": 1}'))) == "a\r\n1\r\n"


def test_json_lines():
    text = out(main.json_to_csv(file("log.jsonl", '{"a": 1}\r\n\r\n{"a": 2, "b": "x"}\n')))
    assert text == "a,b\r\n1,\r\n2,x\r\n", text


def test_json_refusals():
    assert "not valid JSON" in refused(main.json_to_csv, file("bad.json", "{oops"))
    assert "Line 2" in refused(main.json_to_csv, file("bad.jsonl", '{"a": 1}\n{oops'))
    assert "single value" in refused(main.json_to_csv, file("n.json", "42"))
    assert "no records" in refused(main.json_to_csv, file("e.json", "[]"))


def test_cells_with_line_ends_are_quoted():
    text = out(main.json_to_csv(file("n.json", '[{"a": "one\\r\\ntwo"}]')))
    assert text == 'a\r\n"one\ntwo"\r\n', repr(text)


def test_round_trip():
    csv = 'id,name,note\r\n1,Asha,"x, y"\r\n2,Ben,"two\nlines"\r\n'
    records = out(main.csv_to_json(file("r.csv", csv, header=True)))
    back = out(main.json_to_csv(file("r.json", records)))
    assert back == csv, repr(back)


# ---- Pretty and minified ------------------------------------------------------

def test_pretty():
    reply = main.pretty(file("cfg.json", '{"b":1,"a":[1,2],"t":"অ"}', indent="4 spaces", sort=True))
    assert reply["name"] == "cfg-pretty", reply
    assert out(reply) == '{\n    "a": [\n        1,\n        2\n    ],\n    "b": 1,\n    "t": "অ"\n}\n', out(reply)
    assert out(main.pretty(file("c.json", '{"a":1}', indent="Tab"))) == '{\n\t"a": 1\n}\n'
    assert out(main.pretty(file("c.json", '{"b":1,"a":2}'))) == '{\n  "b": 1,\n  "a": 2\n}\n'


def test_minify():
    reply = main.minify(file("cfg.json", '{\n  "a": [1, 2],\n  "b": {"c": "d"}\n}\n'))
    assert reply == {"text": '{"a":[1,2],"b":{"c":"d"}}', "name": "cfg.min"}, reply


# ---- The reader on its own ----------------------------------------------------

def test_reader_details():
    assert table.read_csv('a,"b""c",d') == [["a", 'b"c', "d"]]
    assert table.read_csv('"",x\n') == [["", "x"]]
    assert table.read_csv('5" screen,x') == [['5" screen', "x"]]
    assert table.read_csv("a\rb\r") == [["a"], ["b"]]
    assert table.guess_delimiter("a|b|c\n", "") == "|"
    assert table.guess_delimiter("abc\n", "") == ","
