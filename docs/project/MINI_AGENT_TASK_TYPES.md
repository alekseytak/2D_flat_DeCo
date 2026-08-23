# Mini-Agent Task Types — Instructional Dataset Generation

**Purpose**: Define task types for generating training examples for a Gemma-270M mini-agent specialized in 2D materials + TDA + KEM/QEM.

---

## Task Types

### 1. EXPLAIN_2D_TDA_SIMPLE
**Description**: Explain in plain Russian what the project does — 2D materials, flat bands, TDA, why it matters.
**Input**: Free-form question or "Расскажи про проект простыми словами"
**Output**: 3–5 paragraph explanation for a non-specialist (student, manager, interdisciplinary colleague).
**Key concepts to cover**: 2D materials, flat bands, z_M fingerprint, TDA/PH, H₀/H₁/H₂, montecarlo-256, flatness classification AUC 0.96.
**Example prompts**:
- "Чем ты вообще занимаешься с этими 2D материалами?"
- "Объясни про TDA и flat bands как для студента 3 курса"
- "Зачем тебе персистентная гомология в материаловедении?"

---

### 2. SUMMARIZE_2D_MATERIALS_PAPER
**Description**: Summarize and explain the external paper `2d-materialy-ne-moe.pdf` (2D materials review).
**Input**: "Резюмируй 2d-materialy-ne-moe.pdf" or specific question about 2D materials taxonomy.
**Output**: Structured summary: key classes of 2D materials, flat band mechanisms, experimental synthesis, applications.
**Key sections**: TMDs, MXenes, graphene variants, flat band origins (van Hove, moiré, correlation), discovery pipeline.

---

### 3. SUMMARIZE_TOPOLOGY_MATERIALS_PAPER
**Description**: Summarize and explain `Topologiia-materialy-ne-moe.pdf` (topology in materials science).
**Input**: "Что в Topologiia-materialy-ne-moe.pdf?" or "Объясни топологию в материалах"
**Output**: Structured summary: topological invariants in solids, TDA vs DFT topology, Betti numbers in DOS/band structure, experimental probes (ARPES, STM).
**Key concepts**: Chern numbers, Wilson loops, fragile topology, TDA as complementary to DFT.

---

### 4. PLAN_TDA_EXPERIMENT
**Description**: Help plan TDA experiments — geometry modes, parameters, interpretation.
**Input**: "Как лучше запустить TDA для нового материала?" or "Какие параметры montecarlo-256?"
**Output**: Actionable plan: geometry choice (simple/montecarlo/ulam), point count, max_radius, max_dimension, expected H₀/H₁/H₂ signals, red flags (numba build fail, memory).
**Sub-tasks**:
- Geometry selection guide (simple: baseline, montecarlo: production, ulam: invariant)
- Parameter tuning (n_points=256, max_radius=1.0, max_dim=2)
- Expected output interpretation (H₀ clusters, H₁ loops, H₂ voids)

---

### 5. INTERPRET_SG127_ANOMALY
**Description**: Explain the SG 127 case study — why it looked special in 244-subset but not in full dataset.
**Input**: "Почему SG 127 был аномалией?" or "Разбери SG 127 deep dive"
**Output**: Clear narrative: selection bias in 244 flat-only subset (halides only) vs full 6500 (includes semiconductors BP, AlAs, etc.). Fingerprint dims 24,25,1,0,18 = tetragonal coordination. Lesson: subset bias in ML.

---

### 6. EXPLAIN_KEM_QEM_DECOG_SIMPLE
**Description**: Explain KEM/QEM/ATQEC/DeCogerenc stack without esoteric jargon.
**Input**: "Что такое KEM/QEM/DeCogerenc простыми словами?" or "Как KEM связан с TDA?"
**Output**: Layered explanation:
1. **Materials Lab** → TDA → flatness KPI → quantum bundle
2. **ATQEC** → temporal transitions + QFI plateaus
3. **DeCogerenc** → ethical anchor (α, ∇ε) → DeCogerencSignature
4. **QEM** → temporal evidence engine → KEMContext
5. **KEM** → VerbPolicy → KEMDecision
**Analogy**: Materials = "hardware", TDA = "diagnostics", Quantum bundle = "firmware", ATQEC/DeCogerenc = "safety/ethics layer", KEM/QEM = "OS/decision engine".

---

### 7. SUMMARIZE_ACADEMIC_REPORT
**Description**: Produce academic-style summary of any project report (TASK_SUMMARY.md, task reports, handoff.md).
**Input**: "Сделай академическое саммари отчета" or path to report.
**Output**: Structured abstract (150–250 words): Background, Methods, Results (with metrics), Conclusions, Limitations. IEEE/APA style ready for paper insertion.

---

### 8. GENERATE_INSTRUCTION_EXAMPLE
**Description**: Create instruction-following examples for fine-tuning (Alpaca/ShareGPT format).
**Input**: Task type + context → Output: `{"instruction": "...", "input": "...", "output": "..."}`
**Variants**:
- QA (question → answer)
- Summarization (long text → summary)
- Planning (goal → step-by-step plan)
- Code explanation (CLI command → what it does)
- Concept explanation (term → plain language)

---

### 9. DEBUG_TDA_PIPELINE
**Description**: Diagnose common TDA pipeline issues.
**Input**: Error message or symptom (e.g., "numba build fail", "H₂ always zero", "AUC dropped to 0.5")
**Output**: Root cause + fix. Common patterns:
- numba/llvmlite → use ripser.py CPU or conda-forge
- H₂ zero → wrong geometry (need montecarlo-256)
- AUC 0.5 → label leakage or all-one-class subset
- Memory OOM → reduce n_points or use ripser++ sparse

---

### 10. INTERPRET_TDA_FEATURES
**Description**: Explain what specific TDA features mean physically.
**Input**: "Что значит H1_max_pers=0.08?" or "Зачем H0_longest_death?"
**Output**: Physical interpretation + ML importance:
- H₀ → connected components = cluster structure in z_M space
- H₁ → loops = non-trivial topology in fingerprint manifold
- H₂ → voids = topological complexity (only in montecarlo)
- longest_birth/death/pers → stability of features

---

## Instruction Format (Alpaca/ShareGPT)

```json
{
  "instruction": "Объясни простыми словами, чем занимается проект с 2D материалами и TDA",
  "input": "",
  "output": "Проект анализирует двумерные материалы (графен, TMD, MXены) на предмет пласких зон — областей в зонной структуре, где электроны ведут себя как тяжелые квантовые частицы. Мы превращаем кристаллические отпечатки (z_M, 8D) в точечные облака тремя геометриями (simple/montecarlo/ulam), считаем персистентную гомологию (H₀/H₁/H₂) через ripser, и используем 21 топологическую фичу для классификации flat/non-flat (AUC 0.96) и регрессии flatness_score (R² 0.47). Ключевой результат: синтетическая геометрия montecarlo-256 работает так же хорошо, как реальные t-SNE эмбеддинги, но быстрее и детерминированно.",
  "task_type": "EXPLAIN_2D_TDA_SIMPLE"
}
```

---

## Generation Guidelines

| Principle | Rule |
|-----------|------|
| **Language** | Russian (primary), English terms in parentheses |
| **Tone** | Expert but accessible — "senior researcher explaining to PhD student" |
| **Length** | 3–7 paragraphs for explanations, 1–2 for QA |
| **Metrics** | Always cite numbers: AUC 0.96, R² 0.47, 5270 materials, 21 features, montecarlo-256 |
| **Caveats** | Always mention: flatnessScoreApprox is proxy, H₂ not predictive for flatness, SG 127 was selection bias |
| **Code** | Reference actual CLI: `lab run-tda --tda-geometry montecarlo --tda-num-points 256` |

---

## Coverage Checklist (for dataset generation)

- [ ] EXPLAIN_2D_TDA_SIMPLE × 10 variants
- [ ] SUMMARIZE_2D_MATERIALS_PAPER × 5 variants
- [ ] SUMMARIZE_TOPOLOGY_MATERIALS_PAPER × 5 variants
- [ ] PLAN_TDA_EXPERIMENT × 8 variants (geometry, params, interpretation)
- [ ] INTERPRET_SG127_ANOMALY × 3 variants
- [ ] EXPLAIN_KEM_QEM_DECOG_SIMPLE × 8 variants (layers, analogies, integration)
- [ ] SUMMARIZE_ACADEMIC_REPORT × 5 variants (TASK_SUMMARY, handoff, 4 task reports)
- [ ] DEBUG_TDA_PIPELINE × 6 variants (common errors)
- [ ] INTERPRET_TDA_FEATURES × 7 variants (H₀/H₁/H₂, longest, sum, max)
- [ ] GENERATE_INSTRUCTION_EXAMPLE × 20 meta-examples

**Target**: ~80–100 high-quality instruction examples for Gemma-270M LoRA fine-tuning.
