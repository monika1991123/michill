# LLM Review Memory Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add structured post-trade review memory so the LLM can use recent lessons from exited positions in future decisions, then document the evolution rules.

**Architecture:** Generate deterministic review memories from exit events in `runner.py`, persist them as `state/llm_memory.jsonl`, and inject only a small relevant subset into `DecisionEngine` context. Keep memory generation rule-based to avoid extra token cost and preserve deterministic tests.

**Tech Stack:** Python, pytest, JSONL state files

---

### Task 1: Add runtime memory primitives

**Files:**
- Modify: `michill_bot/evolution_runtime.py`
- Test: `tests/test_evolution_runtime.py`

- [ ] **Step 1: Write failing tests for memory generation and selection**
- [ ] **Step 2: Run `pytest tests/test_evolution_runtime.py -v` and confirm failure**
- [ ] **Step 3: Implement `build_llm_memory_entry`, `load_llm_memories`, and `select_relevant_llm_memories`**
- [ ] **Step 4: Re-run `pytest tests/test_evolution_runtime.py -v` and confirm pass**
- [ ] **Step 5: Commit**

### Task 2: Inject memory into decision flow

**Files:**
- Modify: `michill_bot/decision_engine.py`
- Modify: `michill_bot/runner.py`
- Test: `tests/test_decision_engine.py`
- Test: `tests/test_execution_evolution_bridge.py`

- [ ] **Step 1: Write failing tests for compact memory context and runner memory persistence**
- [ ] **Step 2: Run `pytest tests/test_decision_engine.py tests/test_execution_evolution_bridge.py -v` and confirm failure**
- [ ] **Step 3: Implement memory-aware `collect_llm_decision` and `DecisionEngine.decide`**
- [ ] **Step 4: Re-run `pytest tests/test_decision_engine.py tests/test_execution_evolution_bridge.py -v` and confirm pass**
- [ ] **Step 5: Commit**

### Task 3: Document the evolution rules

**Files:**
- Create: `docs/LLM_EVOLUTION_GUIDE.md`

- [ ] **Step 1: Draft a concise Chinese guide covering decision rules, paper promotion, rollback, and review memory**
- [ ] **Step 2: Verify the doc matches current code behavior**
- [ ] **Step 3: Commit**
