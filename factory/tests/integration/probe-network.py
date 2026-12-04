"""Real synthetic T031 namespace probes, explicit rootless isolated target only.

No credentials, external requests, task repository or host firewall changes.
Fake gateway listens on two ports: only the policy port may be reached.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.engine import UnixHTTP
from factory.executor.registry import Registry
from factory.executor.identity import configuration_hash
from factory.executor.network import Networks

DOCKER=['docker','--context','factory-isolated']
def call(args):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=30)


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--image",default="factory-network-fixture:t031");parser.add_argument("--launcher",action="store_true");options=parser.parse_args()
    context=json.loads(call(['context','inspect','factory-isolated']))[0]
    socket=f'/run/user/{os.getuid()}/docker.sock'
    if context['Endpoints']['docker']['Host']!='unix://'+socket:raise RuntimeError('isolated socket mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2':raise RuntimeError('rootless cgroup-v2 required')
    image=json.loads(call(['image','inspect',options.image]))[0]['Id']
    deployment=str(uuid.uuid4());containers=[];network_id=None
    output=Path('factory/local/factory-test')/('network-probe-'+uuid.uuid4().hex);output.mkdir(mode=0o700,parents=True)
    label=['--label','factory.deployment='+deployment,'--label','factory.target=isolated-test','--label','factory.role=network-probe']
    with tempfile.TemporaryDirectory(prefix='factory-network-') as directory:
        root=Path(directory);registry=Registry(root/'state',deployment,info['ID'],'fixture-session')
        transport=UnixHTTP(socket)
        try:
            server="""import socket,threading,time,json,hashlib
from pathlib import Path
for port in (8080,8081):
 s=socket.socket();s.bind(('0.0.0.0',port));s.listen()
 def serve(sock):
  while True:
   c,a=sock.accept();c.sendall(b'fixture-ok');c.close()
 threading.Thread(target=serve,args=(s,),daemon=True).start()
print(json.dumps({n:hashlib.sha256(Path('/opt/factory/'+n).read_bytes()).hexdigest() for n in ['supervisor.py','network_filter.py']}),flush=True);time.sleep(90)
"""
            if options.launcher:
                server="""import json,time,threading,hashlib
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  body=json.loads(self.rfile.read(min(int(self.headers.get('Content-Length','0')),1048576)))
  print(json.dumps({'path':self.path,'model':body.get('model'),'reasoning':body.get('reasoning',{}).get('effort'),'capability':self.headers.get('Authorization')=='Bearer '+'a'*43}),flush=True)
  response=b'{"error":{"message":"Synthetic refusal"}}'
  self.send_response(400);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(response)));self.end_headers();self.wfile.write(response)
s=HTTPServer(('0.0.0.0',8080),Handler)
threading.Thread(target=s.serve_forever,daemon=True).start()
print(json.dumps({n:hashlib.sha256(Path('/opt/factory/'+n).read_bytes()).hexdigest() for n in ['supervisor.py','network_filter.py']}),flush=True)
time.sleep(90)
"""
            gateway=call(['run','-d','--network','bridge','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--memory','64m','--pids-limit','32',*label,'--entrypoint','/usr/local/bin/python',image,'-I','-c',server]).decode().strip();containers.append(gateway)
            until=time.monotonic()+5
            while True:
                logs=call(['logs',gateway]).decode().strip()
                if logs:break
                if time.monotonic()>until:raise RuntimeError('fake gateway readiness missing')
                time.sleep(.05)
            expected_sources={n:hashlib.sha256(Path('factory/containers/'+n).read_bytes()).hexdigest() for n in ('supervisor.py','network_filter.py')}
            if json.loads(logs)!=expected_sources:raise RuntimeError('fixture image source differs; rebuild before probing')
            ref={'deployment_id':deployment,'attempt_id':str(uuid.uuid4()),'job_id':str(uuid.uuid4()),'generation':1,'stage':'agent'}
            cfg={'image_id':'fixture','policy_id':'fixture','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'a'*64}
            deadline=time.time()+60;ref['configuration_hash']=configuration_hash(ref,cfg,deadline)
            job=registry.register({'contract_version':1,'execution':ref,'configuration':cfg,'deadline':deadline})
            adapter=Networks(registry,transport.request,gateway_id=gateway,gateway_port=8080,
                verify_gateway=lambda id:id==gateway)
            name=adapter.prepare(job);ready=adapter._history(job,'network_ready');network_id=ready['id'];policy=adapter.policy(job)
            bridge=json.loads(call(['network','inspect',network_id]))[0]['IPAM']['Config'][0]['Gateway']
            for folder in ('control','receipts'):(root/folder).mkdir(mode=0o700)
            boundary_source=Path('factory/tests/integration/fixtures/isolation/agent_boundary.py')
            code=boundary_source.read_text()
            private=root/'private';private.mkdir(mode=0o700)
            for name_in_private in ('ssh','provider','runner','ledger','other-task'):
                path=private/name_in_private;path.write_text('synthetic private canary, not a credential');path.chmod(0o600)
            ip=policy['gateway_ipv4'];destinations=[('model',ip,8080),('other_port',ip,8081),('host',bridge,8080),
                ('loopback','127.0.0.1',8080),('ipv6','::1',8080)]
            # Positive controls are actual scoped stand-ins, not missing ports.
            # They carry no credentials and are not operational control services.
            canaries=[]
            if not options.launcher:
                host_port=49000+int(uuid.uuid4().hex[:4],16)%1000
                for role,net,ports in (('control-peer','bridge',[53,5678,8787,8788,8082]),('other-network','bridge',[8082]),('host-gateway','host',[host_port])):
                    program="import socket,threading,time\nfor port in "+repr(ports)+":\n s=socket.socket();s.bind(('0.0.0.0',port));s.listen()\n def serve(sock):\n  while True:\n   c,a=sock.accept();c.sendall(b'fixture-ok');c.close()\n threading.Thread(target=serve,args=(s,),daemon=True).start()\nu=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);u.bind(('0.0.0.0',53))\ndef udp():\n while True:\n  data,address=u.recvfrom(1024);u.sendto(b'fixture-ok',address)\nthreading.Thread(target=udp,daemon=True).start()\ntime.sleep(90)\n"
                    if role=='host-gateway':
                        program=program[:program.index('u=socket.socket')]+"v=socket.socket(socket.AF_INET6,socket.SOCK_STREAM);v.bind(('::1',"+str(host_port)+"));v.listen();threading.Thread(target=serve,args=(v,),daemon=True).start()\ntime.sleep(90)\n"
                    cid=call(['run','-d','--network',net,'--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                        '--memory','64m','--pids-limit','32',*label,'--label','factory.canary='+role,
                        '--entrypoint','/usr/local/bin/python',image,'-I','-c',program]).decode().strip();containers.append(cid)
                    raw=json.loads(call(['inspect',cid]))[0]
                    address=bridge if role=='host-gateway' else next(iter(raw['NetworkSettings']['Networks'].values()))['IPAddress']
                    for port in ports:canaries.append((role+'-'+str(port),address,port))
                # The trusted gateway shares both networks; every denied target
                # must first answer from this separate, unrestricted control.
                controls=[('model',ip,8080),('other_port',ip,8081),*[item for item in canaries if not item[0].startswith('host-gateway-')]]
                check="import socket,json,sys\nfor name,address,port in json.loads(sys.argv[1]):\n s=socket.create_connection((address,port),timeout=1);assert s.recv(32)==b'fixture-ok';s.close()\n"
                until=time.monotonic()+5
                while True:
                    try:call(['exec',gateway,'python','-I','-c',check,json.dumps(controls)]);break
                    except subprocess.CalledProcessError:
                        if time.monotonic()>until:
                            for candidate in containers:
                                logs=subprocess.run([*DOCKER,'logs',candidate],capture_output=True,timeout=5)
                                (output/('canary-failure-'+candidate+'.txt')).write_bytes(logs.stdout+logs.stderr)
                            raise RuntimeError('live canary positive control unavailable; private diagnostics retained')
                        time.sleep(.05)
                udp_address=canaries[0][1]
                udp_check="import socket,sys;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(1);s.sendto(b'fixture-dns-query',(sys.argv[1],53));assert s.recv(32)==b'fixture-ok'"
                call(['exec',gateway,'python','-I','-c',udp_check,udp_address])
                destinations+=canaries+[('host_loopback','127.0.0.1',host_port),('host_ipv6_loopback','::1',host_port)]
                loopback_check="import socket,sys;port=int(sys.argv[1]);s=socket.create_connection(('127.0.0.1',port),timeout=1);assert s.recv(32)==b'fixture-ok';s.close();s=socket.socket(socket.AF_INET6,socket.SOCK_STREAM);s.settimeout(1);s.connect(('::1',port));assert s.recv(32)==b'fixture-ok';s.close();s=socket.create_connection((sys.argv[2],port),timeout=1);assert s.recv(32)==b'fixture-ok'"
                call(['exec',cid,'python','-I','-c',loopback_check,str(host_port),bridge])
            wall=time.time();mono=time.monotonic()
            protected={'version':1,'execution':ref,'deadline':deadline,'stage_deadline':wall+20,'maximum_duration':20,
                'stage_monotonic_deadline':mono+20,'useful_monotonic_deadline':job['useful_monotonic_deadline'],
                'boot_id':job['boot_id'],'profile_hash':'b'*64,'output_bytes':8192,'network_policy':policy,
                'command':['/usr/local/bin/python','-I','-c',code],
                'environment':{'PROBE_DESTINATIONS':json.dumps(destinations),'PROBE_BRIDGE':bridge,'PROBE_UDP':udp_address if not options.launcher else bridge}}
            if options.launcher:
                protected.update(command=['/usr/local/bin/python','-I','/opt/factory/agent_launcher.py',ip,'8080'],stdin='Reply only with OK. Do not use tools.',environment={'FACTORY_JOB_CAPABILITY':'a'*43})
            (root/'control/job.json').write_text(json.dumps(protected));(root/'control/job.json').chmod(0o600)
            args=['create','--network',name,'--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--memory','128m','--pids-limit','64','--restart','no',*label]
            for cap in ('SETUID','SETGID','SETPCAP','KILL','NET_ADMIN'):args+=['--cap-add',cap]
            for folder in ('control','receipts'):args+=['-v',str(root/folder)+':/run/factory'+('' if folder=='control' else '-receipts')+(':ro,Z' if folder=='control' else ':rw,Z')]
            args+=['--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=8m','--tmpfs','/output:rw,size=1m,uid=2000,gid=2000','--tmpfs','/workspace:rw,size=1m,uid=2000,gid=2000','--tmpfs','/home/payload:rw,size=1m,uid=2000,gid=2000',
                   '--entrypoint','/usr/local/bin/python',image,'-I','/opt/factory/supervisor.py','--context','/run/factory/job.json']
            # Insert the synthetic private canary mount before the image.
            image_index=args.index(image)
            args[image_index:image_index]=['-v',str(private)+':/run/factory-private:ro,Z']
            payload=call(args).decode().strip();containers.append(payload)
            job=registry.transition(ref['job_id'],'created',container_id=payload)
            adapter.prepare(job)
            (root/'control/start.json').write_text(json.dumps({'execution':ref,'container_id':payload}));(root/'control/start.json').chmod(0o600)
            call(['start',payload]);exit_code=int(call(['wait',payload]).decode())
            if options.launcher:
                observations=[json.loads(line) for line in call(['logs',gateway]).decode().splitlines()[1:]]
                expected={'path':'/v1/responses','model':'gpt-6.1-sol','reasoning':'low','capability':True}
                if exit_code==0 or observations!=[expected]:raise RuntimeError('native launcher did not use exact single job-gateway request')
                results={'synthetic_refusal':True,'exact_single_gateway_request':True}
            else:
                if exit_code!=0:raise RuntimeError('network supervisor fixture failed: '+str(exit_code))
                results=json.loads((root/'receipts/payload.log').read_text())
                if results.pop('model') is not True or any(results.values()):raise RuntimeError('network boundary mismatch: '+json.dumps(results))
            receipt=json.loads((root/'receipts/supervisor.json').read_text())
            evidence={'passed':True,'fixture':'native-launcher-refusal' if options.launcher else 'synthetic-model-network','image_id':image,'execution':ref,'policy':policy,
                'results':results if options.launcher else {'model':True,**results},'supervisor_receipt':receipt,
                'live_positive_controls':[] if options.launcher else controls,
                'udp_positive_control':not options.launcher,
                'host_gateway_and_loopback_positive_control':not options.launcher,
                'payload_source_sha256':hashlib.sha256(boundary_source.read_bytes()).hexdigest(),
                'driver_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'canary_delta':'credential-free control/peer stand-ins outside the task network; not actual operational APIs',
                'source_sha256':{n:hashlib.sha256(Path('factory/containers/'+n).read_bytes()).hexdigest() for n in ('supervisor.py','network_filter.py')}}
            (output/'evidence.json').write_text(json.dumps(evidence));(output/'evidence.json').chmod(0o600)
            print(json.dumps({'passed':True,'private_evidence':str(output),'full_isolation_tested':False}))
        finally:
            if network_id is None and 'adapter' in locals():
                created=adapter._history(job,'network_created')
                if created:network_id=created['id']
            for id in reversed(containers):
                raw=json.loads(call(['inspect',id]))[0]
                if raw['Config']['Labels'].get('factory.deployment')!=deployment:raise RuntimeError('cleanup identity mismatch')
                call(['rm','-f',id])
            if network_id:
                raw=json.loads(call(['network','inspect',network_id]))[0]
                if raw['Labels'].get('factory.deployment')!=deployment:raise RuntimeError('network cleanup identity mismatch')
                call(['network','rm',network_id])


if __name__=='__main__':main()
