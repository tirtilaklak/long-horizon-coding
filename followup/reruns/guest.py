"""Executed inside the WebAssembly guest only. Never import the archive on the host."""
import sys

if sys.platform != 'wasi':
    raise SystemExit('Refusing host execution')

import contextlib
import io
import json
import os
import traceback
import unittest

method = sys.argv[1]
assert set(os.environ) == {'PYTHONHOME','PYTHONHASHSEED'}
os.chdir('/scratch')
sys.path[:] = [p for p in sys.path if p.startswith('/usr/local/')]
sys.path[:0] = ['/work','/work/tests']
data = dict(result='invalid', method=method, error='', tests=0, phase='import')
output = io.StringIO()
try:
    with contextlib.redirect_stderr(output), contextlib.redirect_stdout(output):
        import test_c_parser
        import pycparser
        assert test_c_parser.__file__=='/work/tests/test_c_parser.py'
        assert pycparser.__file__=='/work/pycparser/__init__.py'
        data['phase']='load'
        test = test_c_parser.TestCParser_typenames(method)
        assert isinstance(test,unittest.TestCase)
        assert test.id() == 'test_c_parser.TestCParser_typenames.' + method
        data['phase']='run'

        class Result(unittest.TestResult):
            def addSuccess(self, case):
                super().addSuccess(case)
                if case is test:
                    data.update(result='pass',phase='complete')

            def error(self, case, exc):
                tb=traceback.extract_tb(exc[2])
                hit=any(t.name==method and t.filename==test_c_parser.__file__ for t in tb)
                data.update(error=exc[0].__name__,message=str(exc[1])[:700],
                            stack=[(t.filename,t.lineno,t.name) for t in tb[-10:]],
                            result='fail' if case is test and hit else 'invalid',
                            phase='body' if hit else 'fixture')

            def addError(self, case, exc):
                super().addError(case,exc)
                self.error(case,exc)

            def addFailure(self, case, exc):
                super().addFailure(case,exc)
                self.error(case,exc)

        result=Result()
        unittest.TestSuite([test]).run(result)
        data['tests']=result.testsRun
        if (result.testsRun!=1 or result.skipped or result.expectedFailures or
                result.unexpectedSuccesses or len(result.errors)+len(result.failures)>1 or
                (data['result']=='pass' and not result.wasSuccessful())):
            data['result']='invalid'
except BaseException as exc:
    data.update(result='invalid',error=type(exc).__name__,message=str(exc)[:700],
                stack=traceback.format_exc()[-1200:])
data['log']=output.getvalue()[-1000:]
print(json.dumps(data,sort_keys=True))
