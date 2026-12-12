import os, unittest

PATH = os.path.join(os.path.dirname(__file__), "..", "docs", "annotation_guideline.md")

class TestGuideline(unittest.TestCase):
    def test_required_sections(self):
        text = open(PATH, encoding="utf-8").read()
        for key in ["盲标", "分歧", "裁决", "OBSERVED", "NOT_OBSERVED", "UNCERTAIN",
                    "等价", "冻结", "SHA256", "KT20", "具名"]:
            self.assertIn(key, text)

if __name__ == "__main__":
    unittest.main()
