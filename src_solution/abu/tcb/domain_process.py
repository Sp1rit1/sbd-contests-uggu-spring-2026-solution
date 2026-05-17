"""Процессная граница для доменов безопасности АБУ."""

from __future__ import annotations

from multiprocessing import Process, Queue
from queue import Empty
from typing import Any


def _domain_loop(inbox: Queue, outbox: Queue) -> None:
    """Минимальный обработчик домена для проверяемой process-изоляции."""
    while True:
        request = inbox.get()
        if request == "stop":
            outbox.put({"status": "stopped"})
            return
        if not isinstance(request, dict):
            outbox.put({"status": "error", "reason": "bad request"})
            continue
        operation = request.get("operation")
        if operation == "ping":
            outbox.put({"status": "ok", "response": "pong"})
        else:
            outbox.put({"status": "error", "reason": "unknown operation"})


class DomainProcess:
    """Тонкая обёртка над multiprocessing.Process для домена."""

    def __init__(self) -> None:
        self.inbox: Queue = Queue()
        self.outbox: Queue = Queue()
        self.process = Process(
            target=_domain_loop,
            args=(self.inbox, self.outbox),
        )

    def start(self) -> None:
        """Запустить отдельный процесс домена."""
        self.process.start()

    def request(
        self,
        payload: dict[str, Any],
        timeout: float = 2.0,
    ) -> dict[str, Any]:
        """Отправить request и дождаться response."""
        self.inbox.put(payload)
        try:
            response = self.outbox.get(timeout=timeout)
        except Empty:
            return {"status": "error", "reason": "timeout"}
        return dict(response)

    def stop(self, timeout: float = 2.0) -> dict[str, Any]:
        """Остановить процесс домена."""
        self.inbox.put("stop")
        try:
            response = dict(self.outbox.get(timeout=timeout))
        except Empty:
            response = {"status": "error", "reason": "timeout"}
        self.process.join(timeout=timeout)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(timeout=timeout)
        return response
