import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "127.0.0.1"
PORT = 9000


def flush(sock, timeout=0.5):
    """Read everything pending, then return the concatenated string."""
    chunks = []
    sock.settimeout(timeout)
    while True:
        try:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk.decode(errors="replace"))
        except (TimeoutError, OSError):
            break
    return "".join(chunks)


class ChatServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "server.py")],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.time() + 3
        while time.time() < deadline:
            if cls.proc.poll() is not None:
                raise RuntimeError("server exited early")
            try:
                with socket.create_connection((HOST, PORT), timeout=0.3):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            cls.proc.kill()
            raise RuntimeError("server didn't start in time")

    @classmethod
    def tearDownClass(cls):
        cls.proc.kill()
        cls.proc.wait()

    def connect(self, nick):
        sock = socket.create_connection((HOST, PORT), timeout=2)
        sock.settimeout(2)
        sock.sendall(nick.encode())
        time.sleep(0.2)
        flush(sock)  # consume join + welcome
        return sock

    def test_broadcast_reaches_other_client(self):
        a = self.connect("Alice")
        b = self.connect("Bob")
        flush(a)  # consume Bob's join notification

        a.sendall(b"hi Bob")
        time.sleep(0.2)
        self.assertIn("Alice: hi Bob", flush(b))
        a.close()
        b.close()

    def test_no_self_echo(self):
        a = self.connect("Alice")
        b = self.connect("Bob")
        flush(a)

        a.sendall(b"hello")
        time.sleep(0.2)
        flush(b)  # consume broadcast
        self.assertEqual(flush(a).strip(), "")
        a.close()
        b.close()

    def test_join_leave_notifications(self):
        a = self.connect("Alice")
        b = self.connect("Bob")
        self.assertIn("Bob joined", flush(a))

        a.close()
        time.sleep(0.2)
        self.assertIn("Alice left", flush(b))
        b.close()

    def test_connection_refused(self):
        probe = socket.socket()
        probe.bind((HOST, 0))
        port = probe.getsockname()[1]
        probe.close()
        with self.assertRaises(ConnectionRefusedError):
            socket.create_connection((HOST, port), timeout=4)

    def test_invalid_port(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with self.assertRaises(OverflowError):
                sock.bind((HOST, 70000))
        finally:
            sock.close()


if __name__ == "__main__":
    unittest.main()
