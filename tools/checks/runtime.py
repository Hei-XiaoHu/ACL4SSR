"""离线回归与真实规则集检查共用的 SOCKS、端口和内核日志工具。"""
import ipaddress
import queue
import re
import socket
import struct
import subprocess
import threading
import time
from collections import deque


def recv_exact(sock: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise RuntimeError("SOCKS 连接提前关闭")
        data += chunk
    return data


def address(host: str, port: int) -> bytes:
    try:
        ip = ipaddress.ip_address(host)
        return bytes([1 if ip.version == 4 else 4]) + ip.packed + struct.pack("!H", port)
    except ValueError:
        encoded = host.encode("idna")
        return b"\x03" + bytes([len(encoded)]) + encoded + struct.pack("!H", port)


def socks_reply(sock: socket.socket) -> tuple[str, int]:
    version, status, _, kind = recv_exact(sock, 4)
    if version != 5 or status != 0:
        raise RuntimeError(f"SOCKS 响应异常: version={version}, status={status}")
    if kind == 1:
        host = socket.inet_ntoa(recv_exact(sock, 4))
    elif kind == 3:
        host = recv_exact(sock, recv_exact(sock, 1)[0]).decode()
    else:
        host = socket.inet_ntop(socket.AF_INET6, recv_exact(sock, 16))
    return host, struct.unpack("!H", recv_exact(sock, 2))[0]


def from_port(line: str, port: int) -> bool:
    """日志来源端口匹配：有进程规则时 mihomo 会在端口后附加（进程名, uid）。"""
    return re.search(rf":{port}(\([^)]*\))? -->", line) is not None


def warmup(socks_port: int, await_line, timeout: float = 60) -> None:
    """监听建立后规则与策略组仍在初始化，期间到达的连接会被静默丢弃且不留日志。
    反复发探测连接，直到日志出现它的匹配记录，之后的测试才可靠。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.create_connection(("127.0.0.1", socks_port), timeout=3) as c:
            c.settimeout(3)
            c.sendall(b"\x05\x01\x00")
            recv_exact(c, 2)
            c.sendall(b"\x05\x01\x00" + address("warmup.audit.invalid", 443) + b"GET / HTTP/1.0\r\n\r\n")
            src = c.getsockname()[1]
            try:
                await_line(lambda line: from_port(line, src) and "warmup.audit.invalid:443" in line, timeout=3)
                return
            except RuntimeError:
                continue
    raise RuntimeError("mihomo 迟迟未就绪")


def free_port(kind=socket.SOCK_STREAM) -> int:
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def log_reader(proc):
    """后台持续读取内核日志，返回等待匹配行的函数。超时只显示最近的有效日志。"""
    lines = queue.Queue()
    recent = deque(maxlen=25)

    def read():
        for line in proc.stdout:
            lines.put(line.rstrip())

    def wait(predicate, timeout=10, retry=None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                line = lines.get(timeout=min(0.5, max(0.01, deadline - time.monotonic())))
            except queue.Empty:
                if proc.poll() is not None:
                    break
                if retry is not None:
                    retry()
                continue
            if "Start initial provider" not in line:
                recent.append(line)
            if predicate(line):
                return line
        raise RuntimeError("等待分流日志超时\n" + "\n".join(recent))

    threading.Thread(target=read, daemon=True).start()
    return wait


def stop_mihomo(proc):
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    proc.stdout.close()
