"""Regression cases for Excel name scope and constant-only formulas."""
import unittest

from openpyxl import Workbook
from openpyxl.workbook.defined_name import DefinedName

from grade import has_forbidden_magic_number, resolves_to_computation


class FormulaParserTests(unittest.TestCase):
    def setUp(self):
        self.book = Workbook()
        self.sheet = self.book.active
        self.sheet.title = "DCF"
        self.assumptions = self.book.create_sheet("Capital Terms")
        self.assumptions["B4"] = 8.43
        self.assumptions["B5"] = "=B4/2"
        self.define("ExitMultiple", "'Capital Terms'!$B$4")
        self.define("TSMIncremental", "'Capital Terms'!$B$5")
        self.define("PeerBetas", "'Capital Terms'!$B$4:$B$5")

    def define(self, name, target, scope=None):
        entry = DefinedName(name, attr_text=target, localSheetId=scope)
        names = self.book.defined_names
        if hasattr(names, "add"):
            (names if scope is None else self.book.worksheets[scope].defined_names).add(entry)
        else:
            names.append(entry)

    def resolves(self, formula, allow_input=False):
        self.sheet["C5"] = formula
        return resolves_to_computation(self.book, "DCF", "C5", allow_input)

    def test_references_and_aliases(self):
        for expr in ("=ExitMultiple-1", "=TSMIncremental", "=MEDIAN(PeerBetas)"):
            with self.subTest(expr=expr):
                self.assertTrue(self.resolves(expr))
        self.assertFalse(self.resolves("=ExitMultiple"))
        self.assertTrue(self.resolves("=ExitMultiple", allow_input=True))

    def test_local_name_shadows_global(self):
        self.define("ExitMultiple", "'Capital Terms'!$B$5", scope=0)
        self.assertTrue(self.resolves("=exitmultiple"))
        self.define("LocalOnly", "'Capital Terms'!$B$5", scope=1)
        self.assertFalse(self.resolves("=LocalOnly"))
        self.assertTrue(self.resolves("='Capital Terms'!LocalOnly"))

    def test_constants_invalid_targets_and_cycles(self):
        self.define("MissingSheet", "'Missing'!$B$5")
        self.define("ScalarConstant", "7.43")
        self.define("Loop", "'DCF'!$C$5")
        for expr in ("=7.43", "=5732.126/1000", '=LEN("A1")', "=MissingSheet+1",
                     "=ScalarConstant+1", "=Loop"):
            with self.subTest(expr=expr):
                self.assertFalse(self.resolves(expr))

    def test_index_literals(self):
        self.assertFalse(has_forbidden_magic_number("=B4+(8-7)+(9-6)", dict(a=8, b=7, c=9, d=6)))
        self.assertTrue(has_forbidden_magic_number("=B4*7.43", dict(multiple=7.43)))


if __name__ == "__main__":
    unittest.main()
