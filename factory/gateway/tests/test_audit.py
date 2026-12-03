"""Trusted gateway evidence: real stream semantics, synthetic upstream only."""
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import unittest
from factory.gateway.audit import Audit,CompletedStream
from factory.gateway.app import Gateway,Denied,UpstreamFailure
from factory.gateway.tests import test_gateway as fixtures


class GatewayAudit(unittest.TestCase):
    open=fixtures.GatewayContracts.open
    def setUp(self):
        fixtures.GatewayContracts.setUp(self)
        self.audit_root=self.root/'audit';self.audit_root.mkdir(mode=0o700)
        self.config=dataclasses.replace(self.config,audit_root=self.audit_root)
        self.gateway=Gateway(self.config,self.credentials,transport=self.transport,
            clock=self.clock,monotonic=self.monotonic,boot_id=self.boot)
        self.complete=b'event: response.completed\r\ndata: {"type":"response.completed","response":{"status":"completed","model":"gpt-6.1-sol"}}\r\n\r\n'
        self.transport.reply=fixtures.Reply(chunks=[self.complete])

    def records(self):return [json.loads(p.read_bytes()) for p in self.audit_root.iterdir()]

    def test_completed_split_at_every_byte_and_no_secrets(self):
        self.transport.reply=fixtures.Reply(chunks=[bytes([b]) for b in self.complete])
        self.assertEqual(b''.join(self.open().chunks()),self.complete)
        value=self.records()[0]
        self.assertEqual(value['execution'],self.ref)
        self.assertEqual(value['kind'],'response-completed')
        self.assertEqual(value['response_sha256'],hashlib.sha256(self.complete).hexdigest())
        self.assertEqual(value['response_bytes'],len(self.complete))
        raw=next(self.audit_root.iterdir()).read_text()
        for secret in (self.token,self.credentials.access_token,self.credentials.account_id,'Hello','response.completed'):
            self.assertNotIn(secret,raw)
        self.assertEqual(next(self.audit_root.iterdir()).stat().st_mode&0o777,0o600)

    def test_authenticated_rejection_and_first_wins_no_timestamp_renewal(self):
        with self.assertRaises(Denied):self.open({})
        self.now+=1
        with self.assertRaises(Denied):self.open({'model':'evil'})
        values=self.records();self.assertEqual(len(values),1)
        self.assertEqual(values[0]['checked_at'],1000)
        self.assertEqual(values[0]['request_sha256'],hashlib.sha256(b'{}').hexdigest())
        self.assertEqual(values[0]['kind'],'unapproved-denied')
        self.assertEqual(self.transport.calls,[])

    def test_unknown_capability_cannot_create_audit(self):
        with self.assertRaises(Denied):self.open({},headers={'authorization':'Bearer '+'z'*43})
        self.assertEqual(self.records(),[])

    def test_partial_failed_wrong_model_or_untyped_completion_not_proof(self):
        for event in ({'type':'response.created'}, {'type':'response.failed'},
            {'type':'response.completed'},
            {'type':'response.completed','response':{'status':'incomplete','model':'gpt-6.1-sol'}},
            {'type':'response.completed','response':{'status':'completed','model':'other'}}):
            with self.subTest(event=event):
                self.transport.reply=fixtures.Reply(chunks=[b'data: '+json.dumps(event).encode()+b'\n\n'])
                try:b''.join(self.open().chunks())
                except UpstreamFailure:pass
                self.assertEqual(self.records(),[])
        self.transport.reply=fixtures.Reply(chunks=[self.complete[:-1]])
        b''.join(self.open().chunks());self.assertEqual(self.records(),[])

    def test_audit_failure_prevents_completion_forwarding(self):
        self.audit_root.rmdir()
        with self.assertRaises(UpstreamFailure):b''.join(self.open().chunks())
        self.assertTrue(self.transport.reply.closed)
        self.assertEqual(self.gateway.active,set())

    def test_private_root_and_existing_symlink_fail_closed(self):
        self.audit_root.chmod(0o755)
        with self.assertRaises(ValueError):Audit(self.audit_root)
        self.audit_root.chmod(0o700)
        destination=self.audit_root/(self.ref['job_id']+'.unapproved-denied.json')
        destination.symlink_to(self.root/'not-an-audit')
        with self.assertRaises(UpstreamFailure):self.open({})
        self.assertFalse((self.root/'not-an-audit').exists())
        self.assertEqual(len(list(self.audit_root.iterdir())),1)

    def test_two_fixed_files_per_job_even_after_many_requests(self):
        for i in range(10):
            with self.assertRaises(Denied):self.open({})
            b''.join(self.open().chunks());self.now+=.1
        self.assertEqual(len(self.records()),2)
        self.assertTrue(all(v['checked_at']==1000 for v in self.records()))

    def test_stream_ceiling_and_invalid_json_fail_without_receipt(self):
        for chunks in ([b'data: bad\n\n'],[b'x'*64]):
            probe=CompletedStream(self.gateway.audit,{'execution':self.ref},self.clock,'a'*64,32)
            with self.assertRaises(ValueError):
                for chunk in chunks:probe.feed(chunk)
            self.assertEqual(self.records(),[])
