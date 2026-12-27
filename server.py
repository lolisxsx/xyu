#!/usr/bin/env python3
"""
TCP-сервер «Калькулятор» (Пара 3).
Запуск: python3 server.py
"""

import socket
import threading

from protocol import HOST, PORT, calculate, recv_msg, send_msg


def handle_client(conn: socket.socket, addr) -> None:
    print(f"[server] Подключился клиент {addr}")
    try:
        while True:
            req = recv_msg(conn)
            if req is None:
                print(f"[server] Клиент {addr} закрыл соединение (EOF)")
                break
            ans = calculate(req)
            print(f"[server] {addr} | '{req}' -> '{ans}'")
            send_msg(conn, ans)
    except (ConnectionResetError, BrokenPipeError, OSError) as exc:
        print(f"[server] Обрыв с {addr}: {exc}")
    finally:
        conn.close()


def main(host: str = HOST, port: int = PORT) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((host, port))
        srv.listen(5)
        print(f"[server] Слушаю {host}:{port} ... (Ctrl+C для остановки)")
        try:
            while True:
                conn, addr = srv.accept()
                threading.Thread(
                    target=handle_client, args=(conn, addr), daemon=True
                ).start()
        except KeyboardInterrupt:
            print("\n[server] Остановка сервера.")


if __name__ == "__main__":
    main()
