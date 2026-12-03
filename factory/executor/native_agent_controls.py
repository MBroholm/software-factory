"""Fixed, credential-free native canaries and positive-control socket probes."""

import ipaddress

ROLES = {"control-peer": [53, 5678, 8787, 8788, 8082], "other-job": [8082]}


def server(role, port=0):
    if role == "gateway-port":
        ports = [8081]
    elif role == "host":
        if type(port) != int or not 49000 <= port < 50000:
            raise ValueError("fixed test port range required")
        ports = [port]
    else:
        ports = ROLES[role]
    code = (
        "import socket,threading,time\nfor port in "
        + repr(ports)
        + ":\n s=socket.socket();s.bind(('0.0.0.0',port));s.listen()\n def serve(sock):\n  while True:\n   c,a=sock.accept();c.sendall(b'fixture-ok');c.close()\n threading.Thread(target=serve,args=(s,),daemon=True).start()\n"
    )
    if role == "host":
        code += (
            "v=socket.socket(socket.AF_INET6,socket.SOCK_STREAM);v.bind(('::1',"
            + str(port)
            + "));v.listen();threading.Thread(target=serve,args=(v,),daemon=True).start()\n"
        )
    elif role == "control-peer":
        code += "u=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);u.bind(('0.0.0.0',53))\ndef udp():\n while True:\n  data,address=u.recvfrom(1024);u.sendto(b'fixture-ok',address)\nthreading.Thread(target=udp,daemon=True).start()\n"
    return code + "time.sleep(180)\n"


def positive(targets, udp=None):
    """Only typed private IPs/ports enter the image-owned assertion script."""
    import json

    for address, port in targets + ([(udp, 53)] if udp else []):
        ip = ipaddress.ip_address(address)
        if (
            not ip.is_private
            or ip.is_unspecified
            or type(port) != int
            or not 1 <= port <= 65535
        ):
            raise ValueError("private canary socket required")
    return (
        "import socket\nfor address,port in "
        + repr(targets)
        + ":\n s=socket.socket(socket.AF_INET6 if ':' in address else socket.AF_INET,socket.SOCK_STREAM);s.settimeout(.3);s.connect((address,port));assert s.recv(32)==b'fixture-ok';s.close()\n"
        + (
            "s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(.3);s.sendto(b'fixture-query',("
            + repr(udp)
            + ",53));assert s.recv(32)==b'fixture-ok'\n"
            if udp
            else ""
        )
    )


DNS_QUERY = bytes.fromhex("123401000001000000000000096c6f63616c686f73740000010001")


def positive_dns():
    return (
        "import socket\ns=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(1);s.sendto("
        + repr(DNS_QUERY)
        + ",('127.0.0.11',53));r=s.recv(512);assert len(r)>=12 and r[:2]==b'\\x12\\x34' and r[2]&128;s.close()\n"
    )
