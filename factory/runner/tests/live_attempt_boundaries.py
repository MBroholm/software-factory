"""Opt-in loopback acceptance for runner API delivery and process interruption."""
import concurrent.futures
import contextlib
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import uvicorn

from support import Codex, Git, GitHub, Services, outcome, payload
from factory_runner.api import create_app
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Ledger
from factory_runner.reconciler import Reconciler
from factory_runner.worker import Worker

BEARER = 'loopback-fixture-only-no-real-credential'
ATTEMPT = attempt_uuid(payload())
ROOT = f'/v1/attempts/{ATTEMPT}'
START = {'generation': 1, 'building': {'issue_number': 1, 'state': 'Building',
         'source_digest': payload()['source']['source_digest'], 'marker_comment_id': 77}}


def serve(folder, fd, boundary):
    class FixtureLedger(Ledger):
        def accept(self, attempt, start_body):
            if boundary == 'before-accept':
                os._exit(70)
            return super().accept(attempt, start_body)

    ledger = FixtureLedger(folder / 'ledger.db')

    class RecordedServices(Services):
        def start(self, attempt):
            identity = super().start(attempt)
            with (folder / 'dispatches').open('a') as journal:
                journal.write(attempt + '\n')
            return identity

        def observe(self, attempt):
            return {**self.stopped(attempt), 'quiescent': True, 'clock_safe': True}

    services = RecordedServices()
    worker = Worker(ledger, GitHub(payload()), Git(), Codex(outcome()), services)
    reconciler = Reconciler(ledger, services)
    if boundary == 'restart':
        reconciler.reconcile()

    def dispatch(attempt):
        if boundary == 'before-dispatch':
            os._exit(71)
        worker.dispatch(attempt)
        if boundary == 'after-dispatch':
            os._exit(72)
        if boundary == 'before-result-response':
            worker.run(attempt)

    def observe(attempt):
        if boundary == 'before-result-response' and ledger.get(attempt)['result']:
            os._exit(73)

    app = create_app(ledger, BEARER, 'test/fixture', 7, {'test'}, dispatch, observe=observe)
    uvicorn.Server(uvicorn.Config(app, access_log=False, log_level='warning')).run(
        sockets=[socket.socket(fileno=fd)])


def request(port, method, route, body=None):
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        connection.request(method, route, json.dumps(body) if body is not None else None,
                           {'Authorization': 'Bearer ' + BEARER, 'Content-Type': 'application/json'})
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


@contextlib.contextmanager
def server(folder, boundary):
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        port = listener.getsockname()[1]
        fd = listener.fileno()
        process = subprocess.Popen([sys.executable, __file__, 'serve', str(folder), str(fd), boundary],
                                   pass_fds=(fd,))
    try:
        assert request(port, 'GET', '/v1/slot')[0] == 200
        yield port, process
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
            raise


def dropped_response(port, method, route, body, process, exit_status):
    try:
        request(port, method, route, body)
    except http.client.RemoteDisconnected:
        assert process.wait(timeout=5) == exit_status
    else:
        raise AssertionError('expected the API process to exit before replying')


def dispatch_count(folder):
    journal = folder / 'dispatches'
    return len(journal.read_text().splitlines()) if journal.exists() else 0


def run():
    with tempfile.TemporaryDirectory(prefix='factory-loopback-') as directory:
        root = Path(directory)
        with server(root, 'before-accept') as (port, process):
            assert request(port, 'PUT', ROOT+'/reservation', payload())[0] == 201
            dropped_response(port, 'POST', ROOT+'/start', START, process, 70)
        with server(root, 'restart') as (port, _):
            assert request(port, 'GET', ROOT)[1]['status'] == 'reserved'
            other = payload(2)
            assert request(port, 'PUT', f'/v1/attempts/{attempt_uuid(other)}/reservation', other)[0] == 409
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                replies = list(pool.map(lambda _: request(port, 'POST', ROOT+'/start', START), range(8)))
            assert sorted(status for status, _ in replies) == [200] * 7 + [202]
            assert {attempt['id'] for _, attempt in replies} == {ATTEMPT}
            assert dispatch_count(root) == 1
        print('PASS API crash before acceptance and eight concurrent HTTP starts: one generation and dispatch')

        for boundary, exit_status, launches in [('before-dispatch', 71, 0), ('after-dispatch', 72, 1)]:
            case = root / boundary
            case.mkdir()
            with server(case, boundary) as (port, process):
                assert request(port, 'PUT', ROOT+'/reservation', payload())[0] == 201
                dropped_response(port, 'POST', ROOT+'/start', START, process, exit_status)
            with server(case, 'restart') as (port, _):
                status, attempt = request(port, 'POST', ROOT+'/start', START)
                assert status == 200 and attempt['id'] == ATTEMPT
                assert attempt['result']['outcome'] == 'stuck'
                assert attempt['result']['stopped_proof']['cgroup_empty']
                assert request(port, 'GET', '/v1/slot')[1]['attempt_id'] == ATTEMPT
                assert dispatch_count(case) == launches
            print('PASS API crash '+boundary+': same attempt, stopped result, no replacement')

        case = root / 'result'
        case.mkdir()
        with server(case, 'before-result-response') as (port, process):
            assert request(port, 'PUT', ROOT+'/reservation', payload())[0] == 201
            assert request(port, 'POST', ROOT+'/start', START)[0] == 202
            expected = Ledger(case / 'ledger.db').get(ATTEMPT)
            dropped_response(port, 'GET', ROOT, None, process, 73)
        with server(case, 'restart') as (port, _):
            assert request(port, 'GET', ROOT) == (200, expected)
            assert request(port, 'GET', ROOT) == (200, expected)
            assert expected['result']['outcome'] == 'done'
            assert dispatch_count(case) == 1
        print('PASS API crash before result delivery: same result and confirmed effects after restart')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        run()
    else:
        _, _, folder, fd, boundary = sys.argv
        serve(Path(folder), int(fd), boundary)
