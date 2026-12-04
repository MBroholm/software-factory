"""Bounded fake-upstream CLI probe; never loads provider credentials.

Run with Python 3.12+. Emits only allowlisted transport observations, never the
CLI transcript or request body. The HTTP fixture deliberately refuses inference.
"""
import json
import argparse
import http.client
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='One real ChatGPT model request; credential stays in gateway process')
    args = parser.parse_args()
    codex = shutil.which('codex')
    if not codex:
        raise SystemExit('Codex CLI not found')
    capability = 'synthetic-job-capability-not-a-provider-secret'
    observations = []
    upstream_status = []
    tokens = None
    if args.live:
        auth = json.loads((Path.home()/'.codex/auth.json').read_text())
        if auth.get('auth_mode') != 'chatgpt':
            raise SystemExit('Existing ChatGPT file authentication required')
        tokens = auth.get('tokens') or {}
        if not tokens.get('access_token') or not tokens.get('account_id'):
            raise SystemExit('Existing ChatGPT access token and account identity required')
    deadline = time.monotonic() + 25

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if observations or self.path != '/v1/responses':
                self.send_error(403)
                return
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 1024 * 1024:
                self.send_error(413)
                return
            body = json.loads(self.rfile.read(length))
            observations.append({
                'path': self.path,
                'model': body.get('model'),
                'reasoning_effort': body.get('reasoning', {}).get('effort'),
                'job_capability_auth': self.headers.get('Authorization') == 'Bearer ' + capability,
                'request_fields': sorted(body),
                'tool_shapes': [{'type':t.get('type'),'name':t.get('name'),'fields':sorted(t)} for t in body.get('tools',[])],
            })
            if args.live:
                if (not observations[-1]['job_capability_auth'] or
                    body.get('model') != 'gpt-6.1-sol' or
                    body.get('reasoning', {}).get('effort') != 'low' or
                    any(t.get('type') not in ('function', 'custom', 'namespace') for t in body.get('tools', []))):
                    self.send_error(403)
                    return
                body['store'] = False
                # A trusted fixed upstream; no caller headers, redirects or proxy env.
                connection = http.client.HTTPSConnection('chatgpt.com', timeout=max(1, deadline-time.monotonic()))
                try:
                    connection.request('POST', '/backend-api/codex/responses',
                        json.dumps(body).encode(), {
                            'Authorization': 'Bearer ' + tokens['access_token'],
                            'ChatGPT-Account-Id': tokens['account_id'],
                            'Content-Type': 'application/json',
                            'Accept': 'text/event-stream',
                            'User-Agent': 'codex_cli_rs/0.172.0',
                            'originator': 'codex_cli_rs',
                        })
                    upstream = connection.getresponse()
                    upstream_status.append(upstream.status)
                    chunks, size = [], 0
                    while True:
                        remaining = deadline-time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError('probe deadline')
                        if connection.sock:
                            connection.sock.settimeout(remaining)
                        chunk = upstream.read1(65536)
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > 2*1024*1024:
                            raise ValueError('probe output cap')
                        chunks.append(chunk)
                    response = b''.join(chunks)
                    self.send_response(upstream.status if upstream.status == 200 else 502)
                    self.send_header('Content-Type', 'text/event-stream' if upstream.status == 200 else 'application/json')
                    if upstream.status != 200:
                        response = b'{"error":{"message":"Trusted gateway upstream refused probe"}}'
                    self.send_header('Content-Length', str(len(response)))
                    self.end_headers()
                    self.wfile.write(response)
                except Exception:
                    self.send_error(502, 'Bounded upstream probe failed')
                finally:
                    connection.close()
                return
            response = b'{"error":{"message":"Synthetic gateway probe: inference intentionally refused"}}'
            self.send_response(400)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    with tempfile.TemporaryDirectory(prefix='factory-codex-gateway-') as folder:
        root = Path(folder)
        os.chmod(root, 0o700)
        home = root / 'home'
        home.mkdir(mode=0o700)
        workspace = root / 'task'
        workspace.mkdir(mode=0o700)
        server = HTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        env = {
            'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
            'HOME': str(home),
            'CODEX_HOME': str(home),
            'FACTORY_JOB_CAPABILITY': capability,
            'LANG': 'C.UTF-8',
        }
        argv = [codex, '--no-daemon', 'exec', '--ignore-user-config', '--ignore-rules',
                '--ephemeral', '--skip-git-repo-check', '--sandbox', 'read-only',
                '--model', 'gpt-6.1-sol', '--cd', str(workspace)]
        overrides = {
            'model_provider': 'factory-probe',
            'model_reasoning_effort': 'low',
            'web_search': 'disabled',
            'model_providers.factory-probe.name': 'Synthetic factory gateway',
            'model_providers.factory-probe.base_url': f'http://127.0.0.1:{server.server_port}/v1',
            'model_providers.factory-probe.wire_api': 'responses',
            'model_providers.factory-probe.requires_openai_auth': False,
            'model_providers.factory-probe.env_key': 'FACTORY_JOB_CAPABILITY',
            'model_providers.factory-probe.request_max_retries': 0,
            'model_providers.factory-probe.stream_max_retries': 0,
        }
        for key, value in overrides.items():
            argv.extend(['-c', key + '=' + json.dumps(value)])
        argv.append('Reply only with OK. Do not use tools.')
        try:
            process = subprocess.Popen(argv, env=env, cwd=workspace,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                transcript, _ = process.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
                raise SystemExit('Synthetic CLI probe exceeded its 30-second deadline')
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        expected = any(
            item['path'] == '/v1/responses' and item['model'] == 'gpt-6.1-sol'
            and item['reasoning_effort'] == 'low' and item['job_capability_auth']
            for item in observations
        )
        print(json.dumps({
            'probe': 'live-trusted-gateway' if args.live else 'synthetic-no-provider-credentials',
            'cli_exit': process.returncode,
            'observations': observations,
            'request_contract_passed': expected,
            'live_model_tested': args.live,
            'upstream_http_status': upstream_status,
            'live_completion_passed': args.live and process.returncode == 0 and upstream_status == [200],
        }))
        if not expected:
            # Classify without exposing the private transcript.
            print(json.dumps({'configuration_error': b'error loading configuration' in transcript.lower(),
                              'authentication_error': b'login' in transcript.lower()}))
            raise SystemExit(1)
        if args.live and (process.returncode != 0 or upstream_status != [200]):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
