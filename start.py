import webbrowser
import socket
from threading import Timer

import uvicorn


def pick_port(start: int = 8000, end: int = 8100) -> int:
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("Nenhuma porta livre encontrada entre 8000 e 8100")


def open_browser(port: int) -> None:
    webbrowser.open(f"http://127.0.0.1:{port}")


if __name__ == "__main__":
    port = pick_port()
    Timer(1.2, open_browser, args=(port,)).start()
    uvicorn.run("main:app", host="127.0.0.1", port=port, reload=False)
