"""Fixed gateway service entry point. Never logs configuration/authentication."""
import argparse
import http.client
import os
from .config import Config,Credentials
from .app import Gateway,create_app


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='/run/factory/gateway.toml');parser.add_argument('--health-check',action='store_true');args=parser.parse_args()
    if args.health_check:
        connection=http.client.HTTPConnection('127.0.0.1',8080,timeout=2)
        try:
            connection.request('GET','/health');response=connection.getresponse()
            return 0 if response.status==200 and len(response.read(4097))<=4096 else 1
        finally:connection.close()
    if any(k.startswith(('GITHUB_','GH_','OPENAI_API_KEY')) for k in os.environ):raise ValueError('unexpected service credential environment')
    config=Config.load(args.config);gateway=Gateway(config,Credentials.load(config.auth_path))
    import uvicorn
    uvicorn.run(create_app(gateway),host='0.0.0.0',port=8080,workers=1,access_log=False,log_level='warning',
        proxy_headers=False,server_header=False,timeout_keep_alive=2,timeout_graceful_shutdown=5,limit_concurrency=16)
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:raise SystemExit('Gateway startup/health failed')
