"""Offline unit checks for the architecture review collector."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("metrics", Path(__file__).with_name("architecture-metrics.py"))
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


class MetricsTests(unittest.TestCase):
    def test_reachability_is_transitive_and_deduplicated(self):
        graph = metrics.dependencies({
            "compiler/src/codegen/js/js-build.nx":
                b"import { A } from '../../driver.nx';\nimport { B } from '../../driver.nx';",
            "compiler/src/driver.nx": b'import { E } from "./codegen/llvm/emit.nx";',
            "compiler/src/codegen/llvm/emit.nx": b"import { C } from '@pkg/core';",
        })
        self.assertEqual(graph["edges"], 2)
        self.assertEqual(graph["probes"]["codegen/js/js-build.nx"], {"dependencies": 2, "llvm": 1})
        self.assertEqual(graph["unresolved"], [])
        self.assertEqual(graph["cycle_members"], [])

    def test_cycle_and_missing_import(self):
        graph = metrics.dependencies({
            "a.nx": b"import { B } from './b.nx';",
            "b.nx": b"import { A } from './a.nx';",
            "c.nx": b"import { A } from './a.nx';\nimport { D } from './d.nx';",
        })
        self.assertEqual(graph["cycle_members"], ["a.nx", "b.nx"])
        self.assertEqual(graph["unresolved"], [["c.nx", "./d.nx"]])

    def test_overlapping_scopes_and_partial_checkout(self):
        scopes = {"compiler": ("sample", ["src"]), "language": ("sample", ["src/types", "missing"]),
                  "ide": ("sample", ["design.md"])}
        data = {"src/types/int.nx": b"one\n\ntwo", "src/types/int.test.nx": b"test",
                "src/test_local.py": b"test", "src2/other.nx": b"x", "design.md": b"design"}
        with patch.object(metrics, "SCOPES", scopes), patch.object(metrics, "snapshot", return_value=("abc", data)):
            report = metrics.report(Path("."), {})
        self.assertEqual(report["commits"], {"sample": "abc"})
        domains = report["domains"]
        self.assertEqual(domains["compiler"]["lines"], 3)
        self.assertEqual(domains["compiler"]["excluded_tests"], 2)
        self.assertEqual(domains["language"]["files"], 1)
        self.assertEqual(domains["language"]["missing"], ["missing"])
        self.assertEqual(domains["ide"], {"design_files": 1, "missing": []})

    def test_committed_snapshot_ignores_worktree_and_index(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            def git(*args):
                subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
            git("init", "-q")
            (repo / "src").mkdir()
            source = repo / "src/a.nx"
            source.write_bytes(b"old\n")
            (repo / "src/b.nx").write_bytes(b"")
            (repo / "src/ignored.txt").write_bytes(b"text")
            git("add", "src")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "core.hooksPath=/dev/null", "commit", "--no-gpg-sign", "-qm", "fixture")
            source.write_bytes(b"staged")
            git("add", "src")
            source.write_bytes(b"current")
            sha, data = metrics.snapshot(repo, "HEAD", ["src"])
            self.assertEqual(data, {"src/a.nx": b"old\n", "src/b.nx": b""})
            self.assertEqual(metrics.git(repo, "rev-parse", "HEAD").decode().strip(), sha)
            self.assertEqual(source.read_bytes(), b"current")
            self.assertEqual(metrics.git(repo, "show", ":src/a.nx"), b"staged")


if __name__ == "__main__":
    unittest.main()
