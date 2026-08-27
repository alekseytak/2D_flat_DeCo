# Upstream review и план работы на 2026-08-27

## Upstream

Проверен `https://github.com/Anupam-Bh/ML_2D_flat_band` на commit `f9fabafebce8ea5e968a998188fa1cc1aba579a9`.
Это исходная научная кодовая база из шести модулей:

1. trained CNN;
2. подготовка 2DMatPedia;
3. prediction/visualization band segments;
4. compound flatness calculation;
5. sublattice extraction/vectorization;
6. clustering.

В upstream нет `TODO.md`, современного Python package или TDA/Betti backend. Главный большой артефакт `reduced_sublattice_structure.txt` присутствует в raw-архиве текущего проекта через исторические материалы, поэтому его повторное копирование не требуется.

## Что уже перенесено

В текущем форке уже присутствуют рабочие результаты исходных направлений: данные 2DMatPedia, flatness/NEMS, sublattice-related code, clustering/archive, unified CLI, FastAPI и TDA слой. Дополнительно текущий проект расширяет upstream за счёт TDA, API и контрактов.

## Что найдено при сегодняшней проверке

1. README и CLI ранее расходились по имени флага `--geometry-mode`; alias уже исправлен в `973228c`.
2. `2dm-578` имел коллизию между dataset-файлами; canonical 2dmatpedia source уже исправлен в `973228c`.
3. Chronon adapter ожидал старый dict API; исправлен в `973228c`.
4. Актуальный `run_full_pipeline()` возвращает **JSON object** с вложенным `tda_features`, а старый Phase B контракт описывает **JSON list** с плоскими полями `tdaSummary`, `betti_profile`, `betti_features`. Это документационная рассинхронизация, а не причина менять рабочий output без миграции.
5. Реальный запуск для canonical graphene `2dm-578` прошёл. Atomic topology пока не вычисляется: TDA получает `z_M` embedding.

## План на сегодня

### P1. Контрактная синхронизация

- Зафиксировать фактический current pipeline contract отдельно от исторического Phase B contract.
- Добавить автоматическую contract smoke-проверку required keys и типов.
- Не ломать legacy fixtures и не менять versioned output без решения о migration.

### P2. Подготовка прямой атомарной топологии

- Реализовать loader canonical 2dmatpedia atomic record.
- Добавить identity test для graphene `2dm-578`: `C`, `P6/mmm`, 191, два carbon sites.
- После этого реализовать periodic minimum-image metric и отдельный backend, не меняя embedding baseline.

### P3. Upstream traceability

- Сопоставить текущие flatness/sublattice data artifacts с шестью upstream-модулями.
- Зафиксировать provenance и известные расхождения данных, прежде чем расширять научные claims.

## Ограничения

- Upstream README не содержит воспроизводимой команды установки и запуска.
- Upstream опубликован как исследовательский набор скриптов, не как библиотека.
- Числа Betti текущего pipeline относятся к embedding-derived point cloud, а не автоматически к физической топологии кристалла.
- Push не выполняется в рамках этой задачи без отдельной команды пользователя.
