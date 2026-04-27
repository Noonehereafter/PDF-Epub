import unittest
from src.pdf2epub.stages.semantics import classify_semantics

class TestSemantics(unittest.TestCase):
    def test_semantics_dummy(self):
        res = classify_semantics({"pages": []})
        self.assertEqual(res["pages"], [])

if __name__ == '__main__':
    unittest.main()
