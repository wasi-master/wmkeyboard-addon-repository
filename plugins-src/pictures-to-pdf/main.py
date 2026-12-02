# Pictures to PDF: the pictures selected in the Files tool become the pages
# of one PDF, in the order they were selected.
#
# The keyboard does the drawing. This script only answers with a PDF recipe
# (page size and margin) and a name; it never sees the pictures' pixels.

from wm import plugin

# Option value -> the recipe's "page".
PAGES = {"A4": "a4", "Letter": "letter", "Fit each picture": "fit"}

# Option value -> margin in millimetres.
MARGINS = {"None": 0, "Thin": 5, "Normal": 10, "Wide": 20}


def pdf_name(files):
    """The first picture's name, and how many came with it: "IMG_2041 and 4 more"."""
    if not files:
        return "Pictures"
    first = files[0]["stem"]
    if len(files) == 1:
        return first
    return first + " and " + str(len(files) - 1) + " more"


@plugin.provider("convert", "pdf")
def to_pdf(request):
    options = request.get("options", {})
    recipe = {
        "page": PAGES.get(options.get("page"), "a4"),
        "margin": MARGINS.get(options.get("margin"), 0),
    }
    return {"pdf": recipe, "name": pdf_name(request.get("files", []))}
