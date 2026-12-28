from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from issues import check_github, register


class GitHubIssues(unittest.TestCase):
    def setUp(self):
        self.report = {
            "number": 15,
            "title": "[Web] Check the boundary",
            "state": "open",
            "labels": [{"name": name} for name in ("bug", "priority: high", "review: classification")],
            "body": ("Check a boundary.\n\n## 境界の検査\n\n| 種別 | バグ |\n| 重要度 | High |\n"
                     "| 状態 | Confirmed |\n| 関連工程 | M32.1.2 |\n| 判定根拠 | 境界か分岐か |\n"
                     "| 原因区分 | 未判定 |\n| 本人レビュー | 待ち |\n\n## 詳細\n| 状態 | 別の表 |"),
        }

    def test_only_managed_issues(self):
        external = {"number": 16, "title": "External report", "body": "Steps", "labels": [{"name": "bug"}]}
        rows = [self.report, {"pull_request": {}}, external, dict(external, number=17, title="[Web] Test")]
        self.assertEqual(check_github(rows), {15})
        with self.assertRaisesRegex(ValueError, "重複"):
            check_github([self.report, self.report])

    def test_pending_review(self):
        with self.assertRaisesRegex(ValueError, "状態"):
            check_github([dict(self.report, state="closed")])
        body = self.report["body"].replace("Confirmed", "In Progress")
        with self.assertRaisesRegex(ValueError, "本人レビュー"):
            check_github([dict(self.report, body=body)])
        with self.assertRaisesRegex(ValueError, "本人レビュー"):
            check_github([], {15})

    def design_issue(self, bug=False):
        review = "| 本人レビュー | 方法待ち |\n| 解決方法 | 待ち 判定の責務と検証方法 |"
        fields = ("| 種別 | バグ |\n| 原因区分 | アーキテクチャ由来 |\n| 判定根拠 | 重複 |"
                  if bug else "| 種別 | アーキテクチャ |")
        return dict(self.report, body=f"Summary\n\n## 詳細\n{fields}\n{review}\n"
                    "| 状態 | Open |\n| 重要度 | High |\n| 関連工程 | M32 |",
                    labels=[{"name": label} for label in
                            ("bug" if bug else "architecture", "priority: high", "review: solution")])

    def test_design_solution_queue(self):
        for bug in (False, True):
            issue = self.design_issue(bug)
            self.assertEqual(check_github([issue]), {15})
            for state in ("In Progress", "Verifying", "Resolved", "Rejected", "Duplicate"):
                with self.assertRaisesRegex(ValueError, "解決方法"):
                    check_github([dict(issue, body=issue["body"].replace("Open", state))])
            decision = "アーキテクチャ由来" if bug else "設計確認"
            issue["body"] = issue["body"].replace("方法待ち", f"2026-12-28 {decision} 重複を確認").replace(
                "待ち 判定の責務と検証方法", "2026-12-28 決定 共通部に集約し依存方向を検査")
            with self.assertRaisesRegex(ValueError, "ラベル"):
                check_github([issue])
            issue["labels"][-1]["name"] = "review: agreed"
            self.assertEqual(check_github([issue]), {15})

    def test_design_review_cannot_be_skipped(self):
        for bug in (False, True):
            issue = self.design_issue(bug)
            issue["body"] = issue["body"].replace("方法待ち", "").replace("待ち 判定の責務と検証方法", "")
            issue["labels"].pop()
            with self.assertRaisesRegex(ValueError, "本人レビュー"):
                check_github([issue], archived={15})
            issue["state"] = "closed"
            issue["body"] = issue["body"].replace("Open", "Resolved") + (
                "\n| 終了日 | 2026-12-28 |\n| 終了根拠 | 検証 |" + ("\n| 設計検証 | 検証 |" if bug else ""))
            with self.assertRaisesRegex(ValueError, "本人レビュー"):
                check_github([issue])
            self.assertEqual(check_github([issue], archived={15}), {15})

    def test_design_review_preserves_kind(self):
        issue = self.design_issue()
        for row in ("| 原因区分 | 実装由来 |", "| 判定根拠 | 重複 |", "| 設計検証 | 検証 |"):
            with self.assertRaisesRegex(ValueError, "バグ専用"):
                check_github([dict(issue, body=issue["body"] + "\n" + row)])
        with self.assertRaisesRegex(ValueError, "本人レビュー"):
            check_github([dict(issue, body=issue["body"].replace("方法待ち", "待ち"))])

    def test_labels(self):
        self.report["labels"].pop()
        with self.assertRaisesRegex(ValueError, "ラベル"):
            check_github([self.report])

    def test_migrated_number(self):
        issue = dict(self.report, body=self.report["body"].replace("| 種別", "| 旧ID | WEB-0001 |\n| 種別"))
        self.assertEqual(check_github([issue], migrated={15: "WEB-0001"}), {15})
        with self.assertRaisesRegex(ValueError, "旧ID"):
            check_github([issue], migrated={15: "WEB-0002"})
        with self.assertRaisesRegex(ValueError, "旧ID"):
            check_github([self.report], migrated={15: "WEB-0001"})
        with self.assertRaisesRegex(ValueError, "旧ID"):
            check_github([issue])
        with self.assertRaisesRegex(ValueError, "移行済み"):
            check_github([], migrated={15: "WEB-0001"})

    def test_title_is_not_an_identifier(self):
        other = dict(self.report, number=120)
        self.assertEqual(check_github([self.report, other]), {15, 120})
        for area in ("DBMS", "IDE", "Compiler", "Web"):
            self.assertEqual(check_github([dict(other, title=f"[{area}] Example")]), {120})

    def test_managed_title_requires_area_without_serial(self):
        for title in ("[WEB-0001] Test", "[WEB] Test", "[Dbms] Test", "[Other] Test", "Test", "[Web] "):
            with self.subTest(title=title), self.assertRaisesRegex(ValueError, "領域名"):
                check_github([dict(self.report, title=title)])

    def test_closure(self):
        self.report["body"] = self.report["body"].replace("Confirmed", "Resolved").replace(
            "未判定", "実装由来").replace("待ち", "")
        self.report["labels"].pop()
        self.report["state"] = "closed"
        with self.assertRaisesRegex(ValueError, "終了根拠"):
            check_github([self.report])
        self.report["body"] = self.report["body"].replace(
            "## 詳細", "| 終了日 | 2026-12-28 |\n| 終了根拠 | 回帰試験 |\n\n## 詳細")
        self.assertEqual(check_github([self.report]), {15})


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

    def save(self, state, end='', reason='', kind='バグ', related='', cause='実装由来',
             basis='既存の分岐内の境界値', review='', structural='', method=''):
        extra = ''
        if kind == 'バグ':
            extra = (f'| 原因区分 | {cause} |\n| 判定根拠 | {basis} |\n'
                     f'| 本人レビュー | {review} |\n| 解決方法 | {method} |\n| 設計検証 | {structural} |\n')
        self.issue.write_text(f'# WEB-0001 検査\n| 種別 | {kind} |\n| 関連課題 | {related} |\n'
                              f'{extra}'
                              f'| 状態 | {state} |\n| 重要度 | High |\n'
                              f'| 関連工程 | M26 |\n| 終了日 | {end} |\n| 終了根拠 | {reason} |\n')

    def test_cause_required(self):
        for cause, basis, review in [('', '記録', ''), ('仮説', '記録', ''), ('実装由来', '', ''),
                                     ('未判定', '論点', ''), ('実装由来', '記録', '待ち')]:
            self.save('Confirmed', cause=cause, basis=basis, review=review)
            with self.assertRaises(ValueError):
                register(self.root, True)

    def test_owner_review(self):
        self.save('Confirmed', cause='未判定', basis='境界か分岐か', review='待ち')
        register(self.root, True)
        register(self.root)
        bugs = self.root / 'bugs.md'
        self.assertIn('本人レビュー待ち 1 件', bugs.read_text())
        self.assertIn('境界か分岐か', bugs.read_text())
        for state in ('In Progress', 'Resolved', 'Rejected', 'Duplicate'):
            self.save(state, '2026-12-28', '結果', cause='未判定', review='待ち')
            with self.assertRaisesRegex(ValueError, '本人レビュー'):
                register(self.root, True)
        for review in ('', '承認', '2026-12-28 アーキテクチャ由来 設計を再検討'):
            self.save('In Progress', review=review)
            with self.assertRaisesRegex(ValueError, '本人レビュー'):
                register(self.root, True)
        self.save('Open', kind='調査・検証')
        with self.assertRaisesRegex(ValueError, '本人レビュー'):
            register(self.root, True)
        self.issue.unlink()
        with self.assertRaisesRegex(ValueError, '本人レビュー'):
            register(self.root, True)
        method = '2026-12-28 決定 上限を含む比較に修正し境界値を試験'
        self.save('In Progress', review='2026-12-28 実装由来 分岐のみの修正で対応', method=method)
        register(self.root, True)
        register(self.root)
        self.assertIn('本人レビュー待ち 0 件', bugs.read_text())
        self.assertIn('実装由来 1 件', bugs.read_text())
        self.save('Resolved', '2026-12-28', '回帰試験')
        with self.assertRaisesRegex(ValueError, '本人レビュー'):
            register(self.root, True)
        self.save('Resolved', '2026-12-28', '回帰試験', review='2026-12-28 実装由来 分岐のみの修正で対応',
                  method=method)
        register(self.root, True)
        register(self.root)
        self.assertIn('分岐のみの修正で対応', self.archive.read_text())

    def test_owner_selects_architecture(self):
        self.save('Open', cause='未判定', review='待ち')
        register(self.root, True)
        decision = dict(cause='アーキテクチャ由来', basis='二つの入口で再計算',
                        review='2026-12-28 アーキテクチャ由来 判定の重複を確認')
        self.save('Confirmed', **decision, method='待ち どの段階で確定するか')
        register(self.root, True)
        register(self.root)
        self.assertIn('アーキテクチャ由来 1 件', (self.root / 'bugs.md').read_text())
        self.assertIn('本人レビュー待ち 1 件', (self.root / 'bugs.md').read_text())
        self.assertIn('解決方法 | どの段階で確定するか', (self.root / 'bugs.md').read_text())
        for state in ('In Progress', 'Resolved', 'Rejected', 'Duplicate'):
            self.save(state, **decision, method='待ち どの段階で確定するか', structural='検証済み')
            with self.assertRaisesRegex(ValueError, '解決方法'):
                register(self.root, True)
        self.save('Confirmed', **decision, method='2026-12-28 決定 意味解析で確定し両入口で照合')
        register(self.root, True)
        register(self.root)
        self.assertIn('本人レビュー待ち 0 件', (self.root / 'bugs.md').read_text())
        self.assertTrue(self.issue.exists())

    def test_classification_alone_is_not_a_decision(self):
        for method in ('', '待ち', '検討中', '2026-12-27 決定 境界検査'):
            self.save('Confirmed', review='2026-12-28 実装由来 比較誤り', method=method)
            with self.assertRaisesRegex(ValueError, '解決方法'):
                register(self.root, True)

    def test_owner_disposition_without_inventing_a_cause(self):
        self.save('Open', cause='未判定', review='待ち')
        register(self.root, True)
        self.save('Rejected', '2026-12-28', '仕様通り', cause='未判定',
                  review='2026-12-28 対応不要 対象外の入力')
        register(self.root, True)
        register(self.root)
        self.assertTrue(self.archive.exists())

    def test_structural_evidence(self):
        for evidence in ('', '両入口の依存を照合'):
            self.save('Resolved', '2026-12-28', '回帰試験', cause='アーキテクチャ由来',
                      structural=evidence)
            if not evidence:
                with self.assertRaisesRegex(ValueError, '設計検証'):
                    register(self.root, True)
                self.assertTrue(self.issue.exists())
        register(self.root, True)
        register(self.root)
        self.assertTrue(self.archive.exists())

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

    def test_separate_views_and_independent_closure(self):
        design = self.root / 'architecture.md'
        bugs = self.root / 'bugs.md'
        other = self.issue.with_name('0002-design.md')
        self.save('Open', kind='アーキテクチャ')
        other.write_text(self.issue.read_text().replace('WEB-0001', 'WEB-0002'))
        self.save('Confirmed', related='WEB-0002')
        register(self.root, True)
        self.assertIn('\n| [WEB-0002]', design.read_text())
        self.assertNotIn('\n| [WEB-0002]', bugs.read_text())
        self.assertIn('\n| [WEB-0001]', bugs.read_text())
        self.assertIn('[WEB-0002](active/web/0002-design.md)', bugs.read_text())
        self.assertIn('[WEB-0001](active/web/0001-test.md)', design.read_text())
        self.save('Resolved', '2026-12-28', '回帰試験', related='WEB-0002')
        register(self.root, True)
        register(self.root)
        self.assertIn('\n| [WEB-0002]', design.read_text())
        self.assertIn('[WEB-0001](archive/2026/web/0001-test.md)', design.read_text())
        self.assertNotIn('WEB-0001', bugs.read_text())
        self.archive.rename(self.issue)
        self.save('Open', related='WEB-0002')
        register(self.root, True)
        self.assertIn('[WEB-0001](active/web/0001-test.md)', design.read_text())
        self.assertIn('\n| [WEB-0001]', bugs.read_text())
        other.write_text(other.read_text().replace('| Open |', '| Resolved |')
                         .replace('| 終了日 |  |', '| 終了日 | 2026-12-28 |')
                         .replace('| 終了根拠 |  |', '| 終了根拠 | 構造検証 |'))
        register(self.root, True)
        register(self.root)
        self.assertIn('\n| [WEB-0001]', bugs.read_text())
        self.assertIn('[WEB-0002](archive/2026/web/0002-design.md)', bugs.read_text())
        self.assertNotIn('WEB-0002', design.read_text())

    def test_kind_and_reference_validation(self):
        for kind, ref in [('', ''), ('不明', ''), ('バグ', 'WEB-0001'), ('バグ', 'WEB-0999')]:
            self.save('Open', kind=kind, related=ref)
            with self.assertRaises(ValueError):
                register(self.root, True)
        self.assertFalse((self.root / 'bugs.md').exists())

    def test_other_kinds_and_stale_index(self):
        self.save('Open', kind='性能')
        register(self.root, True)
        self.assertIn('WEB-0001', self.index.read_text())
        for view in ('architecture.md', 'bugs.md'):
            path = self.root / view
            self.assertNotIn('WEB-0001', path.read_text())
            path.write_text(path.read_text() + '古い行')
            with self.assertRaises(ValueError):
                register(self.root)
            register(self.root, True)
            register(self.root)

    def test_preserve_manual_file_before_archive(self):
        path = self.root / 'bugs.md'
        path.write_text('手書きの資料')
        self.save('Resolved', '2026-12-28', '回帰試験')
        with self.assertRaises(ValueError):
            register(self.root, True)
        self.assertEqual(path.read_text(), '手書きの資料')
        self.assertTrue(self.issue.exists())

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
