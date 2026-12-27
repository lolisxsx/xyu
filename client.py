#!/usr/bin/env python3
"""
TCP-клиент «Калькулятор» (Пара 3).
Запуск: python3 client.py
"""

import errno
import socket

from protocol import HOST, PORT, recv_msg, send_msg


def main(host: str = HOST, port: int = PORT) -> None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(5.0)
            sock.connect((host, port))
            print(f"[client] Подключено к {host}:{port}.")
            print("Введите выражение (например: 12+30*2) или 'exit' для выхода.")
            while True:
                try:
                    expr = input("> ").strip()
                except EOFError:
                    break
                if not expr or expr.lower() in {"exit", "quit"}:
                    break
                send_msg(sock, expr)
                resp = recv_msg(sock)
                if resp is None:
                    print("[client] Сервер закрыл соединение (пустой ответ).")
                    break
                print(resp)
    except ConnectionRefusedError:
        print(f"[client] Ошибка (ECONNREFUSED): сервер на {host}:{port} не запущен или порт закрыт.")
    except socket.timeout:
        print("[client] Ошибка (ETIMEDOUT): превышено время ожидания ответа.")
    except OSError as exc:
        if exc.errno == errno.ECONNREFUSED:
            print(f"[client] Ошибка (ECONNREFUSED): порт {port} закрыт.")
        else:
            print(f"[client] Сетевая ошибка: {exc}")


if __name__ == "__main__":
    main()
