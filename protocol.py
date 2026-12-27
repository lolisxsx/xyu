"""
Общий модуль протокола и безопасного вычисления выражений
для TCP клиент-сервер «Калькулятор» (Пара 3).

Формат сообщения:
    [4 байта: длина тела (uint32, big-endian)] + [тело в UTF-8]
"""

import ast
import operator
import socket
import struct

HOST = "127.0.0.1"
PORT = 9000
HEADER_FMT = "!I"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
MAX_MSG_SIZE = 1024 * 1024  # 1 МБ


def send_all(sock: socket.socket, data: bytes) -> None:
    """Надёжная отправка всех байт (с обработкой частичной записи и EINTR)."""
    view = memoryview(data)
    sent_total = 0
    while sent_total < len(data):
        try:
            n = sock.send(view[sent_total:])
            if n == 0:
                raise ConnectionResetError("Соединение разорвано при отправке")
            sent_total += n
        except InterruptedError:
            continue  # EINTR


def recv_exact(sock: socket.socket, n_bytes: int) -> bytes:
    """Читает ровно n_bytes байт из потока или возвращает b'' при чистом EOF."""
    chunks = []
    received = 0
    while received < n_bytes:
        try:
            chunk = sock.recv(n_bytes - received)
        except InterruptedError:
            continue  # EINTR
        if not chunk:
            if received == 0:
                return b""  # чистый EOF до начала нового сообщения
            raise ConnectionResetError("Соединение оборвалось посреди сообщения")
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks)


def send_msg(sock: socket.socket, text: str) -> None:
    """Кодирует строку в UTF-8, добавляет 4-байтный префикс длины и отправляет."""
    body = text.encode("utf-8")
    header = struct.pack(HEADER_FMT, len(body))
    send_all(sock, header + body)


def recv_msg(sock: socket.socket) -> str | None:
    """Читает одно сообщение по префиксу длины. Возвращает None при EOF."""
    header = recv_exact(sock, HEADER_SIZE)
    if not header:
        return None
    (length,) = struct.unpack(HEADER_FMT, header)
    if length > MAX_MSG_SIZE:
        raise ValueError(f"Слишком большое сообщение: {length} байт")
    body = recv_exact(sock, length)
    if not body and length > 0:
        raise ConnectionResetError("Пустое тело при ненулевой длине")
    return body.decode("utf-8")


ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in ALLOWED_OPS:
        return ALLOWED_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in ALLOWED_OPS:
        return ALLOWED_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("Недопустимая операция или синтаксис")


def calculate(expr: str) -> str:
    """Безопасно вычисляет арифметическое выражение без eval()."""
    expr = expr.strip()
    if not expr:
        return "ERROR: пустое выражение"
    try:
        tree = ast.parse(expr, mode="eval")
        result = _eval_node(tree)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return f"OK: {result}"
    except ZeroDivisionError:
        return "ERROR: деление на ноль"
    except Exception as exc:
        return f"ERROR: {exc}"
