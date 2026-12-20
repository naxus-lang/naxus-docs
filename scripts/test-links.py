"""Offline regression tests for check-links.py."""
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

check = run_path(str(Path(__file__).with_name('check-links.py')))['check']


class Links(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'docs'
        self.root.mkdir()
        self.entry = self.root / 'README.md'

    def test_fragments(self):
        self.entry.write_text('# M25.7 計画\n## 見出し\n## 見出し\n<a id="旧"></a>\n'
                              '[a](#m257-計画) [b](#見出し-1) [c](#旧) [d](#消失)')
        count, errors = check(self.root)
        self.assertEqual((count, len(errors)), (4, 1))
        self.assertIn('#消失', errors[0])

    def test_local_work_and_code(self):
        work = self.root / '.work'
        work.mkdir()
        (work / 'memo.md').write_text('[ignore](no.md)')
        self.entry.write_text('`[sample](missing.md)`\n```md\n[l](absent.md)\n```\n'
                              '[note](.work/memo.md) [file](missing.md)')
        count, errors = check(self.root)
        self.assertEqual((count, len(errors)), (2, 2))

    def test_cross_repo(self):
        self.entry.write_text('# Hello')
        other = self.root.parent / 'AGENTS.md'
        url = 'https://github.com/naxus-lang/naxus-docs/blob/main/'
        other.write_text(f'[ok]({url}README.md#hello) [bad]({url}moved.md) [local](file)')
        count, errors = check(self.root, [other])
        self.assertEqual((count, len(errors)), (2, 1))
        self.assertIn('moved.md', errors[0])


if __name__ == '__main__':
    unittest.main()
