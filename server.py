import socket
import threading

HOST = "127.0.0.1"
PORT = 9000

clients = []
lock = threading.Lock()


def broadcast(message, sender=None):
    with lock:
        for conn in clients:
            if conn is not sender:
                try:
                    conn.sendall(message)
                except OSError:
                    pass


def handle_client(conn, addr):
    try:
        nick = conn.recv(1024).decode().strip()
        if not nick:
            conn.close()
            return

        with lock:
            clients.append(conn)

        broadcast(f"[{nick} joined the chat]".encode())
        conn.sendall(f"Welcome, {nick}!\n".encode())
        print(f"[+] {nick} connected from {addr}")

        while True:
            data = conn.recv(1024)
            if not data:
                break
            broadcast(f"{nick}: {data.decode()}".encode(), conn)
    except OSError:
        pass
    finally:
        with lock:
            if conn in clients:
                clients.remove(conn)
        conn.close()
        broadcast(f"[{nick} left the chat]".encode())
        print(f"[-] {nick} disconnected")


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"[*] Chat server listening on {HOST}:{PORT}")

    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()
