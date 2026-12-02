# Tests for Pictures to PDF, run by tools/test_plugins.py under wmpy.
# The keyboard draws the PDF; these check the recipe and name it is sent.

import json

import main


def picture(stem):
    return {"name": stem + ".jpg", "stem": stem, "extension": "jpg", "mime": "image/jpeg",
            "size": 2400000, "image": {"width": 4000, "height": 3000}}


def request(files, **options):
    chosen = {"page": "A4", "margin": "Thin"}
    chosen.update(options)
    return {"id": "pdf", "to": "pdf", "options": chosen, "files": files}


def test_many_pictures_make_one_pdf():
    reply = main.to_pdf(request([picture("IMG_1"), picture("IMG_2"), picture("IMG_3")]))
    assert reply == {"pdf": {"page": "a4", "margin": 5}, "name": "IMG_1 and 2 more"}, reply


def test_one_picture_keeps_its_name():
    assert main.to_pdf(request([picture("Receipt")]))["name"] == "Receipt"


def test_every_page_and_margin():
    pages = {"A4": "a4", "Letter": "letter", "Fit each picture": "fit"}
    margins = {"None": 0, "Thin": 5, "Normal": 10, "Wide": 20}
    for page in pages:
        for margin in margins:
            pdf = main.to_pdf(request([picture("a")], page=page, margin=margin))["pdf"]
            assert pdf == {"page": pages[page], "margin": margins[margin]}, (page, margin, pdf)


def test_no_options_is_a4_without_margin():
    reply = main.to_pdf({"id": "pdf", "to": "pdf", "options": {}, "files": [picture("a")]})
    assert reply["pdf"] == {"page": "a4", "margin": 0}, reply


def test_reply_is_plain_json():
    reply = main.to_pdf(request([picture("a"), picture("b")]))
    assert json.loads(json.dumps({"value": reply}))["value"] == reply
