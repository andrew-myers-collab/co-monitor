import ast
import os
import py_compile
import shutil
import tempfile
import unittest

from comonitor import doccheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = ("config", "convert", "means", "rules", "sound")


class PortabilityTest(unittest.TestCase):
    def test_core_imports_only_math(self):
        for mod in CORE:
            path = os.path.join(ROOT, "comonitor", mod + ".py")
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertEqual([a.name for a in node.names], ["math"], mod)
                elif isinstance(node, ast.ImportFrom):
                    # Only math, or a relative import of another core module.
                    if node.level == 0:
                        self.assertEqual(node.module, "math", mod)
                    else:
                        names = [node.module] if node.module else [a.name for a in node.names]
                        for n in names:
                            self.assertIn(n, CORE, mod)

    def test_firmware_compiles(self):
        d = tempfile.mkdtemp()
        try:
            py_compile.compile(os.path.join(ROOT, "firmware", "code.py"),
                               cfile=os.path.join(d, "code.pyc"), doraise=True)
        finally:
            shutil.rmtree(d)

    def test_checkdocs_passes(self):
        res = doccheck.check(ROOT)
        self.assertEqual([r[0] for r in res], ["DOC001", "DOC002", "DOC003", "DOC004", "DOC005"])
        self.assertEqual([r for r in res if not r[1]], [])

    def test_checkdocs_fails_on_planted_files(self):
        d = tempfile.mkdtemp()
        try:
            os.mkdir(os.path.join(d, "docs"))
            with open(os.path.join(d, "README.md"), "w") as f:
                f.write("# Demo\nThis unit is UL Listed.\nConnect it to the breaker panel.\n"
                        "Do not backfeed.\n")
            with open(os.path.join(d, "docs", "placement.md"), "w") as f:
                f.write("# Where to put it\nKeep it 10 feet away.\n")
            res = {r[0]: r[1] for r in doccheck.check(d)}
            self.assertEqual(res, {"DOC001": False, "DOC002": False, "DOC003": False,
                                   "DOC004": False, "DOC005": False})
            msgs = {r[0]: r[2] for r in doccheck.check(d)}
            self.assertIn("breaker panel", msgs["DOC004"])
            self.assertNotIn("backfeed", msgs["DOC004"])  # a "Do not" line is allowed
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
