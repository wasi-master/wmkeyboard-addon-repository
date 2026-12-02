# Tests for Change Picture Format, run by tools/test_plugins.py under wmpy.
# The keyboard re-encodes the picture; these check the recipe it is sent.

import json

import main


def request(id, quality=None):
    options = {} if quality is None else {"quality": quality}
    return {"id": id, "to": id, "options": options, "name": "IMG_0007.heic", "stem": "IMG_0007",
            "extension": "heic", "mime": "image/heic", "size": 1800000, "image": {"width": 4032, "height": 3024}}


def test_jpeg_with_its_quality():
    assert main.to_jpeg(request("jpeg", "80")) == {"image": {"format": "jpeg", "quality": 80}}


def test_png_has_no_quality():
    assert main.to_png(request("png")) == {"image": {"format": "png"}}


def test_webp_with_its_quality():
    assert main.to_webp(request("webp", "100")) == {"image": {"format": "webp", "quality": 100}}


def test_quality_defaults_to_90():
    assert main.to_jpeg(request("jpeg"))["image"]["quality"] == 90


def test_no_name_so_the_original_name_is_kept():
    for reply in (main.to_jpeg(request("jpeg", "90")), main.to_png(request("png")), main.to_webp(request("webp", "90"))):
        assert "name" not in reply, reply
        assert json.loads(json.dumps({"value": reply}))["value"] == reply
