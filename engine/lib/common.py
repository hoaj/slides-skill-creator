"""Paths and errors shared by the Engine's commands."""
import pathlib
from typing import NamedTuple

ENGINE = pathlib.Path(__file__).resolve().parent.parent
SKILL = ENGINE.parent
RUNTIME = ENGINE / "runtime"
BRANDS = SKILL / "brands"
FIXTURES = ENGINE / "fixtures"

# The runtime files a build inlines, by the template marker each replaces.
RUNTIME_MARKERS = {
    "/*__VIEWPORT__*/": "viewport-base.css",
    "/*__WIDGETS_CSS__*/": "widgets.css",
    "/*__CHROME__*/": "chrome.css",
    "/*__WIDGETS_JS__*/": "widgets.js",
    "/*__CONTROLLER_JS__*/": "deck-controller.js",
    "/*__CONTRAST_JS__*/": "contrast-guard.js",
    "/*__EDIT_ICONS_JS__*/": "edit-icons.js",
    "/*__PPTX_EXPORT_JS__*/": "pptx-export.js",
    "/*__PPTXGEN_JS__*/": "pptxgen.bundle.js",
}


class DeckError(Exception):
    """A problem the user can fix. deck.py prints it and exits with status 1."""


class Problem(NamedTuple):
    """One thing wrong with a Brand pack, with where it is and how to fix it."""
    file: str
    where: str
    problem: str
    fix: str

    def __str__(self):
        where = f" {self.where}" if self.where else ""
        return f"{self.file}:{where} {self.problem} Fix: {self.fix}"


def display(path):
    """A path relative to the skill folder when it is inside it, for error messages."""
    path = pathlib.Path(path)
    try:
        return path.resolve().relative_to(SKILL).as_posix()
    except ValueError:
        return str(path)


def ensure_outside_skill(path, what="output"):
    """Stop when generated output would land inside the skill folder."""
    resolved = pathlib.Path(path).resolve()
    if resolved == SKILL or SKILL in resolved.parents:
        raise DeckError(f"{what} must not go into the skill folder: {resolved}. "
                        "Write it to the user's project instead.")
    return resolved
