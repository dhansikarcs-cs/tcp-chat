# TCP Chat — a real-time chat room over raw TCP

A multi-client chat server and client built with Python's standard library. Open multiple terminals, pick a name, and talk to each other in real time — no frameworks, no web, just raw TCP sockets and threads.

## Why I Built It

The echo server taught me sockets and TCP. The natural next question: how do you make a server *relay one message to everyone*? That's the jump from "two programs talking" to "a real networked system." The answers turned out to be **broadcasting**, **thread safety (locks)**, and a **threaded client** that can type and listen at the same time.

## How It Works

1. The server loops on `accept()`. Every new client gets its own thread.
2. On connect, the client sends a name. The server announces `[nick joined]` to everyone.
3. When a client sends a message, the server broadcasts it to every *other* client — the sender never sees their own message echoed back.
4. When a client disconnects, the server announces `[nick left]` and cleans up.

The critical insight: the broadcast function sends to many sockets while holding a **lock**, so two threads can't stomp on the same list at once.

## Architecture

```mermaid
sequenceDiagram
    participant A as Alice
    participant S as Server (threaded)
    participant B as Bob

    S->>S: accept() loop, one thread per client
    A->>S: connect() + send("Alice")
    S->>S: thread for Alice → append to clients list
    B->>S: connect() + send("Bob")
    S->>S: thread for Bob → append to clients list
    S-->>A: "[Bob joined the chat]"
    S-->>B: "Welcome, Bob!"
    A->>S: sendall("hello everyone!")
    S-->>B: "Alice: hello everyone!"
    Note over S: broadcast holds lock while sending to each client
    B->>S: sendall("hey Alice!")
    S-->>A: "Bob: hey Alice!"
    A->>S: close()
    S->>S: remove Alice, broadcast leave
    S-->>B: "[Alice left the chat]"
```

## Features

- Many clients at the same time (one thread per client).
- Broadcast: a message from one client reaches every other client.
- No self-echo: you never see your own messages bounced back.
- Join/leave announcements.
- Thread-safe client list via `threading.Lock`.
- Threaded client: listens for incoming messages while you type.
- Zero dependencies — Python standard library only.

## Tech Stack

- Python 3.11 (`socket`, `threading`)
- `unittest` for tests
- `git` / GitHub

## Installation

No packages needed. Requires Python 3.8+.

```powershell
# nothing to install
```

## Usage

**Terminal 1 — start the server:**
```powershell
python server.py
```

**Terminal 2 — join as Alice:**
```powershell
python client.py
# Enter your name: Alice
# > hello!
```

**Terminal 3 — join as Bob:**
```powershell
python client.py
# Enter your name: Bob
# > hey Alice!
```

Press Enter on an empty line in the client to quit.

## Example

```
# server
[*] Chat server listening on 127.0.0.1:9000
[+] Alice connected from ('127.0.0.1', 54321)
[+] Bob connected from ('127.0.0.1', 54322)

# Alice's terminal
Enter your name: Alice
[Bob joined the chat]
hello everyone!
Bob: hey Alice!
[Alice left the chat]

# Bob's terminal
Enter your name: Bob
Welcome, Bob!
Alice: hello everyone!
hey Alice!
[Alice left the chat]
```

## Project Structure

```
tcp-chat/
├── server.py          # threaded chat server: accept loop, broadcast, lock
├── client.py          # threaded client: sends in main thread, receives in background
├── docs/
│   └── OBSERVATIONS.md
├── tests/
│   └── test_chat.py   # end-to-end tests (5 cases)
├── .gitignore
├── LICENSE
└── README.md
```

## Testing

```powershell
python -m unittest discover -s tests -v
```

Latest run: **5 tests, 5 passed.** The tests use raw sockets to verify:

- a broadcast reaches the other client
- no self-echo (sender doesn't see their own message)
- join and leave notifications arrive
- connection refused when nothing is listening
- port numbers above 65535 are rejected

## Results / Observations

Everything below was observed against the real system:

| What we tried | What happened |
|---|---|
| Alice sends a message | Bob sees `Alice: hello` — broadcast works. Alice sees nothing. |
| Alice disconnects | Bob sees `[Alice left the chat]` — cleanup works. |
| Two threads write to the clients list simultaneously | Without a lock, the list can be corrupted mid-iteration. The lock prevents this. |
| Forgetting `.encode()` on the broadcast message | `sendall` raises `TypeError` (string, not bytes) — not caught by `except OSError` — thread crashes silently and server announces `[nick left]`. Classic Python 3 bug. |

Full detail: [docs/OBSERVATIONS.md](docs/OBSERVATIONS.md).

## Limitations

- **`recv(1024)` can split or merge messages** — there's no framing protocol. A single `recv` might return half a message or two messages glued together. Fine for short chat, not fine for production.
- **Thread per client** doesn't scale to thousands of clients — an event loop (`select` / `asyncio`) is the production answer.
- **No encryption** — messages travel as plaintext TCP.
- **No authentication** — anyone who can reach the port can join.
- **Single server process** — no persistence, no history, no reconnection handling.

## Future Work

- Add message framing (length-prefix or newline delimiter).
- Add a timestamp to each message.
- Persist chat history to a file.
- Replace threads with `select` / `asyncio`.
- Add a simple `/nick` command to change your name mid-session.
- Encrypt with TLS (`ssl` module).

## License

MIT — see [LICENSE](LICENSE).
