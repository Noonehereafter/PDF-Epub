import unittest
import os
from src.pdf2epub.stages.compose_epub import compose_epub

class TestCompose(unittest.TestCase):
    def test_compose_dummy(self):
        out = "test.epub"
        res = compose_epub({}, out)
        self.assertTrue(os.path.exists(out))
        if os.path.exists(out):
            os.remove(out)

if __name__ == '__main__':
    unittest.main()
