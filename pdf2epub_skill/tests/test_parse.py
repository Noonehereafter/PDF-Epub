import unittest
from src.pdf2epub.stages.parse import parse_page

class TestParse(unittest.TestCase):
    def test_parse_dummy(self):
        res = parse_page(None, 0, "native")
        self.assertEqual(res["page_no"], 0)

if __name__ == '__main__':
    unittest.main()
