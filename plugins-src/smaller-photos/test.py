# Tests for Make Photos Smaller, run by tools/test_plugins.py under wmpy.
# The keyboard re-encodes the photo; these check the recipe and name it is sent.

import json

import main


def request(stem="IMG_2041", **options):
    chosen = {"size": "1600", "quality": "80", "format": "JPEG"}
    chosen.update(options)
    return {"id": "smaller", "to": "jpg", "options": chosen, "name": stem + ".jpg", "stem": stem,
            "extension": "jpg", "mime": "image/jpeg", "size": 4100000, "image": {"width": 4000, "height": 3000}}


def test_default_is_1600_jpeg_at_80():
    reply = main.smaller(request())
    assert reply == {"image": {"format": "jpeg", "quality": 80, "max_width": 1600, "max_height": 1600},
                     "name": "IMG_2041-small"}, reply


def test_original_size_sets_no_limit():
    image = main.smaller(request(size="Original"))["image"]
    assert "max_width" not in image and "max_height" not in image, image


def test_every_size_and_quality():
    for size in ("1280", "1600", "2048", "3000"):
        for quality in ("50", "65", "80", "90"):
            image = main.smaller(request(size=size, quality=quality))["image"]
            assert image["max_width"] == int(size) and image["max_height"] == int(size), image
            assert image["quality"] == int(quality), image


def test_webp():
    assert main.smaller(request(format="WebP"))["image"]["format"] == "webp"


def test_no_options_still_answers():
    reply = main.smaller({"id": "smaller", "to": "jpg", "options": {}, "name": "a.png", "stem": "a",
                          "extension": "png", "mime": "image/png", "size": 10})
    assert reply["image"] == {"format": "jpeg", "quality": 80}, reply


def test_reply_is_plain_json():
    reply = main.smaller(request())
    assert json.loads(json.dumps({"value": reply}))["value"] == reply
