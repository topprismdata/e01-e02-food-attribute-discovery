import hashlib
import os
import tempfile
import unittest

from e01.manifest import audit_nodes, build_manifest, write_sha256sums


class TestAuditNodes(unittest.TestCase):
    def test_counts_close(self):
        rows = ([{"node_type": "Product"}] * 4 + [{"node_type": "Brand"}] * 2
                + [{"node_type": "Flavor"}] + [{"node_type": "X1"}] * 3)
        out = audit_nodes(rows)
        self.assertEqual(out["total"], 10)
        self.assertEqual(out["distinct_types"], 4)
        self.assertEqual(out["top4_rows"] + out["mid_5_40_rows"] + out["rest_rows"], 10)


class TestBuildManifest(unittest.TestCase):
    def test_file_hash_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, "data")
            os.makedirs(data)
            payload = "node_id,node_type\n1,Product\n2,Brand\n"
            path = os.path.join(data, "lazada_autopkg_kg_nodes.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(payload)
            manifest = build_manifest(tmp, require_git=False)
            entry = manifest["files"]["lazada_autopkg_kg_nodes.csv"]
            self.assertEqual(entry["sha256"], hashlib.sha256(payload.encode("utf-8")).hexdigest())
            self.assertEqual(entry["rows"], 2)
            self.assertEqual(manifest["authorization"]["rights_status"], "UNVERIFIED")


class TestStrictManifest(unittest.TestCase):
    def test_strict_requires_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "data"))
            with self.assertRaises(RuntimeError):
                build_manifest(tmp)


class TestWriteSha256sums(unittest.TestCase):
    def test_writes_hash_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.txt"), "w", encoding="utf-8") as fh:
                fh.write("hello")
            out = write_sha256sums(tmp, ["a.txt"])
            self.assertTrue(os.path.exists(out))
            with open(out, encoding="utf-8") as fh:
                content = fh.read()
            self.assertIn(hashlib.sha256(b"hello").hexdigest(), content)
            self.assertIn("a.txt", content)


if __name__ == "__main__":
    unittest.main()
