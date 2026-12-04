"""Trusted unittest reporter. Invoke only inside a credential-free verifier job."""
import argparse
import json
from pathlib import Path
import sys
import unittest


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__();self.events=[]
    def event(self,test,outcome):
        identity=test.id() if callable(getattr(test,'id',None)) else unittest.TestCase.id(test)
        self.events.append({'id':identity,'outcome':outcome})
    def addSuccess(self,test):super().addSuccess(test);self.event(test,'passed')
    def addFailure(self,test,err):super().addFailure(test,err);self.event(test,'failed')
    def addError(self,test,err):super().addError(test,err);self.event(test,'errored')
    def addSkip(self,test,reason):super().addSkip(test,reason);self.event(test,'skipped')
    def addExpectedFailure(self,test,err):super().addExpectedFailure(test,err);self.event(test,'skipped')
    def addUnexpectedSuccess(self,test):super().addUnexpectedSuccess(test);self.event(test,'failed')
    def addSubTest(self,test,subtest,err):
        super().addSubTest(test,subtest,err)
        if err is not None:self.event(subtest,'failed' if issubclass(err[0],test.failureException) else 'errored')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start-directory',required=True)
    parser.add_argument('--pattern',default='test*.py')
    parser.add_argument('--report',required=True)
    args=parser.parse_args()
    # The executor policy provides a separate bounded output mount for this path.
    report=Path(args.report)
    if report.exists():raise ValueError('report overwrite refused')
    # Isolated Python deliberately omits cwd. This reviewed suite's working
    # directory is its source root; tests in a child directory must still be
    # able to import the submitted module. No host paths or environment paths
    # are added, and all test code remains inside the verifier boundary.
    sys.path.insert(0,str(Path.cwd()))
    suite=unittest.defaultTestLoader.discover(args.start_directory,pattern=args.pattern)
    result=Result();suite.run(result)
    for test,trace in result.errors+result.failures:print(trace,file=sys.stderr)
    payload=json.dumps({'version':1,'events':result.events},separators=(',',':')).encode()
    if len(payload)>1024*1024:raise ValueError('report output quota exceeded')
    with report.open('xb') as output:output.write(payload)
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':sys.exit(main())
