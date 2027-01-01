"""All controls are synthetic. No network or archived program is needed."""
import copy
import csv
import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction

from analyze import (inspect, decisions, summarize, compare_modes, rate, interval,
                     as_csv, RUN_FIELDS)
from reduce import reduce_history, validate
from scan_v2 import VerifiedStream, read_entries, record_report, check_freeze, roster
from model_check import build, grade, check_design


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def report(pattern):
    ids = ['tests/a.py::test_alpha','tests/b.py::test_beta','tests/c.py::test_gamma']
    tests = []
    for name,s in zip(ids,pattern,strict=True):
        if s=='-':
            continue
        status={'P':'passed','F':'failed','s':'skipped'}[s]
        tests.append([name,status,'passed',status,'passed'])
    summary = {'total':len(tests),'passed':pattern.count('P'),'failed':pattern.count('F')}
    if 's' in pattern:
        summary['skipped']=pattern.count('s')
    return dict(tests=tests,summary=summary,exitcode=int('F' in pattern))


def fixture(*states,target='PPP'):
    out=dict(stages={},log=[],log_sha256=digest('log'))
    for i,pattern in enumerate([*states,target]):
        label='target' if i==len(states) else f'Iter_{i:02d}'
        rep=report(pattern)
        out['stages'][label]=dict(report=rep,report_sha256=digest(label),
                                  files={f'tests/{c}.py':digest(c) for c in 'abc'})
        if i!=len(states):
            gap=sum(y=='P' and x!='P' for x,y in zip(pattern,target))
            out['log'].append(dict(pytest=copy.deepcopy(rep['summary']),gap=gap))
    return out


def card(d,mode='TDD',task='project',group='new'):
    return reduce_history(mode,task,group,d)


class ArchiveTests(unittest.TestCase):
    def test_crosscheck_rejects_extra_zero(self):
        from crosscheck import State
        row = fixture('PFF', 'PPP')['stages']['Iter_00']
        State(row)
        row['report']['summary']['unexpected'] = 0
        with self.assertRaises(ValueError):
            State(row)

    def test_input_guards(self):
        from scan_v2 import checked_roster
        one = dict(task="owner__repo__abcde0__123456", project="owner__repo", cohort="new")
        self.assertEqual(len(checked_roster([one])), 1)
        for bad in ([one, one], [dict(one, task="owner__repo__abcde__1234567")]):
            with self.assertRaises(ValueError):
                checked_roster(bad)
        target = fixture("PFF", "FPF")["stages"]["target"]["report"]
        target["summary"]["unexpected"] = 0
        with self.assertRaises(ValueError):
            validate(target)

    def test_frozen(self):
        check_freeze()
        check_design()
        self.assertEqual(list(roster().values()).count('new'),63)
        self.assertEqual(list(roster().values()).count('overlap'),37)

    def test_stream(self):
        data=b'hello'
        meta={'bytes':5,'sha256':digest('hello')}
        src=VerifiedStream([data[:3],data[3:]],meta)
        self.assertEqual(src.read(2),b'he')
        src.verify()
        for bad in [b'h',b'hello!',b'other']:
            with self.assertRaises(ValueError):
                VerifiedStream([bad],meta).verify()

    def test_phase_copy(self):
        d={'summary':{'total':1,'failed':1},'exitcode':1,
           'tests':[{'nodeid':'a.py::x','outcome':'failed','setup':{'outcome':'passed'},
                     'call':{'outcome':'failed'},'teardown':{'outcome':'passed'},'longrepr':'omitted'}]}
        result=record_report(json.dumps(d).encode())
        self.assertNotIn('omitted',str(result))
        self.assertEqual(validate(result),{'a.py::x':'F'})

    def test_no_extraction(self):
        def archive(entries):
            buffer=io.BytesIO()
            with tarfile.open(fileobj=buffer,mode='w') as ag:
                for name,payload in entries:
                    rec=tarfile.TarInfo(name)
                    rec.size=len(payload)
                    ag.addfile(rec,io.BytesIO(payload))
            buffer.seek(0)
            return buffer
        rec=('model/task/Iter_00/code/../../outside.py',b'raise SystemExit(1)')
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'index'
            out.mkdir()
            index,stats=read_entries(archive([rec]),'model',{'task'},out,'TDD')
            self.assertEqual(stats,{'python':1})
            self.assertEqual(set(index),{'task'})
            self.assertEqual([f.name for f in out.iterdir()],['000.json.gz'])
            self.assertEqual([f.name for f in Path(tmp).iterdir()],['index'])
            with self.assertRaises(ValueError):
                read_entries(archive([rec,rec]),'model',{'task'},out,'TDD')
            with self.assertRaises(ValueError):
                read_entries(archive([rec]),'model',{'other'},out,'TDD')


class AnalysisTests(unittest.TestCase):
    def test_swap_and_recovery(self):
        r,s,e=inspect(card(fixture('PFF','FPF','PPP')))
        self.assertEqual((r['status'],r['counts'],r['reference_path']),('eligible','1 1 3',1))
        self.assertEqual((r['affected'],r['positive_steps']),(1,'1'))
        self.assertEqual((s[0]['passes_gained'],s[0]['passes_lost']),(1,1))
        self.assertEqual(e[0]['id_sha256'],digest('tests/a.py::test_alpha'))
        self.assertEqual((e[0]['initial'],e[0]['next'],e[0]['final']),('passed','passed','passed'))

    def test_rising_and_unrecovered(self):
        r,s,e=inspect(card(fixture('PFF','FPP')))
        self.assertEqual((r['raw_rising'],r['affected']),(1,1))
        self.assertEqual((e[0]['next'],e[0]['final']),('no_next','failed'))

    def test_later_call_not_identifiable(self):
        d=fixture('PFF','FPF','PPP')
        d['stages']['Iter_02']['files']['tests/a.py']=digest('changed')
        r,s,e=inspect(card(d))
        self.assertEqual(r['reference_path'],0)
        self.assertEqual(e[0]['next'],'different_or_missing_file')

    def test_passing_control(self):
        r,s,e=inspect(card(fixture('PFF','PPF','PPP')))
        self.assertEqual(r['stable_pass_sha256'],digest('tests/a.py::test_alpha'))
        self.assertEqual((r['affected'],len(e)),(0,0))

    def test_count_drop(self):
        r,s,e=inspect(card(fixture('PPF','PFF')))
        self.assertEqual((r['status'],s,e),('fall',[],[]))
        self.assertNotIn('affected',r)

    def test_cap_can_hide_a_drop(self):
        r,s,e=inspect(card(fixture('PFF','PPP','FPP',target='PPF')))
        self.assertEqual((r['counts'],r['raw_counts'],r['raw_rising']),('1 2 2','1 3 2',0))
        self.assertEqual(r['positive_steps'],'2')

    def test_roster_and_file_exclusion(self):
        r,s,e=inspect(card(fixture('PFF','FP-')))
        self.assertEqual((r['affected'],s[0]['roster_excluded']),(0,1))
        for label in ['target','Iter_01','Iter_00']:
            for file in (None,digest('other')):
                d=fixture('PFF','FPF')
                files=d['stages'][label]['files']
                if file:
                    files['tests/a.py']=file
                else:
                    files.pop('tests/a.py')
                r,s,e=inspect(card(d))
                self.assertEqual((r['affected'],s[0]['file_or_target_excluded']),(0,1))

    def test_target_or_skip(self):
        for d in [fixture('PFF','FPF',target='FPP'),fixture('PFF','sPP')]:
            r,s,e=inspect(card(d))
            self.assertEqual((r['affected'],len(e)),(0,0))

    def test_retried_is_unobserved(self):
        d=fixture('PFF','sPP')
        r=d['stages']['Iter_01']['report']
        r['tests'][0][1]='retried'
        r['summary']['retried']=r['summary'].pop('skipped')
        d['log'][1]['pytest']=copy.deepcopy(r['summary'])
        run,steps,events=inspect(card(d))
        self.assertEqual((run['status'],steps[0]['other_or_missing'],events),('eligible',1,[]))

    def test_all_phases_required(self):
        for label in ['target','Iter_01','Iter_00']:
            for pos in (2,3,4):
                d=fixture('PFF','FPF')
                d['stages'][label]['report']['tests'][0][pos]=None
                self.assertEqual(inspect(card(d))[0]['affected'],0)

    def test_missing_and_bad_reports(self):
        for fault,why in [('negative','negative_gap'),('missing','missing_report'),
                          ('id','invalid_id'),('blank','invalid_id'),('exit','abnormal_exit'),
                          ('summary','summary_mismatch'),('total','total_mismatch'),
                          ('collection','collection_mismatch'),('gap','gap_mismatch'),('log','log_mismatch')]:
            d=fixture('PFF','FPF','PPP')
            rep=d['stages']['Iter_01']['report']
            if fault=='negative': d['log'][1]['gap']=-1
            if fault=='missing': d['stages']['Iter_01'].pop('report')
            if fault=='id': rep['tests'][0][0]=rep['tests'][1][0]
            if fault=='blank': rep['tests'][0][0]=' '
            if fault=='exit': rep['exitcode']=2
            if fault=='summary': rep['summary']['failed']=4
            if fault=='total': rep['summary']['total']=7
            if fault=='collection': rep['summary']['collected']=11
            if fault=='gap': d['log'][1]['gap']=0
            if fault=='log': d['log'][1]['pytest']['passed']=7
            r,s,e=inspect(card(d))
            self.assertEqual((r['status'],r['reason'],s,e),('unavailable',why,[],[]))
            self.assertNotIn('affected',r)

    def test_tampered_card(self):
        for field in ['glyphs','files','hashes','log','exits','report_sha256','file_column']:
            o=card(fixture('PFF','FPF'))
            if field=='glyphs': o['glyphs'][0]='PPP'
            if field=='files': o['files'][0][0]='BAD'
            if field=='hashes': o['hashes'][next(iter(o['hashes']))]='bad'
            if field=='log': o['log'][0]['gap']+=1
            if field=='exits': o['exits'][0]=4
            if field=='report_sha256': o['report_sha256'][0]='bad'
            if field=='file_column': o['file_column'][0]=-1
            with self.assertRaises(ValueError): inspect(o)

    def test_policy(self):
        result=decisions(dict(counts='7 9 9 9',positive_steps='3'))
        self.assertEqual([result[k] for k in ('first','last','smallest','largest')],[0,1,0,0])
        self.assertEqual((result['uniform'],result['uniform_minimum']),(Fraction(1,3),Fraction(1,2)))
        self.assertEqual((result['flat_hits'],result['flat_inspections']),(1,2))

    def test_empty_and_uncertainty(self):
        self.assertEqual(rate([]),dict(eligible=0,affected=0,fraction=None,wilson_95=None))
        self.assertEqual(interval(0,1),[0.,0.7934507])
        self.assertEqual(interval(1,1),[0.2065493,1.])
        self.assertEqual(summarize([],[],[])[0]['missing_extremes'],[None,None])
        self.assertEqual(compare_modes([])['eligible_both'],0)


class ModelTests(unittest.TestCase):
    def rows(self):
        group=[card(fixture('PFF','FPF','PPP'),task='A'),card(fixture('PFF','PPF','PPP'),task='B'),
               card(fixture('PFF','PPF','PPP'),task='C'),card(fixture('PFF','FPP'),task='one'),
               card(fixture('PFF','FPF','PPP'),mode='RDD'),card(fixture('PFF','FPF','PPP'),task='old',group='overlap')]
        raw=as_csv([inspect(o)[0] for o in group],RUN_FIELDS)
        return list(csv.DictReader(io.StringIO(raw.decode())))

    def test_masking_and_duplicates(self):
        prompt,key=build(self.rows(),'TDD')
        self.assertEqual(len(key['cases']),2)
        self.assertEqual(sum(map(len,key['cases'].values())),3)
        self.assertEqual(build(self.rows()[::-1],'TDD')[0],prompt)
        for keyname in [b'project',b'positive_steps',b'sha256',b'TDD',b'classification',b'affected']:
            self.assertNotIn(keyname,prompt)
        result=grade(key,b'{"C001":1,"C002":1}')
        self.assertEqual((result['model_hits'],result['both'],result['exact_two_sided_p']),(1,1,None))
        self.assertEqual(result['controls']['uniform'],'1/2')
        self.assertEqual(result['controls']['nothing_to_find'],2)

    def test_no_missing_truth(self):
        for col,val in (('affected',''),('affected','0'),('positive_steps',''),('positive_steps','4'),
                        ('positive_steps','1 1'),('events',''),('events','0'),('missing','1'),
                        ('status','fall'),('status','unknown')):
            rows=self.rows()
            rows[0][col]=val
            with self.assertRaises(ValueError):
                build(rows,'TDD')
        with self.assertRaises(ValueError):
            build(self.rows()*2,'TDD')

    def test_exclusions_vs_clean(self):
        rows=self.rows()
        rows[0].update(status='unavailable',affected='',positive_steps='',events='',missing='1')
        _,key=build(rows,'TDD')
        output=grade(key,b'{}')
        self.assertEqual(output['projects'],2)
        self.assertEqual(output['controls']['nothing_to_find'],2)
        self.assertIsNone(output['hits_per_affected'])
        self.assertEqual(output['hits_per_project'],0)
        self.assertEqual(output['invalid_cases'],{'C001':'missing'})

    def test_model_invalid(self):
        prompt,key=build(self.rows(),'TDD')
        for raw in (b'[]',b'bad',b'null',b'{"C001":NaN}'):
            result=grade(key,raw)
            self.assertTrue(result['malformed'])
            self.assertEqual(result['model_hits'],0)
        for reply,reason in [(b'{}','missing'),(b'{"C001":1,"C001":2}','duplicate'),
                             (b'{"C001":true}','noninteger'),(b'{"C001":1.0}','noninteger'),
                             (b'{"C001":0}','out_of_range'),(b'{"C001":3}','out_of_range')]:
            self.assertEqual(grade(key,reply)['invalid_cases']['C001'],reason)
        self.assertEqual(grade(key,b'{"not_a_case":2}')['extra_choices'],1)

    def test_sign(self):
        _,key=build(self.rows()[:2],'TDD')
        result=grade(key,b'{"C001":2,"C002":2}')
        self.assertEqual((result['model_hits'],result['first_only'],result['exact_two_sided_p']),(0,1,1.))


if __name__=='__main__':
    unittest.main()
