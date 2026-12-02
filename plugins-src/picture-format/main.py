# Change Picture Format: save pictures as JPEG, PNG or WebP.
#
# One converter per format, so the Convert card lists "JPEG", "PNG" and
# "WebP" by name. Each takes every picture type but its own: a JPEG is not
# offered "JPEG". The keyboard decodes and encodes (the image recipe); the
# new file keeps the original's name with the new extension.

from wm import plugin


def quality(request):
    """The chosen quality as a number, 90 when there is none."""
    return int(request.get("options", {}).get("quality") or "90")


@plugin.provider("convert", "jpeg")
def to_jpeg(request):
    return {"image": {"format": "jpeg", "quality": quality(request)}}


@plugin.provider("convert", "png")
def to_png(request):
    # PNG is lossless: the keyboard ignores a quality.
    return {"image": {"format": "png"}}


@plugin.provider("convert", "webp")
def to_webp(request):
    return {"image": {"format": "webp", "quality": quality(request)}}
