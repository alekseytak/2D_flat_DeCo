# materials_lab-atqec-integration.md

## Scope
Архитектурный мост между **materials_lab** (Phase C Quantum Bundle) и стеком **ATQEC / DeCogerenc / KEM / RAG-Lab**.

Документ **не содержит кода**. Только договорённости о том:
- какие поля Quantum Bundle участвуют,
- во что именно они маппятся на стороне ATQEC,
- как это влияет на `DeCogerencSignature`, `TemporalMetrics`, `TemporalTransitionMetrics`, и как bundle может быть вложен/сослан из `KEMContext`.

---

## 1) From Quantum Bundle to ATQEC Artifacts

### 1.1 Input Contract: `materials_lab.quantum-bundle.v0`
Ожидается, что Quantum Bundle JSON содержит (по контракту Phase C):
- `specVersion: materials_lab.quantum-bundle.v0`
- `bundleId`
- `sourceArtifacts`
- `temporalEnvelope` *(root-уровень поля в Phase C контракте; используется как тайм-оболочка контекста)*
- `quantumPayload`:
  - `DeCogerencSignature`
  - `TemporalTransitionMetrics`
  - `KEMContext`
- `debug` *(не контракт, только диагностика)*

---

### 1.2 Mapping → `RawQuantumBundle`
**`RawQuantumBundle`** в ATQEC рассматривается как “сырое” входное ядро для дальнейших вычислений/принятия решений во временном домене.

#### Что туда идёт из Quantum Bundle
С точки зрения маппинга, ATQEC должен включить в `RawQuantumBundle` следующие фрагменты:

1) `quantumPayload.DeCogerencSignature`
   - служит “декогеренц-якорем”: входные сигналы/псевдо-прокси для подписи декогеренции.

2) `quantumPayload.TemporalTransitionMetrics`
   - служит “временным якорем переходов”: минимальный набор временных прокси, необходимых ATQEC, чтобы оценивать/кандидатить переходы.

3) `quantumPayload.KEMContext`
   - служит “контекстным якорем”: домен/источники/признаки KPI-блоков и связанные метаданные, необходимые, чтобы ATQEC понимал *в каком контексте* интерпретировать signature/transition.

4) `sourceArtifacts`
   - используется как provenance (какие модули и сколько артефактов породили bundle).
   - на практике это может стать набором `IDs/refs` (например, ссылки на “tda artifacts”, “nems artifacts”, “flatness KPI artifacts”), но на Phase C уровне достаточно counts/specVersion для traceability.

#### IDs/refs рекомендация (без обязательности)
- `bundleId` должен попадать в поле/метаданные `RawQuantumBundle` как первичный ref.
- `sourceArtifacts.*.count` и `sourceArtifacts.*.specVersion` — как secondary refs.
- “debug.*” не должен маппиться в hard-refs (только по желанию как диагностические ссылки).

---

### 1.3 Mapping → `TemporalMetrics`
**`TemporalMetrics`** в ATQEC — это итоговые временные KPI/параметры, которые дальше управляют:
- временной сегментацией,
- выбором “state transition strategies”,
- интерпретацией temporal coherence.

#### Что формирует `TemporalMetrics` из quantum bundle
На Phase C stub-уровне минимальная прокси-логика выглядит так:

- `TemporalMetrics.coherenceProxy` (или аналогичное поле) берётся из:
  - `quantumPayload.TemporalTransitionMetrics.coherenceProxy`

Дополнительно (не обязателен hard-mapping):
- `temporalEnvelope` (если присутствует в контрактах Phase C) задаёт рамки применимости `TemporalMetrics`:
  - `startTime/endTime`
  - `temporalComplexityStub` как индикатор “насколько сложным/богатым является временное окно”.

---

### 1.4 Mapping → `TemporalTransitionMetrics`
**`TemporalTransitionMetrics`** в ATQEC должны отражать индикаторы того, *где и насколько вероятны переходы* (temporal transitions).

#### Как использовать flatness/topological индикаторы
На уровне Quantum Bundle (Phase C) ATQEC получает:

- `quantumPayload.TemporalTransitionMetrics.coherenceProxy`
  - как основной числовой сигнал “переходной применимости”.

Интерпретация “flatness + topologicalComplexityApprox”:
- в Phase C эти компоненты присутствуют как часть объяснимости в сигнатуре / метриках (например, `metricsStub` элементы).
- ATQEC использует их как:
  - индикаторы уверенности (confidence shaping),
  - маркеры того, что переход подкреплён “flatness-подобным” и “topologicalComplexity-подобным” сигналом,
  - *приоритеты* для chrono-hotspots (см. DeCogerencSignature и ниже).

Итого: численно ATQEC стартует с `coherenceProxy`, а интерпретационно усиливает решение через `flatness`/`topologicalComplexity` прокси из stub-интерпретации (через signature).

---

## 2) Interaction with DeCogerencSignature

### 2.1 Что именно влияет
`quantumPayload.DeCogerencSignature` — это “канонический” объект подписи декогеренции в Quantum Bundle.

В нём в Phase C присутствуют deterministic proxy поля, а также логическая “interpretability” связка со stub-метриками.

### 2.2 Как участвуют элементы `metricsStub`
В Quantum Bundle stub интерпретируемые элементы `metricsStub` участвуют в вычислении/интерпретации `DeCogerencSignature` концептуально так:

- `metricsStub.coherenceApprox`
  - интерпретируется как “coherence anchor”
  - влияет на то, насколько signature маркирует временную устойчивость/согласованность

- `metricsStub.topologicalComplexityApprox`
  - интерпретируется как “topological resilience / complexity proxy”
  - влияет на то, насколько signature допускает “устойчивые топологические состояния”

- `metricsStub.candidateChronoHotspots`
  - интерпретируется как “chrono-node candidates”
  - используется как разметка/маркер “где вероятны значимые temporal transitions”
  - downstream DeCogerenc может применять это для построения временной карты “узлов/событий”

### 2.3 Как DeCogerenc должен интерпретировать это сегодня
До появления полного физически-строгого TDA/quantum backend:

- DeCogerencSignature рассматривается как **schema-stable proxy carrier**.
- Поля `metricsStub` читаются как **объяснимые индикаторы**.
- Позже новые поля могут добавляться в `DeCogerencSignature`, но должны сохранять:
  - совместимость с текущим contract,
  - deterministic семантику прокси на уровне Phase C.

---

## 3) Interaction with KEMContext / KEMDecision

### 3.1 Как вложить/сослаться на bundle в `KEMContext`
`quantumPayload.KEMContext` уже существует внутри Quantum Bundle. Это и есть “встроенный транспорт” контекста для KEM-слоя.

ATQEC/KEM архитектурно может сделать так:
- либо **вложить** Quantum Bundle payload внутрь KEMContext (без изменения структуры KEMContext),
- либо создать **ссылку/ключ** на `bundleId` и хранить payload отдельно (но contract-wise это не обязательно уже сейчас).

### 3.2 Согласование с KEM 4.5 контекстами (концептуально)
`KEMContext` должен согласоваться с KEM 4.5 подходом:
- домен/контекст (domain)
- sourcesystem / provenance (источники)
- KPI блоки (в смысле “какие виды KPI уже вычислены”)
- связи с маршрутизацией:
  - G-AR-NS
  - HIL

На Phase C stub уровне:
- `KEMContext.notes` должен помечать payload как “Phase C stub payload” (guardrail).
- `sourceArtifacts` counts/specVersion помогают KEMDecision построить карту “какие под-оценки уже есть”.

### 3.3 Участие в `KEMVector` / `KEMDecision`
Минимальная интеграционная идея:
- `KEMDecision` использует `KEMContext` для:
  - выбора режимов интерпретации,
  - активации нужных веток решения,
  - связывания временных метрик (TemporalMetrics / TransitionMetrics) с подписью декогеренции.

`KEMVector` (если это векторная форма) может принимать:
- scalar proxy (например coherenceProxy / avgFlatness / avgNems — через signature/metrics),
- и провязку к домену/источнику через `KEMContext`.

---

## 4) Contract Stability Rules (важно для дальнейшего внедрения)
1) Не переименовывать keys внутри `quantumPayload`:
   - `DeCogerencSignature`
   - `TemporalTransitionMetrics`
   - `KEMContext`

2) `TemporalTransitionMetrics` должен сохранять как минимум:
   - `coherenceProxy` (или эквивалентный proxy scalar)

3) `DeCogerencSignature` должен оставаться deterministic payload-носителем:
   - допускается расширение полей
   - не допускается ломать schema стабильность

---

## 5) Summary (one-liner)
Quantum Bundle превращается в ATQEC артефакты так, что `DeCogerencSignature` задаёт декогеренц-якорь, `TemporalTransitionMetrics.coherenceProxy` питает TemporalTransition/TemporalMetrics, а `KEMContext` обеспечивает согласованный доменный контекст и provenance для KEMDecision.
