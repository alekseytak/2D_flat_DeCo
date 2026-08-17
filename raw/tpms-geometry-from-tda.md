# tpms-geometry-from-tda.md

## Goal (bridge without overloading Phase D)
Используем уже готовый Phase D pipeline:

**2D point cloud** (geometry modes: `simple` / `montecarlo` / `ulam`)
→ **ripser** (persistent homology)
→ **TDA JSON** (Betti / persistence-based summaries)
→ **NEMS / quantum bundle** (оставляем как есть)

Дальше — отдельная исследовательская “мостовая” логика:
**перенести топологические сигнатуры из 2D в подбор 3D TPMS-форм** (gyroid / Schwarz P / тороидальные структуры), сохраняя Phase D как стабильный вычислительный модуль.

---

## Input / Representation
### Input (from Phase D TDA JSON)
- `tdaSummary.betti0`, `tdaSummary.betti1`, `tdaSummary.betti2`
- (опционально) `persistencePairs` и производные persistence-based метрики
- (опционально) `betti_profile` (если нужна кривая по ε)

### Target (3D geometry candidate)
Кандидаты:
- Gyroid (periodic TPMS)
- Schwarz P / Schwarz D
- Tor / toroidal channel (если уместно)
- (как toy / ablation) любой параметризованный TPMS-подобный уровень

---

## Experimental hypotheses
Идея: **сечения / уровневые поверхности** TPMS-геометрии должны демонстрировать топологическую “похожесть”:
- по Betti-профилям (например, **β0, β1**)
- по persistent homology (например, устойчивость пар/пики)

Есть два маршрута (выбирайте по простоте):

### Route A — topology-by-slicing
1. Берём TPMS как поле/поверхность \( f(x,y,z)=0 \) (или уровни \( f(x,y,z)=t \))
2. Делаем семейства 2D сечений (по заданным плоскостям/направлениям)
3. Превращаем каждое сечение в 2D point cloud
4. Прогоняем TDA по этим 2D сечениям
5. Сравниваем полученные Betti/persistence с Phase D сигнатурами

### Route B — “shape prior” для chrono-слоёв
Используем TPMS как prior/shape constraint для chrono-модели, где:
- TPMS = “геометрический хроно-слой”
- chrono-эволюция меняет параметры/уровень/масштаб
- TDA signature используется как регуляризатор/функция качества при подборе параметров

---

## Minimal toy-example (рекомендовано для старта)
Чтобы быстро проверить связку (без тяжёлой интеграции):

1) **Фиксированный gyroid**  
2) **Случайные 2D сечения** (различные плоскости/смещения)  
3) TDA по каждому сечению → сигнатуры: **(β0, β1)** и/или persistence peaks  
4) Сравнение:
   - с Phase D cloud-ами (simple/montecarlo/ulam)
   - метрика сходства: distance между (β0,β1) curve/summary + persistence-based distance

Результаты оформлять как:
- таблица параметров TPMS
- графики Betti-профилей / persistence summary
- примеры сечений + соответствие с Phase D cloud’ами

---

## What stays untouched (important)
Phase D pipeline не усложняем:
- **не меняем контракт TDA JSON**
- **не добавляем новый heavy math в Phase D**
- **не смешиваем 3D TPMS вычисления внутрь ripser backend**

Вся логика “2D→TPMS” живёт только в этом исследовательском документе и/или отдельных экспериментальных ноутбуках/скриптах.

---

## Next steps checklist
- [ ] Выбрать базовую метрику “похожести” (β0/β1 vs persistence-based)
- [ ] Реализовать toy Route A (gyroid + random slices + TDA)
- [ ] Сравнить с Phase D output для 3 geometry modes
- [ ] Добавить ранжирование параметров TPMS (grid/random search)
- [ ] Затем (если успех) сделать Route B как chrono shape prior
