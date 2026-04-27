import unittest
from src.pdf2epub.stages.detect import detect_document

class TestDetect(unittest.TestCase):
    def test_detect_dummy(self):
        res = detect_document("dummy.pdf")
        self.assertEqual(res["schema_name"], "document_profile")

if __name__ == '__main__':
    unittest.main()
