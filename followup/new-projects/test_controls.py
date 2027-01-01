"""Controls for the separate Python-snapshot check and release fingerprint."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from snapshots import compare_state, check_plan, summarize_endpoints
from test_replication import fixture,digest
from verify import inventory, verify_selection
from analyze import inspect
from test_replication import card


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.left=fixture('PFF','PPP')['stages']['Iter_00']
        self.right=fixture('FPF','PPP')['stages']['Iter_00']
        self.right['report_sha256']=digest('another report')

    def compare(self):
        return compare_state('project','new','Iter_00',self.left,self.right)

    def test_plan(self):
        check_plan()

    def test_disagreement(self):
        result=self.compare()
        self.assertEqual(result['status'],'distinct')
        stats=summarize_endpoints([result])
        self.assertEqual(stats['pairs_with_disagreement'],1)
        self.assertEqual(stats['TDD_pass_RDD_fail'],1)
        self.assertEqual(stats['TDD_fail_RDD_pass'],1)
        self.assertEqual(stats['comparable_calls'],3)

    def test_byte_identity(self):
        self.right=copy.deepcopy(self.left)
        row=self.compare()
        row.setdefault('first_disagreement_sha256','')
        self.assertEqual(row['status'],'same_report')
        self.assertEqual(summarize_endpoints([row])['comparable_calls'],0)

    def test_invalid_file_priority(self):
        self.right['files']['unrelated.py']=digest('new')
        self.assertEqual(self.compare()['status'],'files')
        self.right['report']=None
        self.assertEqual(self.compare()['status'],'invalid')

    def test_roster(self):
        self.right['report']['tests'][0][0]='renamed.py::x'
        self.assertEqual(self.compare()['status'],'roster')

    def test_unobserved(self):
        self.left['report']['tests'][0][2]='error'
        self.assertEqual(self.compare()['other'],1)
        self.assertEqual(self.compare()['TDD_pass_RDD_fail'],0)


class InventoryTests(unittest.TestCase):
    def test_selection(self):
        verify_selection()

    def test_negative_gap_label(self):
        example = card(fixture('PFF', 'FPP', 'PPP'))
        del example['glyphs']
        example['unavailable'] = 'negative_gap'
        with self.assertRaises(ValueError):
            inspect(example)

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'a').write_text('a')
            manifest=digest('a')+'  a\n'
            (root/'SHA256SUMS').write_text(manifest)
            self.assertEqual(inventory(root,digest(manifest)),1)
            with self.assertRaises(ValueError): inventory(root,digest('changed'))
            (root/'a').write_text('modified')
            with self.assertRaises(ValueError): inventory(root,digest(manifest))

    def test_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for row in [digest('a')+'  ../other\n',(digest('a')+'  a\n')*2]:
                (root/'SHA256SUMS').write_text(row)
                with self.assertRaises(ValueError):
                    inventory(root,digest(row))


if __name__=='__main__':
    unittest.main()
