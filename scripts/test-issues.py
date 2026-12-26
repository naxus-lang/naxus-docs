from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from issues import register


class Issues(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.index = self.root / 'README.md'
        self.index.write_text('前\n<!-- active:start -->\n<!-- active:end -->\n後')
        self.issue = self.root / 'active/web/0001-test.md'
        self.issue.parent.mkdir(parents=True)
        self.archive = self.root / 'archive/2026/web/0001-test.md'

    def save(self, state, end='', reason=''):
        self.issue.write_text(f'# WEB-0001 検査\n| 状態 | {state} |\n| 重要度 | High |\n'
                              f'| 関連工程 | M26 |\n| 終了日 | {end} |\n| 終了根拠 | {reason} |\n')

    def test_lifecycle(self):
        for state in ('Resolved', 'Rejected', 'Duplicate'):
            self.save('Deferred')
            register(self.root, True)
            self.assertIn('WEB-0001', self.index.read_text())
            self.save(state, '2026-12-25', '試験結果または判断記録')
            with self.assertRaises(ValueError):
                register(self.root)
            self.assertTrue(self.issue.exists())
            register(self.root, True)
            register(self.root)
            self.assertFalse(self.issue.exists())
            self.assertNotIn('WEB-0001', self.index.read_text())
            self.assertIn(state, self.archive.read_text())
            self.archive.rename(self.issue)

    def test_incomplete(self):
        for state, end in [('Resolved', ''), ('Resolved', '2026-12-25'), ('Typo', '')]:
            self.save(state, end)
            with self.assertRaises(ValueError):
                register(self.root, True)
            self.assertTrue(self.issue.exists())

    def test_reuse(self):
        self.save('Resolved', '2026-12-25', '検証済み')
        register(self.root, True)
        self.save('Open')
        self.issue.rename(self.issue.with_name('0001-other.md'))
        with self.assertRaises(ValueError):
            register(self.root, True)


if __name__ == '__main__':
    unittest.main()
