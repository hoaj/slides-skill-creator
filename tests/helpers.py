"""A throwaway Slides skill holding a copy of the Engine, so tests never touch the repo."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
ENGINE = REPO / "engine"
TEMPLATE = REPO / "tests" / "fixtures" / "smoke.template.html"
ACME = REPO / "brands" / "acme"


class Workspace:
    """<root>/skill/engine, <root>/skill/brands and a separate <root>/project."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.skill = self.root / "skill"
        self.engine = self.skill / "engine"
        self.project = self.root / "project"
        self.project.mkdir()
        shutil.copytree(ENGINE, self.engine, ignore=shutil.ignore_patterns("__pycache__"))
        (self.skill / "brands").mkdir()

    def close(self):
        self._tmp.cleanup()

    def deck(self, *args, python_flags=(), cwd=None):
        """Run deck.py from the project folder, by default on the bare standard library."""
        cmd = [sys.executable, *python_flags, str(self.engine / "deck.py"), *args]
        return subprocess.run(cmd, cwd=str(cwd or self.project), capture_output=True, text=True)

    def stdlib(self, *args, cwd=None):
        """-I -S: no site-packages, so only the standard library can be imported."""
        return self.deck(*args, python_flags=("-I", "-S"), cwd=cwd)

    def add_pack(self, slug, edit=None):
        """Copy the plain pack to brands/<slug>, optionally editing its manifest."""
        pack = self.skill / "brands" / slug
        if pack.exists():
            shutil.rmtree(str(pack))
        shutil.copytree(self.engine / "fixtures" / "plain", pack)
        manifest = json.loads((pack / "brand.json").read_text(encoding="utf-8"))
        manifest["slug"] = slug
        manifest["name"] = slug.title()
        (pack / "brand.json").write_text(json.dumps(manifest), encoding="utf-8")
        if edit:
            self.edit_manifest(pack, edit)
        return pack

    def clear_brands(self):
        for pack in (self.skill / "brands").iterdir():
            shutil.rmtree(str(pack))

    def add_acme(self):
        """Copy the example Brand pack into this skill."""
        pack = self.skill / "brands" / "acme"
        if pack.exists():
            shutil.rmtree(str(pack))
        shutil.copytree(ACME, pack)
        return pack

    def edit_manifest(self, pack, edit):
        path = pack / "brand.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        edit(manifest)
        path.write_text(json.dumps(manifest), encoding="utf-8")

    def replace_in(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{old!r} is not in {path}"
        path.write_text(text.replace(old, new), encoding="utf-8")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, brand=None):
        args = ["check"] + (["--brand", brand] if brand else [])
        return self.stdlib(*args)

    def build(self, brand="plain", template=TEMPLATE, out="deck.html"):
        return self.stdlib("build", "--brand", brand, str(template), str(self.project / out))

    def built(self, out="deck.html"):
        return (self.project / out).read_text(encoding="utf-8")

    def deck_brand(self, out="deck.html"):
        """The window.DeckBrand object of a built deck."""
        html = self.built(out)
        start = html.index("window.DeckBrand = ") + len("window.DeckBrand = ")
        end = html.index(";\n", start)
        return json.loads(html[start:end])


class WorkspaceCase(unittest.TestCase):
    """Tests that share one Workspace per class."""

    @classmethod
    def setUpClass(cls):
        cls.ws = Workspace()
        cls.addClassCleanup(cls.ws.close)


class BrowserCase(WorkspaceCase):
    """A WorkspaceCase with one Chrome, found the way the Engine's own export finds it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from playwright.sync_api import sync_playwright
        sys.path.insert(0, str(ENGINE))
        from lib.common import DeckError
        from lib.pptx_export import _launch
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        try:
            cls.browser = _launch(cls.pw)
        except DeckError as e:
            raise unittest.SkipTest(str(e))
        cls.addClassCleanup(cls.browser.close)
