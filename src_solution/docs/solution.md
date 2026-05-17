# Краткий отчёт src_solution

Основной отчёт находится в `docs/solution.md`. Этот файл дублирует расположение,
которое упомянуто в quickstart: код решения разделён на `abu/tcb` и `abu/other`,
тесты лежат в `src_solution/tests/**`, SBOM лежит в `src_solution/sbom/**`.

Команды проверки:

```bash
make tests-all
make evaluate-score
make prepare-cert-bundle-solution
make certify-abu-solution
```
