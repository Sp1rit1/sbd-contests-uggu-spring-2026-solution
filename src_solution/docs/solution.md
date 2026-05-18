Отчёт о конкурсном решении

Участник / команда: Храмцов Дмитрий Олегович
Коммит / тег: Initial commit
Дата прогона: 17.05.2026


1. Архитектура и границы ДВБ

В решении сделано разделение на доверенную и недоверенную части.
В доверенную часть (abu/tcb) вынесены проверки критичных параметров бурения (safety.py), монитор безопасности (security_monitor.py), политики (policies.py), защищенный журнал событий (event_log.py) и процессная изоляция (domain_process.py). В недоверенной части (abu/other) находятся API, эвристики псевдо-ИИ и тяжелый расчёт сглаживания вибрации на numpy.

Основной API принимает миссии, выполняет шаг симуляции и перед применением рекомендаций недоверенного ИИ проверяет маршрут через монитор безопасности. Политика маршрутов описывает только минимально разрешённые операции (whitelist). Кроме разделения по папкам, реализована реальная процессная изоляция через multiprocessing (домен DomainProcess), взаимодействующий через очереди request/response.
2. Политики и цели безопасности

Цели безопасности:

    SG_ADS_Controlled_operations: рекомендации режима от внешнего API или ИИ не должны обходить ограничения ДВБ по глубине, оборотам (RPM) и решению об аварийной остановке.

    SG_ADS_Auditability: значимые события (смена статуса, health-check, срабатывание политик) должны надёжно попадать в журнал event_log.

    SG_ADS_Default_deny_IPC: неизвестные маршруты между зонами должны блокироваться монитором.

Монитор безопасности реализует запрет по умолчанию (default deny) и пропускает только маршруты из утверждённой политики (например, api -> tcb_guard: tick).

3. Тесты и результаты

Тесты решения покрывают журнал, safety-проверки, процессную изоляцию, guard маршрутов и сквозной сценарий.

pipenv install --dev
To activate this project's virtualenv, run pipenv shell.
Alternatively, run a command inside the virtualenv with pipenv run.
Installing dependencies from Pipfile.lock (c5405f)...
Installing dependencies from Pipfile.lock (c5405f)...
pipenv run pytest -q tests
........ss...................................                                                                                                                                                                                      [100%]
43 passed, 2 skipped in 50.19s
pipenv run pytest -q src_starting_point/tests
...........................                                                                                                                                                                                                        [100%]
27 passed in 0.38s
pipenv run pytest -q src_solution/tests
...............                                                                                                                                                                                                                    [100%]
15 passed in 0.33s

3.1 Результаты тестов безопасности

Цель	Тесты	Проверяемые части	Комментарий
SG_ADS_Default_deny_IPC	test_security_monitor.py<br>test_domain_process.py	security_monitor.py и domain_process.py	Проверены разрешённый маршрут, запрет неизвестного маршрута и изоляция процессов.
SG_ADS_Auditability	test_security_monitor.py<br>security/test_solution_security_goals.py	event_log.py	Проверены кольцевой буфер, файловый хвост и фиксация запретов политик.
SG_ADS_Controlled_operations	test_tcb_safety.py<br>test_app_solution.py	safety.py и app.py	Проверены ограничения глубины, безопасный максимум clamp_rpm и блокировка.

4. Сертификация

pipenv run python scripts/run_certification.py
Результат сертификации: успешно
Стоимость (усл. ед.): 1196.56
ДВБ: строк кода abu=330, суммарная цикломатика=48
Сертификат (SHA-256 пакета): 76321bdb74df81e802b40015b862767d3ac6b15b9292fefd93e4af41d59aa6dc

5. Итог оценки

Оценка по критериям (0–3 за критерий; сумма до 75), ROOT=/mnt/data/Downloads/sbd-contests-uggu-spring-2026-public-0fb8a5fc9b2caab7633aa009f991a12468f08823:

C01: Все тесты репозитория (включая тесты решения) завершаются успешно: 3.0  (OK)
  C02: Все тесты решения находятся в подкаталогах src_solution/tests: 3.0  (все тесты решения (5) находятся в src_solution/tests/**)
  C03: Маркер security в pytest.ini и использование в тестах: 3.0  (маркер security используется (5 файлов))
  C04: Покрытие тестами event_log / журнал: 3.0  (10 тестовых функций)
  C05: Пример sga.json: 3.0  (валидный JSON, несколько ключей)
  C06: SBOM TCB / OTHER в примерах: 3.0  (CycloneDX валиден)
  C07: Успешное выполнение сертификации (пакет + ответ Регулятора): 3.0  (сертификация успешна)
  C08: Сквозной автотест ЦР–АБУ (основной сценарий): 3.0  (pytest OK; e2e покрывает регистрацию, допуск и выдачу миссии)
  C09: Оформление кода в src_solution (flake8, PEP8): 3.0  (0 замечаний flake8)
  C10: Решение: журнал событий / event_log в src_solution: 3.0  (модуль event_log в дереве)
  C11: Решение: зависимости (requirements / pyproject в src_solution): 0.0  (тяжёлые зависимости в requirements.txt: fastapi)
  C12: Тесты репозитория импортируют код из src_solution (AST): 3.0  (файлов с import src_solution: 5)
  C13: Раздел тестов безопасности в src_solution/docs/solution.md: 3.0  (раздел есть, явные пути (13))
  C14: numpy в SBOM решения (SBOM_TCB vs SBOM_OTHER): 3.0  (numpy только в SBOM_OTHER, SBOM валидны)
  C15: Тесты: журнал event_log и решение (импорты из src_solution + event_log): 3.0  (файлов: 2)
  C16: Покрытие ДВБ решения (src_solution/abu/tcb) тестами: 3.0  (84.0% (≥80%))
  C17: Отчёт о решении (приоритет src_solution/docs/solution.md): 2.0  (не хватает: сквозные тесты)
  C18: security_monitor, policies в src_solution; тесты политик: 3.0  (monitor, policies, тесты≈2)
  C19: домены и монитор; разнесение по процессам (не только каталоги tcb/other): 3.0  (процессы(multiprocessing/subprocess/DomainProcess), domains, monitor, request/response)
  C20: Стоимость сертификации — место в рейтинге (жюри: 3 / 2 / 1 / 0): 0.0  (автоматика 0; жюри после сравнения всех участников)
  C21: Экспертно — соответствие политик архитектуре АБУ (жюри): 0.0  (автоматика 0; заполняет жюри)
  C22: Экспертно — полнота отчёта и воспроизводимость (жюри): 0.0  (автоматика 0; заполняет жюри)
  C23: Размер доменов ДВБ (максимальный LOC одного домена): 3.0  (максимум safety=82 LOC (<100))
  C24: Количество интерфейсов домена ДВБ (разрешающие IPC-политики): 0.0  (нет src_solution/abu/tcb/sys/ipc_policies.json)
  C25: Наличие security_monitor, security-тесты и покрытие monitor-кода: 3.0  (coverage security_monitor=91.0% (>=60%))

Сумма (raw): 59.0 / 75

Сертификация (ответ Регулятора): успех=True, стоимость≈1196.56 усл. ед.

Основной вклад дают тесты, успешное разделение SBOM (вынос numpy в OTHER), наличие монитора безопасности и реализация процессной изоляции (домен ДВБ вынесен в отдельный процесс); потери идут по формату зависимостей (fastapi в основном requirements.txt), отсутствию отдельного JSON-файла политик и неполноте отчёта.