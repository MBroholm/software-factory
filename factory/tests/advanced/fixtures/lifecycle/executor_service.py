"""Private fixed-profile executor for the approved isolated task fixture only."""
import uvicorn
from pathlib import Path
from factory.executor.runtime import Runtime,load_config

runtime=Runtime(load_config('/run/factory/executor.json'),admission=lambda:not Path('/run/factory/recover-existing').exists())
class Server(uvicorn.Server):
    def handle_exit(self,sig,frame):
        runtime.config['admission_enabled']=False
        return super().handle_exit(sig,frame)
try:
    runtime.jobs.reconcile_all()
    Server(uvicorn.Config(runtime.app,host='0.0.0.0',port=8788,workers=1,access_log=False,
        log_level='warning',proxy_headers=False,server_header=False,timeout_graceful_shutdown=2)).run()
finally:
    try:runtime.shutdown()
    finally:runtime.close()
