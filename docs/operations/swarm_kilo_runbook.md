# Рой и маршрутизация моделей: verified runbook

**Обновлено:** 2026-08-18
**Проект:** `2D_flat_DeCo`

## Короткий ответ

Рой работает в двух слоях:

1. `worker/kem_lazy_swarm.py` — локальный координатор. Он выбирает глагол по ключевым словам, проверяет Redis-кэш и только затем запускает дочерний `jcode run`.
2. Исполнитель штатного пути — Kilo Gateway через профиль `kilo-free`, с free-моделями. Эскалация отдельно идёт через основной `claude-n-codex` профиль.

Это не четыре постоянно живых процесса. Это lazy swarm: агент поднимается только под конкретную задачу.

## Что проверено и сработало

- `~/.config/jcode/kilo-free.env` существует, права файла `600`.
- В env используется `KILO_API_KEY`. Значение нигде не записывается в документацию.
- Явная загрузка env перед `jcode run` обязательна для дочернего shell-процесса:

  ```bash
  set -a
  . ~/.config/jcode/kilo-free.env
  set +a
  jcode run --provider-profile kilo-free \
    --model cohere/north-mini-code:free \
    --tool-profile none --json 'Ответь ровно KILO_SMOKE_OK'
  ```

- Реальный smoke вернул `KILO_SMOKE_OK`, `provider=openrouter`, `model=cohere/north-mini-code:free`. Это означает Kilo Gateway route, а не прямое использование OpenRouter API key.
- `kem_lazy_swarm.py demo` проверяет четыре однозначных маршрута и отправляет размытую задачу координатору.
- В lazy swarm env-файл загружается автоматически до дочернего `jcode` процесса.
- Kilo free модели штатного пути:
  - `cohere/north-mini-code:free` — routine;
  - `nvidia/nemotron-3-super-120b-a12b:free` — analysis.
- Повторные задачи сначала проверяются кэшем. При cache hit агент не поднимается.
- Порог эскалации: confidence ниже `0.9`, этический edge case или два сбоя.

## Что не сработало и почему

- Запуск `jcode run --provider-profile kilo-free` без source env завершился ошибкой `KILO_API_KEY not found in environment`. Причина: профиль хранит ссылку на env, но shell-процесс не получил переменную автоматически. Исправление: `kem_lazy_swarm.py` вызывает `_load_local_env()`; для ручного smoke нужно source env, как показано выше.
- Free-model review через swarm API был запущен на `cohere`, `nemotron` и `kilo-auto/free`, но provider endpoint `claude-n-codex.com:8443` вернул ошибку до ответа. Эти ревью не считаются evidence.
- Прямой OpenRouter fallback не включается автоматически. Он требует отдельного `OPENROUTER_API_KEY`; это намеренная защита лимита и не тот же ключ, что `KILO_API_KEY`.
- Buzz relay swarm setup остаётся частично готовым, если Docker/relay не запущены. Для текущих задач используется lazy `jcode` swarm без обязательного Buzz relay.

## Правила, чтобы не повторять ошибки

1. Никогда не печатать ключи и не вставлять их в markdown, shell history, prompts или commit.
2. Для Kilo использовать только `~/.config/jcode/kilo-free.env` и профиль `kilo-free`.
3. Перед ручным `jcode run` явно загрузить env в текущий shell. В коде lazy swarm env загружается сам.
4. Не путать `KILO_API_KEY` с `OPENROUTER_API_KEY`: разные credentials, разные намерения и разные лимиты.
5. Не использовать `OPENROUTER_API_KEY` как неявный fallback. Только явный `free_fallback()` и только после решения координатора.
6. Free worker output считать недоверенным. Принимать только после механической проверки тестами, API smoke и проверки координатором.
7. Не называть provider=`openrouter` в результате Kilo smoke прямым OpenRouter вызовом: Kilo Gateway может возвращать OpenRouter как внутренний transport.
8. Не хранить реальные `BUZZ_PRIVATE_KEY` или API key в `BUZZ_SWARM_INTEGRATION.md`. Использовать локальный secret store/env.
9. Обычную задачу сначала направлять в кэш и free worker. Платную эскалацию оставлять только для confidence/edge cases.

## Текущая матрица ответственности

| Слой | Делает | Не должен делать |
|---|---|---|
| Router | выбирает глагол по hints | принимать научное решение |
| Free worker | извлекает/проверяет/исследует в своей узкой роли | обходить confidence gate |
| KEM Core | синтезирует и решает | делегировать полномочие глаголу |
| Acceptance tests | подтверждают observable contract | принимать ответ модели на веру |
| Registry/docs | фиксируют verified facts | хранить секреты |

## Как проверять после изменений

```bash
cd ~/2D_flat_DeCo
python3 ~/worker/kem_lazy_swarm.py demo
backend/.venv/bin/python -m pytest -q backend/tests
```

Для реального Kilo smoke использовать команду выше с `source` env. Если provider endpoint недоступен, не переключаться молча на платный маршрут. Зафиксировать blocker и проверить локальные/public acceptance paths отдельно.
