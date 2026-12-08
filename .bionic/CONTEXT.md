# Карта real_estate_investing

Сверено с файлами проекта 2026-11-14. Это указатель для поиска, а не копия кода.
Перед изменениями проверяй актуальные исходники и незакоммиченный diff.

## Стек и точки входа

- Django 6.0.4, Django REST Framework, PostgreSQL; зависимости — `requirements.txt`.
- React 19, TypeScript, Vite, React Router, TanStack Query, Zod — `frontend/package.json`.
- Настройки и маршруты Django — `real_estate_investing/settings.py`, `real_estate_investing/urls.py`.
- Реальный клиент — `frontend/src/`: `app/`, `pages/`, `features/`, `api/`, `shared/`.
- Выдача Vite HTML и перенаправление закладок `/app/` — в `react_frontend/`.
- `/api/v1/` — `api_v1/urls.py`, `views.py`, `serializers.py` и тематические `*_service.py`.
- Предметные Django apps: `property`, `location`, `bank`, `mortgage`, `trench_mortgage`, `customer`, `users`, `core`, `homepage`.
- Собранный интерфейс Vite — `static/react/`. Django admin использует встроенные шаблоны.

## Как собирать контекст задачи

Для страницы начни с её пути в `frontend/src/pages`, клиентского запроса и
соответствующего маршрута `api_v1/urls.py`. Затем прочитай только обработчик,
используемые сервисы/модели и ближайшие тесты. Для расчётов проверь
`mortgage/` или `trench_mortgage/` и контрольные сценарии `api_v1/test_calculation_parity.py`.
Для доступа к клиентским данным проверь серверный ownership filter и негативные тесты.

При изменении UI учитывай загрузку, пустой список, ошибки, клавиатуру и узкий экран.
При изменении API сохраняй формат ошибок, session authentication и CSRF.

## Скиллы по необходимости

- Python/Django/API/ORM: `.codex/skills/backend/SKILL.md`.
- React/TypeScript: `.codex/skills/frontend/SKILL.md`; React уже внедрён.
- Docker/запуск: `.codex/skills/infrastructure/SKILL.md`.
- Импорт/обработка данных: `.codex/skills/etl/SKILL.md`.
- Углублённое ревью производительности или безопасности: соответствующие
  `.codex/skills/performance-review/SKILL.md` и `.codex/skills/security-review/SKILL.md`.
Читай references выбранного скилла только когда они нужны для изменения.

## Проверки

Команды ниже обнаружены в проекте; при настройке Bionic тесты приложения не запускались.

- Backend, из корня, изолированная PostgreSQL через Docker:
  `./scripts/run-backend-tests.ps1 -TestPath api_v1/test_calculation_parity.py`.
  Подставляй существующий файл по задаче. Скрипт сам удаляет свой временный стенд.
- Локальные Django-проверки — через `.venv/Scripts/python.exe`, не через случайный глобальный Python.
- Frontend, из `frontend/`: `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`.
- Браузерные сценарии: `frontend/browser-tests/`; команда `npm run test:browser`
  требует подготовленного стенда. Полная изолированная приёмка —
  `scripts/run-react-browser-acceptance.ps1`; прочитай её требования перед запуском.
- Документация функций — `.documentation/user-manual.ru.md` и `.documentation/user-manual.en.md`.

Не выполняй миграции, импорт/экспорт рабочих данных и пересоздание Docker volumes
как способ «получить контекст». Обращение к рабочим сервисам не требуется для чтения исходников.
