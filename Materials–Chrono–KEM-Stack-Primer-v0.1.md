# Materials–Chrono–KEM Stack Primer v0.1

## Overview
Это стек для агентной онбординговой работы на стыке **materials_lab** (TDA/flatness/quantum-bundle) и уровней **KEM/QEM + ATQEC + DeCogerenc**, с подключением **HIL / AR / EEG-like** сигнального контура (через G‑AR‑NS и KEM HIL archetypes).

Его цель — дать воспроизводимую “архитектурную ось”: материалы → топология (TDA/Betti) → flatness KPI → quantum bundle → Temporal/Quantum интерпретации → KEM/ATQEC решения, при сохранении этической архитектурности (через DeCogerencSignature и ∇ε-ориентиры).

Этот документ нужен агентам, которые подключаются к **CLI** и хотят понимать, какие именно артефакты идут между фазами A/B/C и дальше по стеку.

---

## 1. Карта стека (Fork и мой стек)

**Materials Lab Layer (materials_lab)**
- **TDA**: persistent homology / Betti профили (run_tda_backend + Betti summary)
- **NEMS**: детерминированный scoring (placeholder в Phase A; контрактно стабилен)
- **flatness-KPI**: proxy-оценка flatness (inspired by Wang et al.)
- **quantum bundle**: единый контракт `materials_lab.quantum-bundle.v0`

**ATQEC / Temporal Layer**
- **ATQEC 2.0** артефакты и слои (Quantum filters, QFI plateaus)
- **TemporalTransitionMetrics**: метрики вероятности/силы переходов во “временном” контуре
- **DeCogerencSignature**: подпись декогеренции как канонический carrier

**KEM / QEM Layer**
- **KEM Core**: `KEMContext`, `VerbPolicy`, `KEMDecision`, `KEMVector`
- **QEM Temporal Evidence Engine**: превращение “evidence-провизий” в вектор/решение

**HIL / AR Layer**
- **G‑AR‑NS** (graphene AR glasses) и KEM HIL archetypes
- “cognitive envelope” как интерфейс между сигналом и KEMContext

**RAG / DeCogerenc Lab**
- локальная платформа: retrieval + хроно/TPMS-интерпретации
- роли: CSC, TPMS‑bioresonator, quantum module (как агенто-оркестрационная инфраструктура)

### Словесные схемы передачи артефактов
1) **Materials → Quantum Bundle → ATQEC → KEM → Registry**
- Materials Lab создаёт `flatness-KPI`, `TDA summaries`, `NEMS`.
- Затем собирает `quantumPayload` и `temporalEnvelope` в `materials_lab.quantum-bundle.v0`.
- ATQEC читает temporal/quantum части и связывает их с TemporalTransitionMetrics.
- KEM использует KEMContext/решения для формирования политики действия.

2) **Signal side (G‑AR‑NS/EEG-like) ↔ Decision side (KEM/QEM)**
- HIL контур предоставляет сигналовые признаки.
- KEMContext связывает их с “материальными прокси” из quantum bundle.

---

## 2. CLI фазы и артефакты

### 2.1 Phase A — Skeleton
Коротко: **`lab run-tda`** запускается как placeholder TDA. Выход — ранние JSON-структуры (первичная контрактность без реального persistent homology).

Важно: Phase A сейчас используется как **исторический baseline** для интерфейсов и валидации JSON-форматов.

### 2.2 Phase B — TDA backend и NEMS
Ключевой интерфейс:
- `run_tda_backend(points, max_radius, max_dimension, backend)`
- `--tda-backend {placeholder,ripser}` (в будущем)

Контракт JSON: **`materials_lab.tda.v0`**
- `specVersion`
- `tda_backend`
- `tdaSummary`:
  - `betti0`, `betti1`, `betti2`
  - `pointsCount`
  - `maxRadius`, `maxDimension`
- `persistencePairs`
- `betti_profile`
- `betti_features`

Пример (синтетический, “realistic shape”):
```json
{
  "specVersion": "materials_lab.tda.v0",
  "tda_backend": "placeholder",
  "tdaSummary": {
    "maxRadius": 1.0,
    "maxDimension": 2,
    "pointsCount": 64,
    "betti0": 1,
    "betti1": 0,
    "betti2": 0
  },
  "persistencePairs": [{"dim": 0, "birth": 0.0, "death": 0.3}],
  "betti_profile": {"0": [1, 0], "1": [0, 0]},
  "betti_features": {"beta1_occupancy": 0.0, "beta1_peakiness": 0.0}
}
```
### 2.3 Phase C — flatness-KPI и quantum bundle

> **Note:** Phase C flatness KPI is currently a stub (hash-based deterministic approximation).
> It is NOT a physically exact Stotal computation and should NOT be used for
> scientific conclusions or production evaluation.

Поток CLI:
1) `lab load-2d-structures` (подготовка структуры/карточки)
2) `lab compute-flatness-kpi` (flatness proxy)
3) `lab export-quantum-bundle` (сборка `quantumPayload`)

Контракт: **`materials_lab.flatness-kpi.v0`**
- `structureId`
- `bandwidthApprox`
- `dosPeakApprox`
- `flatnessScoreApprox`
- `kagomeFlag`
- `notes` (physics-inspired approximate; no full DFT)

Контракт: **`materials_lab.quantum-bundle.v0`**
- `bundleId`
- `sourceNemsId` *(или отдельные refs в `sourceArtifacts` — Phase C stub)*
- `structures[]`
- `temporalEnvelope` (временная оболочка)
- `metricsStub` (прокси для интерпретации)
- `quantumPayload`:
  - `DeCogerencSignature`
  - `TemporalTransitionMetrics`
  - `KEMContext`

---

## 3. TDA и persistent homology

### 3.1 Vietoris–Rips (VR) фильтрация
Берём точки \(\{x_i\}\) в метрике \(d(\cdot,\cdot)\). Для каждого радиуса \(\varepsilon\) строим
**VR-complex** \(VR(\varepsilon)\): симплекс включён, если все его вершины попарно в пределах \(\varepsilon\).

### 3.2 Persistent homology и баркоды
Для каждого \(k\) рассматривается гомология \(H_k\big(VR(\varepsilon)\big)\). При изменении \(\varepsilon\) классы “рождаются” и “умирают”, давая persistence diagram / barcodes.

### 3.3 Betti числа
Размерность гомологии:
\[
\beta_k = \dim H_k(K)
\]
где \(K\) — комплекс.

В materials_lab:
- `betti_profile` и `betti_features` являются контрактными summary-объектами;
- стабильные “holes” (в особенности \(k=1\)) интерпретируются как устойчивые структуры в смысловом окне (stable holes heuristic).

---

## 4. 2D flat-band материалы и flatness score

### 4.1 Что такое flat band
**Flat band** — узкая дисперсия (малый энергетический разброс) и обычно усиленная DOS (density of states) в соответствующей области. Это делает flatness центральным кандидатом для discovery.

### 4.2 Flatness score (inspired by Wang et al.)
В концептуальной схеме выделяются:
- \(S_{bandwidth}\): из ширины/разброса полосы (bandwidth-driven)
- \(S_{DOS}\): из пика DOS
- \(S_{total}\): комбинирование

Пример функциональной формы для \(S_{bandwidth}\) (как proxy-идея):
\[
S_{bandwidth} =
\begin{cases}
1, & \Delta E \le 0\\
\cos\left(\frac{\pi}{2}\frac{\Delta E}{E_{max}}\right), & 0 < \Delta E < E_{max}\\
0, & \Delta E \ge E_{max}
\end{cases}
\]

### 4.3 Что важно про наш flatnessScoreApprox
`flatnessScoreApprox` в Phase C — **approximate proxy**:
- вдохновлён подходом Wang et al.,
- но **не является** полноценным DFT/полным расчётом.

Архитектурный смысл: flatnessScoreApprox даёт *детерминированный* scalar якорь для хроно/quantum bundle wiring.

---

## 5. Хроно-модели, микротрубочки и топология

### 5.1 Hairy ball theorem и поля на сферах
Ключевая идея: на сфере \(S^2\) невозможно определить непрерывное **глобально ненулевое тангенциальное** поле. Следовательно, если \(v\) — непрерывное тангенциальное поле, то существуют точки, где \(v=0\).

Коротко формально:
- Если \(v\) тангенциально и непрерывно на \(S^2\), то противоречие теореме приводит к существованию нулей.
- Эти нули интерпретируются как **дефекты** (cowlicks): структурные “must-be” точки.

### 5.2 Active nematics, микротрубулы и chrono-сценарии
Связка к chrono-сценариям (на уровне модели, не утверждений):
- Active nematics и микротрубулы демонстрируют динамику с дефектами и перестройками поля.
- В хроно-моделях дефекты естественно превращаются в **chrono-узлы / transition points**: точки, где система переходит между режимами.
- Далее, при интеграции с ATQEC/DeCogerenc, эти узлы получают смысл как “событийные центры”, вокруг которых строится интерпретация temporal coherence.

---

## 6. KEM, QEM, ATQEC и DeCogerenc

### 6.1 KEM (KEM Core)
- **KEM Core** реализует принятие решений через:
  - `KEMContext`: контекст домена + KPI/provenance
  - `VerbPolicy`: политика действий (как interpretability/intent)
  - `KEMDecision`: результат выбора/цепочки действий
  - `KEMVector`: векторизация доказательств/сигналов

Также в KEM играют роли:
- `UEI` (unit/evidence interface concept)
- Policy Matrix (шаблон соответствий evidence → решение)

### 6.2 QEM (Temporal Evidence Engine)
- **QEM** отвечает за превращение “temporal evidence” в релевантное представление для KEM.
- `QEMContext` — мостевой контур: как временные метрики и evidence связываются с KEM.

### 6.3 ATQEC (Quantum filters + TemporalTransitionMetrics)
- **ATQEC** применяет quantum filters и использует QFI plateau структуры.
- Входом для temporal логики выступает `TemporalTransitionMetrics`.
- В Phase C они поступают из `quantumPayload.TemporalTransitionMetrics` (proxy-уровень).

### 6.4 DeCogerenc (этический якорь)
- DeCogerenc в архитектуре использует связку:
  - \(\alpha\) как символическое (контекстное) количество,
  - \(\nabla\varepsilon\) как этический градиент гармонии (guardrail концептуально).
- Главный carrier: `DeCogerencSignature`.
- Отсюда дальше строятся interpretability-цепочки в CSC / TPMS‑bioresonator / RAG Lab.

### Где quantum bundle входит в стек
Quantum bundle (Phase C) попадает в этот стек через:
- **ATQEC → TemporalTransitionMetrics** (coherence proxy и переходные индикаторы),
- **DeCogerenc → DeCogerencSignature** (сигнатурный carrier),
- **KEMContext** (контекст домена и provenance для KEMDecision).

---

## 7. Human Interface Layer и AR нейро-стек

### 7.1 HIL (KEM Human Interface Layer)
HIL в KEM описывается через archetypes (примеры типов интерфейса):
- `frontalband`
- `overearplusfrontal`
- `smartglassesclipon`

Архитектурный смысл: HIL фиксирует, как сигнал (EEG-like / EMG / EDA) превращается в evidence и как KEMContext привязывается к конкретному устройству/режиму.

### 7.2 G‑AR‑NS (graphene AR glasses)
G‑AR‑NS концептуально включает:
- graphene electrodes (источник сигналов)
- AFE (analog-front-end)
- digital filtering
- ML-компоненты (если применяются)
- Cognitive Envelope как слой привязки сигналов к когнитивным/контекстным меткам
- `KEMContext` как точка стыка, куда evidence “садится” для KEM/QEM

### Роль materials_lab как “materials side”
- materials_lab даёт топологические/flatness прокси и quantum bundle артефакты.
- G‑AR‑NS даёт signal side evidence.
- KEM/ATQEC связывает эти стороны, превращая “материальные прокси” в интерпретацию temporal/transition logic.

---

## 8. Как агент работает с CLI

### Команды, доступные агенту
- `lab run-tda`
- `lab compute-nems`
- `lab export-json`
- Phase C:
  - `lab load-2d-structures`
  - `lab compute-flatness-kpi`
  - `lab export-quantum-bundle`

### Какие JSON-артефакты ожидать
- `materials_lab.tda.v0`: TDA summary + betti профили/features
- `materials_lab.flatness-kpi.v0`: scalar flatnessScoreApprox и провенанс
- `materials_lab.quantum-bundle.v0`: quantumPayload (DeCogerencSignature, TemporalTransitionMetrics, KEMContext) + envelope + metricsStub

### Как понимать фазу артефакта
- Phase A: placeholder shape contracts (исторический baseline)
- Phase B: реальные/или максимально приближённые TDA backend contracts (когда включите backend)
- Phase C: flatness KPI и quantum bundle wiring — proxy-уровень с контрактной стабильностью

### Smoke-скрипты
- `run_smoke_phase_b.py`
- `run_smoke_phase_c.py`

Запускать:
- после изменений контрактов/парсинга/экспортёров,
- после включения реального TDA backend.

---

## 9. Ограничения и открытые вопросы
- **Нет** claim о доказанности сознания: стек — это моделирование и контрактная инженерия.
- `flatnessScoreApprox` и stub поля (`metricsStub` в quantum bundle, proxy coherence) — *на текущем этапе* являются интерпретационными прокси.
- Планируется:
  - более глубокая TDA аналитика (реальные persistent homology backends и стабильный output contract),
  - реальные 2D datasets с корректным embedding pipeline,
  - более строгие и воспроизводимые тесты контрактов и метрик.

---

## Quick “Agent Checklist”
1) Всегда валидируй `specVersion` в JSON.
2) Проверяй обязательные nested keys (`tdaSummary`, `betti_profile`, `quantumPayload.*`).
3) На Phase C используй smoke scripts как минимальный acceptance.
4) Считай `flatnessScoreApprox` и `coherenceProxy` evidence-подобными прокси, а не окончательными physics выводами.

