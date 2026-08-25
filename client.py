import socket
import sys
import threading

HOST = "127.0.0.1"
PORT = 9000

nick = input("Enter your name: ").strip()
if not nick:
    print("Name can't be empty.")
    sys.exit()

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))
client.sendall(nick.encode())


def receive():
    while True:
        try:
            msg = client.recv(4096).decode()
            if not msg:
                print("\n[*] Disconnected from server.")
                break
            print(msg)
        except OSError:
            print("\n[*] Disconnected from server.")
            break


threading.Thread(target=receive, daemon=True).start()

try:
    while True:
        msg = input()
        if not msg:
            break
        client.sendall(msg.encode())
except (KeyboardInterrupt, EOFError):
    pass
finally:
    client.close()
