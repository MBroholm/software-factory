"""SQLite owns the durable slot; labels and workflow guards cannot release it."""
import json
from contextvars import ContextVar
import os
from pathlib import Path
import sqlite3
import time
from contextlib import contextmanager, closing
from .contracts import canonical, digest, attempt_uuid, validate, validate_execution

class Conflict(Exception):
    pass

class Missing(Exception):
    pass

class Busy(Exception):
    """The bounded SQLite lock wait expired; no permission to replay effects."""

class Connection(sqlite3.Connection):

    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()
SCHEMA = "\n            CREATE TABLE IF NOT EXISTS control (id INTEGER PRIMARY KEY CHECK(id=1), paused INTEGER NOT NULL);\n            INSERT OR IGNORE INTO control VALUES(1,0);\n            CREATE TABLE IF NOT EXISTS tasks (\n              repository TEXT NOT NULL, issue_number INTEGER NOT NULL, owner_id INTEGER NOT NULL,\n              branch TEXT NOT NULL, current_attempt TEXT, manifest TEXT,\n              PRIMARY KEY(repository,issue_number));\n            CREATE TABLE IF NOT EXISTS authorizations (\n              id TEXT PRIMARY KEY, repository TEXT NOT NULL, issue_number INTEGER NOT NULL,\n              kind TEXT NOT NULL, initial_approval_event INTEGER NOT NULL, specification_digest TEXT NOT NULL,\n              source_digest TEXT NOT NULL, refs TEXT NOT NULL, approved_entered_at TEXT NOT NULL,\n              FOREIGN KEY(repository,issue_number) REFERENCES tasks(repository,issue_number));\n            CREATE TABLE IF NOT EXISTS attempts (\n              id TEXT PRIMARY KEY, repository TEXT NOT NULL, issue_number INTEGER NOT NULL,\n              predecessor TEXT REFERENCES attempts(id), authorization_id TEXT NOT NULL UNIQUE REFERENCES authorizations(id),\n              payload_hash TEXT NOT NULL, payload TEXT NOT NULL, base_sha TEXT NOT NULL,\n              status TEXT NOT NULL, accepted_at REAL, started_at REAL, deadline REAL, stopped_at REAL,\n              unit_name TEXT, unit_identity TEXT, result_id TEXT, result TEXT, start_body TEXT,\n              cancellation TEXT, release_evidence TEXT,\n              FOREIGN KEY(repository,issue_number) REFERENCES tasks(repository,issue_number));\n            CREATE TABLE IF NOT EXISTS reservation (\n              id INTEGER PRIMARY KEY CHECK(id=1), attempt_id TEXT REFERENCES attempts(id),\n              generation INTEGER NOT NULL, reserved_at REAL, hold_reason TEXT, release_evidence TEXT);\n            INSERT OR IGNORE INTO reservation(id,generation) VALUES(1,0);\n            CREATE TABLE IF NOT EXISTS questions (\n              id TEXT PRIMARY KEY, attempt_id TEXT NOT NULL UNIQUE REFERENCES attempts(id),\n              text TEXT NOT NULL, context TEXT NOT NULL, owner_answer_comment_id INTEGER,\n              owner_answer_body_hash TEXT, consumed_by_attempt TEXT UNIQUE REFERENCES attempts(id), claim TEXT);\n            CREATE TABLE IF NOT EXISTS effects (\n              attempt_id TEXT NOT NULL REFERENCES attempts(id), kind TEXT NOT NULL, intent_hash TEXT NOT NULL,\n              content TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','confirmed','unknown')),\n              external TEXT, observed_at REAL NOT NULL, PRIMARY KEY(attempt_id,kind));\n            CREATE TABLE IF NOT EXISTS push_recovery (\n              attempt_id TEXT PRIMARY KEY REFERENCES attempts(id), evidence TEXT NOT NULL);\n            CREATE TABLE IF NOT EXISTS rejected_pr_recovery (\n              attempt_id TEXT PRIMARY KEY REFERENCES attempts(id), evidence TEXT NOT NULL);\n            "

class Ledger:
    SCHEMA_VERSION = 2
    LOCK_WAIT_SECONDS = 10
    EVIDENCE_TABLES = ('advanced_events', 'schema_migrations')

    def __init__(self, path, clock=time.time):
        self.path = str(path)
        self.clock = clock
        self.fence = None
        self.broker_readiness_context = ContextVar('broker_readiness_request', default=None)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                version = c.execute('PRAGMA user_version').fetchone()[0]
                tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
                if version == self.SCHEMA_VERSION:
                    self._validate_schema(c)
                elif version == 0 and (not tables):
                    for statement in SCHEMA.split(';'):
                        if statement.strip():
                            c.execute(statement)
                    self._factory_schema(c)
                    c.execute('INSERT INTO schema_migrations(version,backup_path,backup_sha256,recorded_at) VALUES(?,?,?,?)', (self.SCHEMA_VERSION, None, None, self.clock()))
                    c.execute('PRAGMA user_version=2')
                else:
                    raise Conflict('unsupported writable ledger schema; fresh initialization required')
                c.commit()
            except Exception:
                c.rollback()
                raise

    def _validate_schema(self, c):
        with closing(sqlite3.connect(':memory:')) as expected:
            expected.executescript(SCHEMA)
            self._factory_schema(expected)
            names = [r[0] for r in expected.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for name in names:
                wanted = [tuple(r) for r in expected.execute('PRAGMA table_info(' + name + ')')]
                actual = [tuple(r) for r in c.execute('PRAGMA table_info(' + name + ')')]
                if wanted != actual:
                    raise Conflict('unsupported ledger schema: ' + name)
        actual_tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if actual_tables != set(names):
            raise Conflict('unsupported ledger schema tables')
        triggers = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        required = {name + '_' + op for name in self.EVIDENCE_TABLES for op in ('no_update', 'no_delete')}
        if not required <= triggers:
            raise Conflict('incomplete append-only ledger schema')

    def _factory_schema(self, c):
        c.execute('CREATE TABLE advanced_events (sequence INTEGER PRIMARY KEY, kind TEXT NOT NULL, identity TEXT NOT NULL, body TEXT NOT NULL, recorded_at REAL NOT NULL)')
        c.execute('CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, backup_path TEXT, backup_sha256 TEXT, recorded_at REAL NOT NULL)')
        for name in self.EVIDENCE_TABLES:
            for operation in ('UPDATE', 'DELETE'):
                c.execute('CREATE TRIGGER ' + name + '_no_' + operation.lower() + ' BEFORE ' + operation + ' ON ' + name + " BEGIN SELECT RAISE(ABORT, 'append-only factory evidence'); END")

    def schema_version(self):
        with self.connect() as c:
            return c.execute('PRAGMA user_version').fetchone()[0]

    def append_evidence(self, kind, identity, body):
        if kind not in ('baseline', 'candidate', 'verification', 'execution', 'artifact', 'broker', 'lifecycle', 'retention_notified'):
            raise ValueError('unsupported factory evidence kind')
        if not isinstance(identity, str) or not 0 < len(identity) <= 160:
            raise ValueError('bounded factory evidence identity required')
        encoded = canonical(body)
        if len(encoded.encode()) > 256 * 1024:
            raise ValueError('factory evidence too large')
        with self.tx() as c:
            return c.execute('INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES(?,?,?,?)', (kind, identity, encoded, self.clock())).lastrowid

    def evidence_history(self, kind, identity):
        with self.connect() as c:
            return [dict(row, body=json.loads(row['body'])) for row in c.execute('SELECT * FROM advanced_events WHERE kind=? AND identity=? ORDER BY sequence', (kind, identity))]

    def connect(self):
        c = sqlite3.connect(self.path, timeout=self.LOCK_WAIT_SECONDS, isolation_level=None, factory=Connection)
        c.row_factory = sqlite3.Row
        version = c.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, self.SCHEMA_VERSION):
            c.close()
            raise Conflict('unsupported writable ledger schema')
        c.execute('PRAGMA foreign_keys=ON')
        c.execute('PRAGMA synchronous=FULL')
        return c

    @contextmanager
    def tx(self):
        c = self.connect()
        try:
            c.execute('BEGIN IMMEDIATE')
            if self.fence:
                from .state_fence import history_hash
                before = history_hash(c)
            yield c
            ticket = self.fence.prepare(before, c) if self.fence else None
            c.commit()
            if self.fence and ticket is not None:
                self.fence.confirm(ticket)
        except sqlite3.OperationalError as error:
            c.rollback()
            if getattr(error, 'sqlite_errorcode', 0) & 0xff in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise Busy('runner database busy; reconcile the original operation before retrying') from None
            raise
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def slot(self):
        with self.connect() as c:
            return dict(c.execute('SELECT * FROM reservation WHERE id=1').fetchone())

    def _get(self, c, id):
        a = c.execute('SELECT * FROM attempts WHERE id=?', (id,)).fetchone()
        if not a:
            raise Missing(id)
        a = dict(a)
        for key in ('payload', 'unit_identity', 'result', 'start_body', 'cancellation', 'release_evidence'):
            if a[key]:
                a[key] = json.loads(a[key])
        q = c.execute('SELECT * FROM questions WHERE attempt_id=?', (id,)).fetchone()
        a['question'] = dict(q) if q else None
        if a['question'] and a['question']['claim']:
            a['question']['claim'] = json.loads(a['question']['claim'])
        a['effects'] = [{**dict(e), 'content': json.loads(e['content']), 'external': json.loads(e['external']) if e['external'] else None} for e in c.execute('SELECT * FROM effects WHERE attempt_id=? ORDER BY kind', (id,))]
        row = c.execute("SELECT body FROM advanced_events WHERE kind='execution' AND identity=? ORDER BY sequence DESC LIMIT 1", (id,)).fetchone()
        a.update(json.loads(row[0]) if row else {'protocol_version': 2, 'execution_backend': 'docker-v1', 'phase': a['status'], 'executions': [], 'verification': None})
        return a

    def get(self, id):
        with self.connect() as c:
            return self._get(c, id)

    def reserve(self, id, p):
        validate('reservation', p)
        if id != attempt_uuid(p):
            raise Conflict('attempt identity mismatch')
        with self.tx() as c:
            old = c.execute('SELECT payload_hash FROM attempts WHERE id=?', (id,)).fetchone()
            if old:
                if old[0] != digest(p):
                    raise Conflict('immutable payload conflict')
                return (200, self._get(c, id))
            if c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0]:
                raise Conflict('runner paused')
            slot = c.execute('SELECT * FROM reservation WHERE id=1').fetchone()
            if slot['attempt_id'] or slot['hold_reason']:
                raise Conflict('slot occupied or held')
            auth = p['authorization']
            aid = p['repository'] + ':' + auth['id']
            if c.execute('SELECT 1 FROM authorizations WHERE id=?', (aid,)).fetchone():
                raise Conflict('authorization consumed')
            if auth['kind'] == 'answer':
                self._check_continuation(c, p)
            if auth['kind'] == 'rework':
                previous=self._get(c,p['predecessor'])
                current=c.execute('SELECT current_attempt FROM tasks WHERE repository=? AND issue_number=?',(p['repository'],p['issue_number'])).fetchone()
                if not current or current[0]!=previous['id']:raise Conflict('stale review predecessor')
                from .rework import require_predecessor
                try:require_predecessor(previous,p)
                except ValueError as error:raise Conflict(str(error)) from None
            if auth['kind'] == 'retry':
                self._check_retry(c, p)
            c.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?) ON CONFLICT(repository,issue_number) DO UPDATE SET current_attempt=excluded.current_attempt', (p['repository'], p['issue_number'], p['owner_author_id'], p['branch'], id, None))
            c.execute('INSERT INTO authorizations VALUES(?,?,?,?,?,?,?,?,?)', (aid, p['repository'], p['issue_number'], auth['kind'], auth['initial_approval_event'], p['source']['specification_digest'], p['source']['source_digest'], canonical(auth['references']), auth['approved_entered_at']))
            c.execute('INSERT INTO attempts(id,repository,issue_number,predecessor,authorization_id,payload_hash,payload,base_sha,status) VALUES(?,?,?,?,?,?,?,?,?)', (id, p['repository'], p['issue_number'], p['predecessor'], aid, digest(p), canonical(p), p['base_sha'], 'reserved'))
            if auth['kind'] == 'answer':
                c.execute('UPDATE questions SET consumed_by_attempt=? WHERE attempt_id=? AND consumed_by_attempt IS NULL', (id, p['predecessor']))
            c.execute('UPDATE reservation SET attempt_id=?,generation=generation+1,reserved_at=?,hold_reason=NULL,release_evidence=NULL WHERE id=1', (id, self.clock()))
            return (201, self._get(c, id))

    def _owned(self, c, id, generation=None):
        s = c.execute('SELECT * FROM reservation WHERE id=1').fetchone()
        if s['attempt_id'] != id or (generation is not None and s['generation'] != generation):
            raise Conflict('stale reservation generation')
        return s

    def accept(self, id, b):
        validate('start', b)
        with self.tx() as c:
            a = self._get(c, id)
            if a['start_body']:
                if a['start_body'] != b:
                    raise Conflict('start conflict')
                return (200, a)
            slot = self._owned(c, id, b['generation'])
            if slot['hold_reason']:
                raise Conflict('reservation held')
            if a['cancellation']:
                raise Conflict('cancelled')
            if b['building']['issue_number'] != a['issue_number'] or b['building']['source_digest'] != a['payload']['source']['source_digest']:
                raise Conflict('Building/source mismatch')
            if a['status'] != 'reserved':
                raise Conflict('not reserved')
            c.execute("UPDATE attempts SET status='accepted',accepted_at=?,start_body=? WHERE id=?", (self.clock(), canonical(b), id))
            return (202, self._get(c, id))

    def claim_dispatch(self, id):
        with self.tx() as c:
            a = self._get(c, id)
            self._owned(c, id)
            if a['status'] != 'accepted' or a['cancellation']:
                raise Conflict('dispatch already claimed or cancelled')
            unit = None
            c.execute("UPDATE attempts SET status='dispatching',unit_name=? WHERE id=?", (unit, id))

    def claim_worker(self, id):
        with self.tx() as c:
            a = self._get(c, id)
            self._owned(c, id)
            if a['payload'].get('contract_version') != 2 or a['status'] != 'dispatching':
                raise Conflict('factory worker already claimed or wrong protocol')
            now = self.clock()
            c.execute("UPDATE attempts SET status='running',started_at=?,deadline=? WHERE id=?", (now, now + 1800, id))
            self._phase(c, id, 'preparing', [], None)
            return self._get(c, id)

    def _phase(self, c, id, phase, executions, verification):
        value = {'protocol_version': 2, 'execution_backend': 'docker-v1', 'phase': phase, 'executions': executions, 'verification': verification}
        validate_execution('attempt_phase', value)
        c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('execution',?,?,?)", (id, canonical(value), self.clock()))

    def phase(self, id, phase, *, execution=None, verification=None):
        with self.tx() as c:
            a = self._get(c, id)
            slot = self._owned(c, id)
            if a['payload'].get('contract_version') != 2 or a['status'] != 'running':
                raise Conflict('active factory attempt required')
            executions = list(a['executions'])
            if execution:
                validate_execution('execution_reference', execution)
                if execution['attempt_id'] != id or execution['generation'] != slot['generation']:
                    raise Conflict('execution ownership mismatch')
                old = next((r for r in executions if r['job_id'] == execution['job_id']), None)
                if old and old != execution:
                    raise Conflict('execution registration changed')
                if old is None:
                    executions.append(execution)
            self._phase(c, id, phase, executions, verification or a.get('verification'))

    def hold(self, id, reason):
        with self.tx() as c:
            self._owned(c, id)
            c.execute('UPDATE reservation SET hold_reason=? WHERE id=1', (reason[:512],))

    def cancel(self, id, b):
        validate('cancellation', b)
        with self.tx() as c:
            a = self._get(c, id)
            if a['cancellation']:
                if a['cancellation'] != b:
                    raise Conflict('cancellation conflict')
                return (200, a)
            c.execute('UPDATE attempts SET cancellation=? WHERE id=?', (canonical(b), id))
            return (202, self._get(c, id))

    def finish(self, id, result, manifest=None, expected_status=None):
        with self.tx() as c:
            a = self._get(c, id)
            validate('result_v2', result)
            if result['attempt'] != id or result['id'] != id + '-result' or result['source'] != a['payload']['source']:
                raise Conflict('factory result source/attempt mismatch')
            if result['outcome'] == 'done':
                from .effects import require_verification
                from .verification import public_verification
                record = require_verification(c, a, result['pushed_sha'])
                if result['verification'] != a['verification'] or result['runner_checks'] != public_verification(record):
                    raise Conflict('factory result verification changed')
            if expected_status is not None and a['status'] not in expected_status:
                raise Conflict('reconciliation raced dispatch')
            if a['result']:
                if a['result'] != result:
                    raise Conflict('immutable result conflict')
                return
            stopped = bool(result['stopped_proof'])
            if True and result.get('not_dispatched') and (not a['executions']):
                stopped = True
            c.execute('UPDATE attempts SET result=?,result_id=?,status=?,stopped_at=? WHERE id=?', (canonical(result), result['id'], 'terminal' if stopped else 'awaiting_stop', self.clock() if stopped else None, id))
            if result['outcome'] == 'question':
                q = result['question']
                c.execute('INSERT INTO questions(id,attempt_id,text,context) VALUES(?,?,?,?)', (id + '-q1', id, q['text'], q['context']))
            if manifest:
                c.execute('UPDATE tasks SET manifest=? WHERE repository=? AND issue_number=?', (canonical(manifest), a['repository'], a['issue_number']))

    def confirm_stopped(self, id, proofs):
        """Append stop recovery without upgrading an interrupted outcome to success."""
        with self.tx() as c:
            a = self._get(c, id)
            self._owned(c, id)
            if a['payload'].get('contract_version') != 2 or not a['result']:
                raise Conflict('factory terminal result required')
            refs = {ref['job_id']: ref for ref in a['executions']}
            if not refs or not isinstance(proofs, list) or len(proofs) != len(refs):
                raise Conflict('all registered job proofs required')
            by_job = {}
            for proof in proofs:
                validate_execution('stopped_proof', proof)
                ref = proof['execution']
                key = ref['job_id']
                if proof['backend'] != 'docker-v1' or key in by_job or refs.get(key) != ref:
                    raise Conflict('foreign or duplicate stopped proof')
                by_job[key] = proof
            r = a['result']
            if any((by_job.get(p['execution']['job_id']) != p for p in r['stopped_proofs'])):
                raise Conflict('retained stopped evidence changed')
            ordered = [by_job[ref['job_id']] for ref in a['executions']]
            if r['stopped_proof']:
                if r['stopped_proofs'] != ordered:
                    raise Conflict('immutable stopped result changed')
                return
            if r['outcome'] == 'done' or r['pushed_sha'] is not None:
                raise Conflict('successful publication cannot be reconstructed from stop recovery')
            recovered = {**r, 'stopped_proof': ordered[0], 'stopped_proofs': ordered, 'cancelled': bool(a['cancellation'])}
            validate('result_v2', recovered)
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('stop_recovery',?,?,?)", (id, canonical({'previous_result_hash': digest(r), 'stopped_proofs': ordered}), self.clock()))
            self._phase(c, id, 'terminal', a['executions'], a['verification'])
            c.execute("UPDATE attempts SET result=?,stopped_at=?,status='terminal' WHERE id=?", (canonical(recovered), self.clock(), id))

    def questions(self):
        with self.connect() as c:
            return [self._get(c, row[0]) for row in c.execute('SELECT q.attempt_id FROM questions q JOIN attempts a ON a.id=q.attempt_id JOIN tasks t ON t.current_attempt=a.id WHERE q.consumed_by_attempt IS NULL ORDER BY q.id')]

    def claim_answer(self, id, claim):
        from .questions import parse_answer, question_body
        validate('answer', claim)
        with self.tx() as c:
            a = self._get(c, id)
            q = a['question']
            p = a['payload']
            if a['status'] != 'released' or a['cancellation'] or (not q) or (not a['result']['stopped_proof']):
                raise Conflict('question predecessor not safely released')
            if claim['predecessor'] != id or claim['source'] != p['source'] or claim['initial_approval_event'] != p['authorization']['initial_approval_event']:
                raise Conflict('question scope lineage mismatch')
            question = claim['continuation']['question']
            answer = claim['continuation']['answer']
            comment = next((e for e in a['effects'] if e['kind'] == 'comment' and e['status'] == 'confirmed'), None)
            if not comment or question['id'] != q['id'] or question['text'] != q['text'] or (question['context'] != q['context']) or (question['body_sha256'] != digest(question_body(a))) or (question['comment_id'] != comment['external'].get('comment_id')):
                raise Conflict('published question mismatch')
            parsed = parse_answer(answer['body'], q['id'])
            if parsed['scope'] != 'unchanged' or parsed['text'] != answer['text'] or digest(answer['body']) != answer['body_sha256'] or (answer['created_at'] != answer['updated_at']) or (claim['authorization_id'] != f"answer:{q['id']}:{answer['id']}"):
                raise Conflict('invalid captured answer')
            if q['claim']:
                if q['claim'] != claim:
                    raise Conflict('answer claim immutable; owner recovery required')
                return q['claim']
            if q['consumed_by_attempt']:
                raise Conflict('question already consumed')
            current = c.execute('SELECT current_attempt FROM tasks WHERE repository=? AND issue_number=?', (p['repository'], p['issue_number'])).fetchone()[0]
            if current != id:
                raise Conflict('stale question predecessor')
            c.execute('UPDATE questions SET owner_answer_comment_id=?,owner_answer_body_hash=?,claim=? WHERE attempt_id=?', (answer['id'], answer['body_sha256'], canonical(claim), id))
            return claim

    def _check_continuation(self, c, p):
        a = self._get(c, p['predecessor'])
        if p.get('review') != a['payload'].get('review'):raise Conflict('retained review changed')
        q = a['question']
        old = a['payload']
        if a['status'] != 'released' or a['cancellation'] or (not q) or (not q['claim']) or q['consumed_by_attempt']:
            raise Conflict('continuation predecessor unavailable')
        for field in ('contract_version', 'repository', 'issue_number', 'owner_author_id', 'source', 'specification', 'branch', 'base_sha', 'model_config'):
            if p[field] != old[field]:
                raise Conflict('approved input changed')
        if p.get('history', []) != old.get('history', []) + ([old['continuation']] if 'continuation' in old else []):
            raise Conflict('continuation history changed')
        if p['authorization']['initial_approval_event'] != q['claim']['initial_approval_event'] or p['continuation'] != q['claim']['continuation'] or p['authorization']['id'] != q['claim']['authorization_id'] or (p['manifest'] != a['result']['manifest']) or (p['discussion'] != old['discussion']):
            raise Conflict('answer/manifest is not the durable claim')
        current = c.execute('SELECT current_attempt FROM tasks WHERE repository=? AND issue_number=?', (p['repository'], p['issue_number'])).fetchone()[0]
        if current != a['id']:
            raise Conflict('stale continuation')

    def continuation_payload(self, id, approved_entered_at, approval_event):
        from copy import deepcopy
        a = self.get(id)
        q = a['question']
        if not q or not q['claim']:
            raise Conflict('no durable answer claim')
        claim = q['claim']
        p = deepcopy(a['payload'])
        p.update(predecessor=id, manifest=a['result']['manifest'], continuation=claim['continuation'], history=p.get('history', []) + ([p['continuation']] if 'continuation' in p else []))
        answer = claim['continuation']['answer']
        p['authorization'] = {'id': claim['authorization_id'], 'kind': 'answer', 'initial_approval_event': claim['initial_approval_event'], 'approved_entered_at': approved_entered_at, 'references': [claim['initial_approval_event'], answer['id']], 'approval_event': approval_event}
        return p

    def effect(self, id, kind, b):
        from .effects import journal
        validate('effect', b)
        return journal(self, id, kind, b)

    def release(self, id, b):
        from .effects import release
        validate('release', b)
        return release(self, id, b)

    def current_task(self, repository, issue_number):
        with self.connect() as c:
            row=c.execute('SELECT current_attempt FROM tasks WHERE repository=? AND issue_number=?',(repository,issue_number)).fetchone()
            return self._get(c,row[0]) if row and row[0] else None

    def retries(self):
        with self.connect() as c:
            return [self._get(c, r[0]) for r in c.execute("SELECT a.id FROM attempts a JOIN tasks t ON t.current_attempt=a.id WHERE a.status='released' AND a.cancellation IS NULL AND json_extract(a.result,'$.outcome')='stuck' ORDER BY a.id")]

    def _check_retry(self, c, p):
        a = self._get(c, p['predecessor'])
        if p.get('review') != a['payload'].get('review'):raise Conflict('retained review changed')
        old = a['payload']
        current = c.execute('SELECT current_attempt FROM tasks WHERE repository=? AND issue_number=?', (p['repository'], p['issue_number'])).fetchone()
        if not current or current[0] != a['id'] or a['status'] != 'released' or a['cancellation'] or (a['result']['outcome'] != 'stuck') or (not (a['result']['stopped_proof'] or (True and a['result'].get('not_dispatched') and (not a['executions'])))) or any((e['status'] != 'confirmed' for e in a['effects'])):
            raise Conflict('retry predecessor not reconciled')
        for k in ('contract_version', 'repository', 'issue_number', 'owner_author_id', 'branch'):
            if p[k] != old[k]:
                raise Conflict('retry task changed')
        if p['manifest'] != a['result']['manifest']:
            raise Conflict('retry work provenance changed')
        if p['source'] == old['source'] and p.get('history', []) != old.get('history', []) + ([old['continuation']] if 'continuation' in old else []):
            raise Conflict('retry history changed')
        if p['source'] == old['source'] and (p['specification'] != old['specification'] or p['base_sha'] != old['base_sha'] or p['authorization']['initial_approval_event'] != old['authorization']['initial_approval_event']):
            raise Conflict('unchanged retry scope mismatch')
        if p['source'] != old['source'] and p['authorization']['initial_approval_event'] != p['authorization']['approval_event']:
            raise Conflict('changed retry requires renewed explicit approval')
