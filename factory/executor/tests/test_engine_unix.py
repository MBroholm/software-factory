"""Actual local Unix HTTP transport, synthetic server only; no Docker effects."""
import http.server
import json
import os
from pathlib import Path
import socketserver
import sys
import tempfile
import threading
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.engine import UnixHTTP,EngineFailure


class UnixTransportContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'engine.sock'
        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version='HTTP/1.1'
            def log_message(self,*args):pass
            def do_GET(self):
                self.server.calls.append((self.command,self.path,None))
                body=b'{"ok":true}';status=200
                if self.path.endswith('/oversize'):body=b'x'*1024
                if self.path.endswith('/duplicate'):body=b'{"key":1,"key":2}'
                if self.path.endswith('/slow'):time.sleep(.2)
                if self.path.endswith('/redirect'):status=307
                try:
                    self.send_response(status)
                    if status==307:self.send_header('Location','http://forbidden.invalid/')
                    self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass
            def do_POST(self):
                body=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
                self.server.calls.append((self.command,self.path,body))
                self.send_response(204);self.send_header('Content-Length','0');self.end_headers()
            def do_DELETE(self):
                self.server.calls.append((self.command,self.path,None))
                self.send_response(204);self.send_header('Content-Length','0');self.end_headers()
        class Server(socketserver.UnixStreamServer):
            def handle_error(self,*args):pass
        self.server=Server(str(self.path),Handler);self.server.calls=[];self.path.chmod(0o600)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.01},daemon=True);self.thread.start()
        def cleanup():
            self.server.shutdown();self.server.server_close();self.thread.join(timeout=1)
        self.addCleanup(cleanup)
        self.client=UnixHTTP(self.path)

    def test_content_length_completion_and_empty_ack_do_not_read_closed_socket(self):
        self.assertEqual(self.client.request('GET','/version'),(200,{'ok':True}))
        self.assertEqual(self.client.request('GET','/info'),(200,{'ok':True}))
        self.assertEqual(self.client.request('POST','/containers/fixture/start',{}),(204,None))
        self.assertEqual([c[1] for c in self.server.calls],['/version','/v1.57/info','/v1.57/containers/fixture/start'])

    def test_exact_container_delete_is_bodyless_and_cannot_request_force(self):
        path = '/containers/' + 'a'*64
        self.assertEqual(self.client.request('DELETE',path),(204,None))
        self.assertEqual(self.server.calls,[('DELETE','/v1.57'+path,None)])
        for route,body in ((path+'?force=true',None),(path,{'force':True}),('/containers/name',None)):
            with self.assertRaises(ValueError):self.client.request('DELETE',route,body)
        self.assertEqual(len(self.server.calls),1)

    def test_response_size_duplicate_keys_and_total_deadline_fail_closed(self):
        small=UnixHTTP(self.path,max_response=64)
        for path in ('/oversize','/duplicate'):
            with self.assertRaises(EngineFailure):small.request('GET',path)
        start=time.monotonic()
        with self.assertRaises(EngineFailure):self.client.request('GET','/slow',timeout=.05)
        self.assertLess(time.monotonic()-start,.2)

    def test_redirect_is_returned_without_following_and_routes_are_internal(self):
        status,_=self.client.request('GET','/redirect');self.assertEqual(status,307)
        self.assertEqual(len(self.server.calls),1)
        for method,path in [('DELETE','/containers/a'),('GET','https://evil.invalid/'),('GET','//evil.invalid/'),('GET','/info\r\nHost: bad')]:
            with self.assertRaises(ValueError):self.client.request(method,path)
        self.assertEqual(len(self.server.calls),1)

    def test_regular_file_and_symlink_cannot_select_an_engine_socket(self):
        file=Path(self.tmp.name)/'regular';file.write_text('not a socket')
        with self.assertRaises(ValueError):UnixHTTP(file)
        link=Path(self.tmp.name)/'linked';link.symlink_to(self.path)
        with self.assertRaises(ValueError):UnixHTTP(link)
        self.path.unlink();self.path.symlink_to(file)
        with self.assertRaises(EngineFailure):self.client.request('GET','/info')


if __name__=='__main__':unittest.main()
