import unittest
from src.pdf2epub.stages.ocr import ocr_document

class TestOcr(unittest.TestCase):
    def test_ocr_dummy(self):
        res = ocr_document("dummy.pdf", {}, {})
        self.assertEqual(res["mode"], "none")

if __name__ == '__main__':
    unittest.main()
