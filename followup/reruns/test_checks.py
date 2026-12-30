"""Offline falsification tests. No benchmark code is imported or executed."""
import csv
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from check import offline,verify
from compare import group,draw,options,stats,validate
from isolate import combine
from snapshots import clean,safe
from stream import HERE,eligible,report,compact


class Integrity(unittest.TestCase):
    def setUp(self):
        self.cases=json.loads((HERE/'cases.json').read_bytes())
        self.runtime=json.loads((HERE/'runtime.json').read_bytes())
        with (HERE/'runs.csv').open() as f:
            self.rows=list(csv.DictReader(f))

    def reject(self):
        with self.assertRaises(ValueError):
            verify(self.cases,self.runtime,self.rows)

    def test_saved(self):
        self.assertEqual(len(offline()),21)

    def test_omitted(self):
        self.rows.pop()
        self.reject()

    def test_duplicate_process(self):
        self.rows[0]['instance']=self.rows[1]['instance']
        self.reject()

    def test_reused_receipt(self):
        self.rows[0]['receipt_sha256']=self.rows[1]['receipt_sha256']
        self.reject()

    def test_changed_tree(self):
        self.rows[0]['source']='a'*64
        self.reject()

    def test_changed_runtime(self):
        self.runtime['rerun']['probe']='missing'
        self.reject()

    def test_wrong_job(self):
        self.rows[0]['stage']='Iter_90'
        self.reject()

    def test_changed_control(self):
        self.cases['eliben__pycparser__262a41__febd20']['picks']['control']=1
        self.reject()

    def test_changed_error(self):
        self.rows[0]['error']='ParseError'
        self.reject()

    def test_unsafe_path(self):
        for p in ('/outside','../../test.py','name//file','x/./y','foo/../bar','..'):
            with self.assertRaises(ValueError):
                safe(p)

    def test_unknown_source_change(self):
        with self.assertRaises(ValueError):
            combine({'abc':b'1'},{'xyz':b'2'},'000')


class Matching(unittest.TestCase):
    def test_overlap(self):
        a=dict(next=True,model='m',i=3)
        controls=[dict(next=True,model='m',i=i,clean=True,prior={'n':'h'}) for i in range(7)]
        self.assertEqual([x['i'] for x in options(a,'n','h',controls)],[0,6])
        self.assertEqual(options(a,'n','different',controls),[])
        a['next']=None
        self.assertEqual(options(a,'n','h',controls),[])

    def test_abnormal_calls(self):
        self.assertFalse(clean({'n':'P'},{'n':'passed'}))
        self.assertFalse(clean({'n':'P'},{'n':'P','m':'P'}))
        self.assertFalse(clean({'n':'passed'},{'n':'P'}))
        self.assertTrue(clean({'n':'P','m':'F'},{'n':'P','m':'F'}))

    def test_bad_summary(self):
        row={'nodeid':'x','outcome':'passed'}
        rec=report(compact(dict(exitcode=0,summary={'total':2},tests=[row])))
        with self.assertRaises(ValueError):
            validate(rec)
        self.assertIn('invalid',report(compact({'tests':[row,row]})))

    def test_missing_history(self):
        log=[{'gap':0,'pytest':{'passed':2}},{'gap':-1,'pytest':{}}]
        self.assertFalse(eligible(log))

    def test_unknown_bounds(self):
        bounds=stats([dict(test_loss='?',test_clean='?')],'test')
        self.assertEqual(bounds['percentage_point_range'],[-100,100])

    def test_draw_does_not_use_outcome(self):
        opts=[dict(task='a__b__c',model='a',i=0,test='x',control_model='b',
                   control_i=i,y='F') for i in range(4)]
        selected=draw(group(opts),1)[0]
        self.assertIs(draw(group(list(reversed(opts))),1)[0],selected)
        selected['y']='P'
        self.assertIs(draw(group(opts),1)[0],selected)

    def test_disallow_duplicate_control(self):
        row=dict(task='a__b__c',model='a',i=0,test='x',control_model='b',control_i=5)
        with self.assertRaises(ValueError):
            group([row,row])


if __name__=='__main__':
    unittest.main()
