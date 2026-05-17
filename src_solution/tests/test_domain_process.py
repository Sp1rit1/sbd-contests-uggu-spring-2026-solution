"""Тест process-изоляции домена."""

from __future__ import annotations

from src_solution.abu.tcb.domain_process import DomainProcess


def test_domain_process_ping_and_unknown_operation() -> None:
    """Домен обрабатывает request/response в отдельном процессе."""
    domain = DomainProcess()
    domain.start()
    try:
        assert domain.request({"operation": "ping"}) == {
            "status": "ok",
            "response": "pong",
        }
        assert domain.request({"operation": "bad"})["status"] == "error"
    finally:
        assert domain.stop()["status"] == "stopped"
