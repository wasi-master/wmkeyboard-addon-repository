# Make Photos Smaller: scale each selected picture down and save it again at
# a lower quality, beside the original.
#
# The keyboard decodes and encodes the picture (the image recipe). This
# script picks the format, quality and size, and names the new file.

from wm import plugin

# Option value -> longest side in pixels. "Original" is not here: no limit.
SIDES = {"1280": 1280, "1600": 1600, "2048": 2048, "3000": 3000}

FORMATS = {"JPEG": "jpeg", "WebP": "webp"}


def recipe_for(options):
    """The image recipe for the chosen options."""
    recipe = {
        "format": FORMATS.get(options.get("format"), "jpeg"),
        "quality": int(options.get("quality") or "80"),
    }
    side = SIDES.get(options.get("size"))
    if side:
        # The keyboard keeps the shape, so one limit on both sides caps the longer one.
        recipe["max_width"] = side
        recipe["max_height"] = side
    return recipe


@plugin.provider("convert", "smaller")
def smaller(request):
    # The format's extension is added by the keyboard: IMG_2041-small.jpg.
    return {"image": recipe_for(request.get("options", {})), "name": request["stem"] + "-small"}
