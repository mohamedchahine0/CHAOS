import json
import tempfile
import unittest
from pathlib import Path

from src.rag import chunk_text, load_json_documents


class TestRAGUtilities(unittest.TestCase):
    def test_chunk_text_empty(self):
        self.assertEqual(chunk_text("   "), [])

    def test_chunk_text_overlap(self):
        text = "one two three four five six"
        chunks = chunk_text(text, chunk_size=4, overlap=1)
        self.assertEqual(chunks, ["one two three four", "four five six"])

    def test_load_json_documents(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sample.json"
            path.write_text(json.dumps([
                {"id": "X1", "title": "A title", "text": "Some fictional text."}
            ]), encoding="utf-8")
            docs = load_json_documents(temp_dir)
            self.assertEqual(len(docs), 1)
            self.assertEqual(docs[0].source, "sample.json")
            self.assertIn("Some fictional text", docs[0].text)


if __name__ == "__main__":
    unittest.main()
