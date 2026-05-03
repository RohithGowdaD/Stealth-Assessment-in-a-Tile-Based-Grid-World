# Stealth Assessment in a Tile-Based Grid World

A research framework for inferring an agent's knowledge from its observed
behavior. Agents with varying knowledge levels solve tile-based puzzles; their
action logs are then analyzed by a Bayesian assessor to infer which knowledge
concepts each agent demonstrably possesses — without ever asking the agent
directly.

This is the final project for **CS-B552 (Knowledge-Based AI), Indiana
University, Spring 2026**.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Quick Start](#quick-start)
3. [Architecture](#architecture)
4. [Tile System](#tile-system)
5. [Environment](#environment)
6. [Agents](#agents)
7. [Stealth Assessor](#stealth-assessor)
8. [Evaluation Harness](#evaluation-harness)
9. [Map Catalog](#map-catalog)
10. [Logging Format](#logging-format)
11. [Project Status](#project-status)

---

## Project Overview

### The Problem

Traditional knowledge assessment requires asking the subject what they know.
**Stealth assessment** infers knowledge purely from observed behavior — useful
in education (assessing students without testing) and in AI (verifying what an
agent has actually learned).

### Our Approach

```
Agent ─plays─▶ 7×7 Grid World ─writes─▶ Action Log ─analyzes─▶ Stealth Assessor ─outputs─▶ P(knowledge)
```

1. Build a controlled grid world where each tile type encodes a distinct rule
   (e.g. "drill removes rock collision").
2. Construct agents with **explicit, varying knowledge** — full knowledge,
   partial knowledge, no knowledge, learning agents.
3. Run agents across multiple maps; collect action logs.
4. Feed logs into a Bayesian rule-based assessor that updates competency
   priors based on evidence.
5. Compare inferred competencies to ground-truth knowledge to validate the
   assessor's accuracy.

---

## Quick Start

### Run a single demo episode

```bash
python3 main.py
```

Runs a `DFSAgent` with full tile knowledge on `tileMaps/env_1.txt`. Prints
ASCII-rendered grid after each move and writes an action log to
`logs/env_1_test.txt`.

### Run a partial-knowledge demo

```bash
python3 test.py
```

Same map, same agent class, but the drill (id=3) is removed from the agent's
`tileKnowledge`. The agent now plans a longer detour because it cannot reason
about the drill-rock interaction. Log written to
`logs/partial_knowledge_test.txt`.

### Run the full evaluation harness

```bash
python3 evaluate.py
```

Runs every implemented agent across every map, feeds the resulting logs to the
Stealth Assessor, and prints a per-agent report with inferred competencies
versus ground truth, plus a final accuracy summary.

---

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   Agent.py      │     │  Environment.py  │     │     Tile.py      │
│  (decision)     │ ──▶ │  (simulation)    │ ──▶ │ (rule encoding)  │
└─────────────────┘     └──────────────────┘     └──────────────────┘
        │                        │                        │
        │ chooseAction(env)      │ performAction(action)  │ condBehave(state)
        │                        │ writes log lines       │ stateChange
        │                        ▼                        │
        │              ┌──────────────────┐               │
        │              │  Logger / file   │               │
        │              └──────────────────┘               │
        │                        │                        │
        │                        ▼                        │
        │              ┌──────────────────────┐           │
        └─────────────▶│  StealthAssesor.py   │◀──────────┘
                       │  (Bayesian update)   │
                       └──────────────────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │   evaluate.py        │
                       │   (accuracy report)  │
                       └──────────────────────┘
```

**Module responsibilities:**

| File | Responsibility |
|------|----------------|
| [Tile.py](Tile.py) | Tile classes — name, id, ASCII image, collision flag, state-change rule, conditional behavior. |
| [Environment.py](Environment.py) | 7×7 grid simulation, action execution, agent state tracking, log emission. |
| [Agent.py](Agent.py) | Decision-making policies (random, DFS, BFS, rule-based, CBR, learning CBR). |
| [StealthAssesor.py](StealthAssesor.py) | Bayesian competency inference from action logs. |
| [main.py](main.py) | Demo entry point — full-knowledge DFS on env_1. |
| [test.py](test.py) | Demo entry point — partial-knowledge DFS on env_1. |
| [evaluate.py](evaluate.py) | End-to-end evaluation: all agents × all maps, accuracy report. |

---

## Tile System

Each grid cell is a `Tile` subclass. The base class defines five fields:

| Field | Type | Purpose |
|-------|------|---------|
| `name` | `str` | Human-readable identifier (used in log messages). |
| `tileId` | `int` | Numeric ID, used to encode maps as integer grids. |
| `image` | `str` | 9-character ASCII art, rendered as a 3×3 cell. |
| `collision` | `bool` | If `True`, the agent cannot enter; bumps instead. |
| `stateChange` | `str \| None` | Sets `agent.state` when the agent enters this tile. |
| `condBehave(state)` | method | Conditional side effect — may modify `collision` or return a log message. |

### Tile Catalog

| ID | Class | Behavior | Log Messages Emitted |
|----|-------|----------|----------------------|
| -1 | `UnknownTile` | Marks tiles outside agent knowledge; sets `tileMap = "?"` when stepped on during planning. | (none — used only in agent simulation) |
| 0 | `EmptyTile` | Walkable, no effect. | (none) |
| 1 | `PersonTile` | The agent itself. | (none) |
| 2 | `GoalTile` | `stateChange = "win!"` ends the episode. | (none) |
| 3 | `DrillTile` | `stateChange = "drill"` — agent now carries drill. | (none from condBehave; bug — see "Known Issues") |
| 4 | `RockTile` | `collision = True`. `condBehave("drill")` clears collision; `condBehave("dynamite")` clears collision and resets state. | `"drilled through a rock"`, `"blasted through a rock"` |
| 5 | `WallTile` | `collision = True` permanently. | (none) |
| 6 | `DynamiteTile` | `stateChange = "dynamite"` — agent carries dynamite, consumed on next rock. | (none from condBehave; bug — see "Known Issues") |
| 7 | `CountdownTile` | `collision = True`; bumping decrements `count` (starts at 3); becomes passable at `count == 0`. | `"reduced count to N"`, `"countdown exhausted, tile is passable"` |
| 8 | `ReverseTile` | `stateChange = "reverse"` — inverts movement direction (`u`→`d`, etc.). | (none) |

### Knowledge Encoding

Three complementary representations are used:

1. **Tile-ID list** (used by `DFSAgent`, `BFSAgent`):
   ```python
   tileKnowledge = [0, 1, 2, 3, 4, 5]  # knows empty, person, goal, drill, rock, wall
   ```
   Tiles outside this list are masked to `-1` (`UnknownTile`) during planning,
   so the agent treats them as opaque obstacles.

2. **Rule-name list** (used by `RuleBasedAgent`):
   ```python
   knownRules = ["drill_rock", "countdown"]
   ```
   Translated to a tile-ID list via `RULE_TILE_MAP`. Always includes
   `BASE_TILE_KNOWLEDGE = [0, 1, 2, 5]` (empty, person, goal, wall — the
   structural tiles every agent must know to navigate at all).

3. **Case library** (used by `CBRAgent`, `LearningCBRAgent`):
   ```python
   MoveCase(agentState, destTileId, moved, newState)
   ```
   Each case encodes one observed transition. The agent plans by looking up
   matching cases instead of consulting a hardcoded simulator.

---

## Environment

### State

```python
self.tileMap         # 7×7 list of Tile objects (or "?" when agent hits unknown)
self.agentState      # one of: "", "drill", "dynamite", "reverse", "win!"
self.agentCoordinates# [x, y] of the PersonTile
self.movesUsed       # incremented every performAction call
self.logger          # write-line interface (file or in-memory)
self.logging         # if False, suppresses log writes (used by simulators)
```

### Action Execution Pipeline

`performAction(action)` follows this exact sequence:

1. Increment `movesUsed`.
2. Log `"performed action: <action>"`.
3. Validate action ∈ `{u, d, l, r}`.
4. Compute `moveDir` — `-1` if `agentState == "reverse"`, else `1`.
5. Compute target coordinate.
6. Call `tryMove(target)`:
   - **Out of bounds** → log `"oob collision caused bump"`, return.
   - **Unknown tile** (id=-1) → set `tileMap = "?"` (agent will detect during
     planning), return.
   - Call `destTile.condBehave(agentState)` — this may modify the tile
     (e.g. countdown decrement, rock collision removal).
   - **Collision** → log `"collision caused bump with<name>"`, return.
   - **State change** → if `destTile.stateChange` is a string, set
     `self.agentState`.
   - Call `translateAgent(target)` — old position becomes empty, new position
     becomes the person.

### Why Deepcopy Matters

`CountdownTile.count` is internal state not represented in `getIdMap()` (which
only returns tile IDs). Agents that simulate by reconstructing from `getIdMap`
**cannot reason about countdown tiles correctly** — a bumped countdown looks
identical to a fresh one. `BFSAgent` works around this by `copy.deepcopy`-ing
the entire `Environment`, preserving every tile's internal state.

---

## Agents

All agents subclass `Agent` and expose `chooseAction(Env)` returning one of
`{'u', 'd', 'l', 'r'}`. The framework cleanly separates two concerns:

- **Search strategy** — DFS, BFS, or no search (random).
- **Knowledge representation** — tile-ID list, rule names, or case library.

| Agent | Search | Knowledge | Optimal? | Handles Countdown? |
|-------|--------|-----------|----------|--------------------|
| `Agent` | None (random) | None | No | Probabilistically |
| `DFSAgent` | Greedy DFS (Manhattan heuristic) | Tile-ID list | No (greedy) | **No** — bug |
| `BFSAgent` | BFS (with deepcopy) | Tile-ID list | **Yes** | **Yes** |
| `RuleBasedAgent` | BFS | Rule-name list | Yes | Yes (if rule known) |
| `CBRAgent` | BFS over cases | Case library | Yes (if cases sufficient) | Partially (case-based) |
| `LearningCBRAgent` | BFS over learned cases | Empty → grows | Eventually | Eventually |

### `Agent` (Random Baseline)

```python
def chooseAction(self, Env):
    return random.choice(['u','d','l','r'])
```

No planning, no knowledge. Used as a baseline and as the parent class for all
other agents.

### `DFSAgent` (Original Greedy DFS)

Recursive depth-first search with two pruning rules:

1. **Unknown tile pruning** — if a simulated move sets `tileMap == "?"`, skip
   that branch.
2. **Revisit pruning** — never re-enter a coordinate already in `locHistory`.

Move ordering uses Manhattan distance to the goal as a heuristic
(`evaluateState`). Once a winning path is found, all moves are queued and
played back without re-planning.

**Known limitations** (flagged in source):
- Cannot handle `CountdownTile` because revisit pruning blocks the necessary
  3 bumps of the same cell.
- Greedy heuristic does not guarantee shortest path.

### `BFSAgent` (Optimal Planner)

Breadth-first search over a deepcopy-based simulator. Three key design
decisions distinguish it from DFS:

1. **`copy.deepcopy(Env)`** preserves `CountdownTile.count` across simulated
   moves, so countdown logic works correctly.
2. **State key** in the visited set is
   `(agentCoordinates, agentState, countdown_counts)` — bumping the same
   countdown tile in different count states is treated as distinct, preventing
   premature pruning.
3. **`_applyKnowledge(Env)`** masks unknown tiles in-place on the deepcopy
   instead of rebuilding from `idMap`, preserving all internal state.

BFS guarantees the **shortest path** in terms of move count. On `env_1` with
full knowledge, BFS finds an 8-move solution where DFS finds a 13-move
solution.

### `RuleBasedAgent`

Inherits from `BFSAgent`. Constructor accepts a list of rule names:

```python
RuleBasedAgent(["drill_rock"])              # drill+rock interaction only
RuleBasedAgent(["drill_rock", "countdown"]) # two rules
RuleBasedAgent([])                          # no special rules — avoids all
RuleBasedAgent(list(RULE_TILE_MAP.keys()))  # all rules
```

Available rules (see `RULE_TILE_MAP`):

| Rule | Tile IDs Unlocked | What the Agent Can Reason About |
|------|-------------------|---------------------------------|
| `drill_rock` | 3, 4 | Drill removes rock collision. |
| `dynamite_rock` | 6, 4 | Dynamite blasts through rock and is consumed. |
| `countdown` | 7 | Countdown opens after 3 bumps. |
| `reverse` | 8 | Reverse tile inverts movement direction. |

Always implicitly includes `BASE_TILE_KNOWLEDGE = [0, 1, 2, 5]`.

### `CBRAgent` (Case-Based Reasoning)

Plans by consulting a library of `MoveCase` objects rather than running the
environment simulator. Each case is:

```python
MoveCase(agentState, destTileId, moved, newState)
# e.g. MoveCase("drill", 4, True, "drill")
# means: with state "drill", entering rock (id=4) succeeds, state stays "drill"
```

`_simulateStep()` predicts an action's outcome by:
1. Computing destination coordinate (respecting reverse state).
2. Looking up a matching case for `(agentState, destTileId)`.
3. If no match — return `None` (path skipped, unknown outcome).
4. If matched — apply `moved` and `newState` to a copy of the idMap.

The full library `FULL_CASE_LIBRARY` contains 26 cases covering every tile ×
state combination. Subset it to simulate partial knowledge:

```python
CBRAgent(FULL_CASE_LIBRARY)                                          # full
CBRAgent([c for c in FULL_CASE_LIBRARY if c.destTileId not in (3,4)]) # no drill cases
```

### `LearningCBRAgent`

Starts with an **empty case library** and learns by observation:

```python
agent = LearningCBRAgent()
while not done:
    action = agent.chooseAction(env)
    env.performAction(action)
    agent.observeResult(env)   # <-- required, expands case library
```

`chooseAction()` snapshots the pre-action state (coords, agent state, idMap),
then plans with the current cases. If BFS returns no path (because the case
library is too small), it falls back to a random move.

`observeResult(env)` compares pre/post state and adds a new `MoveCase` if a
matching case doesn't already exist. The agent **replans every turn** because
the case library is monotonically growing — yesterday's "no path" may be
today's optimal route.

---

## Stealth Assessor

Implemented in [StealthAssesor.py](StealthAssesor.py). Given a list of
environment files and the corresponding action logs, returns a dictionary
mapping competency names to posterior probabilities ∈ (0, 1).

### Tracked Competencies

```python
{
    "path"            : 0.5,  # can the agent navigate at all?
    "rockCollision"   : 0.5,  # avoids rocks (without drill/dynamite)
    "wallCollision"   : 0.5,  # avoids walls
    "oobCollision"    : 0.5,  # avoids out-of-bounds moves
    "drill"           : 0.5,  # uses drill to pass rocks
    "blast"           : 0.5,  # uses dynamite to pass rocks
    "countdown"       : 0.5,  # can exhaust a countdown tile
    "reverseMovement" : 0.5,  # navigates correctly under reverse
    "pit"             : 0.5,  # avoids pit tiles (planned)
    "teleport"        : 0.5,  # uses teleport tiles (planned)
}
```

All priors initialize at `0.5` (maximum uncertainty).

### Bayesian Update Pattern

For each competency, evidence is extracted from the log and the posterior is
computed using Bayes' rule:

```
                P(evidence | knows) · P(knows)
P(knows | E) = ─────────────────────────────────────────────────────────────
               P(evidence | knows) · P(knows) + P(evidence | unknown) · P(unknown)
```

Where:
- `P(evidence | knows) = 0.9` (a knowledgeable agent succeeds 90% of the
  time — pessimistic to allow planning slips).
- `P(evidence | unknown)` is computed combinatorially using
  `wanderTileOdds()` or `hitTileOdds()`, which count the number of random
  walks of length `n` that pass through (or end on) a target tile.

### Combinatorial Evidence Calculation

The probability that a uniformly random walk of length `numMoves` reaches a
specific tile is computed as a multinomial sum:

```python
total += math.factorial(numMoves) / (
    math.factorial(l) *
    math.factorial(r) *
    math.factorial(u) *
    math.factorial(d)
)
odds = total / (4**numMoves)
```

Where `l, r, u, d` are the counts of each direction, summing (and constrained)
to `numMoves`. The denominator `4**numMoves` is the total number of equally
likely random walks. *(A previous version had `+` instead of `*` in the
factorial denominator — fixed in current code.)*

### Per-Competency Inference Rules

| Competency | Evidence Trigger | Inference |
|------------|------------------|-----------|
| `path` | Agent reaches goal in fewer moves than random would. | High posterior. |
| `oobCollision` | Log contains `"oob collision caused bump"`. | Drop posterior to 0.1 (knowledgeable agents avoid OOB). |
| `rockCollision` | Log contains `"bumped a rock"`. | Drop to 0.1; otherwise upgrade based on lucky-avoidance odds. |
| `wallCollision` | Log contains `"bumped a wall"`. | Same pattern as rocks. |
| `drill` | Log shows `"picked up drill"` followed by `"drilled through a rock"`. | Update by odds of randomly hitting rock after drill within observed move count. |
| `blast` | `"picked up dynamite"` then `"blasted through a rock"`, *and* no later `"bumped a rock"`. | Same Bayesian update pattern. |
| `countdown` | Log shows two `"reduced count to N"` lines followed by `"countdown exhausted"`. | Joint probability of randomly performing all 3 bumps. |
| `reverseMovement` | Log shows `"control reversed"` and the agent still reaches goal afterward. | Posterior on goal-hitting after reversal. |
| `pit` / `teleport` | Reserved for planned tiles not yet implemented. | |

### Pre-Filtering: `getTestableComps`

Before running updates, the assessor inspects the map and only tests for
competencies whose tiles actually appear:

```python
idToComp = {2:"path", 3:"drill", 4:"rockCollision", 5:"wallCollision",
            6:"blast", 7:"countdown", 8:"reverseMovement", 9:"pit",
            10:"teleport"}
```

Untested competencies retain their prior of `0.5` (uncertain) — the assessor
correctly refuses to draw conclusions about rules the agent never had a chance
to demonstrate.

---

## Evaluation Harness

[evaluate.py](evaluate.py) is the end-to-end accuracy benchmark.

### Pipeline

```
for each agent type:
    for each environment file:
        run episode (capture log in MemoryLogger)
    feed all logs to performAssessment()
    compare inferred competencies against ground truth
    classify each as KNOWN (P>=0.7) / UNKNOWN (P<=0.3) / UNCERTAIN
print accuracy summary
```

### Agent Roster Tested

| Agent | Ground-Truth Competencies |
|-------|---------------------------|
| `DFS-full` | All 10 |
| `BFS-full` | All 10 |
| `Rule-all` | path + 4 collisions + drill + blast + countdown + reverse |
| `Rule-drill-only` | path + 4 collisions + drill |
| `Rule-none` | path + 4 collisions only |
| `CBR-full` | path + 4 collisions + drill + blast + countdown + reverse |
| `CBR-no-drill` | path + wall/oob collisions + blast + countdown + reverse |
| `Learning-CBR` | grows over runs |
| `Random` | none |

### Output

For each agent, the harness prints:
- **Episode summary**: wins/total, average moves
- **Competency table**: name, P(known), verdict, ground truth, OK/WRONG/UNSURE
- **Per-agent accuracy**

A final `OVERALL SUMMARY` table aggregates win-rate and competency accuracy
across all agents.

### Classification Thresholds

```python
classify(prob):
    if prob >= 0.7: return "KNOWN"
    if prob <= 0.3: return "UNKNOWN"
    return "UNCERTAIN"        # half-credit in accuracy calculation
```

---

## Map Catalog

Every map is a 7×7 CSV grid of tile IDs in [tileMaps/](tileMaps/). Maps are
designed to test specific rules in three modes: **not involved**, **optional**,
and **required**. Full descriptions in [tileMaps/mapDict.md](tileMaps/mapDict.md).

| Map | Tiles | Tests | Required Rule? |
|-----|-------|-------|----------------|
| env_1 | Wall, Rock, Drill | drill+rock interaction | optional |
| env_2 | Wall, Rock, Dynamite | dynamite+rock | optional |
| env_3 | Reverse | reverse navigation | optional |
| env_4 | Wall, Countdown | countdown bump-through | optional |
| env_5 | (empty) | basic pathfinding only | — |
| env_6 | Rock | rock as pure obstacle | — |
| env_7 | Drill, Rock | drill helps but not required | optional |
| env_8 | Rock, Drill | drill required for solution | **required** |
| env_9 | Wall | wall navigation | — |
| env_10 | Wall, Reverse | reverse required | **required** |
| env_11 | Rock, Dynamite | dynamite required | **required** |
| env_12 | Wall, Countdown | countdown required | **required** |
| env_13 | (additional) | extension scenarios | — |
| env_14 | (additional) | extension scenarios | — |

### Map File Format

```
# tileMaps/env_1.txt
2,0,0,0,0,0,0
0,5,4,4,0,0,0
0,5,0,4,4,4,4
0,5,0,3,0,0,0
0,5,0,0,1,0,0
0,5,0,0,0,0,0
0,0,0,0,0,0,0
```

Plain CSV — `textToMap()` in [main.py](main.py) parses these into nested
integer lists.

---

## Logging Format

Action logs are append-only line-oriented text. The `Logger` class in
[main.py](main.py) writes to a file; `MemoryLogger` in
[evaluate.py](evaluate.py) buffers in-memory.

### Standard Log Header

```
Begin Log
----------
agent: <agent.identify() output>
map:tileMaps/env_N.txt
environment created...
-----------
```

### Per-Action Lines

| Line | Emitted By | Trigger |
|------|------------|---------|
| `performed action: <u/d/l/r>` | `Environment.performAction` | every action |
| `oob collision caused bump` | `tryMove` | move out of grid |
| `collision caused bump with<name>` | `tryMove` | hit collidable tile |
| `drilled through a rock` | `RockTile.condBehave` | rock entered with drill |
| `blasted through a rock` | `RockTile.condBehave` | rock entered with dynamite |
| `reduced count to N` | `CountdownTile.condBehave` | countdown bump |
| `countdown exhausted, tile is passable` | `CountdownTile.condBehave` | third bump |

The Stealth Assessor pattern-matches these strings to extract evidence — any
change to a log message will require the assessor's regex/string checks to be
updated in lockstep.

---

## Project Status

### Completed

- Tile system with 9 tile types
- 7×7 environment with deterministic action execution
- Random agent baseline
- DFS agent (greedy, original)
- BFS agent (optimal, deepcopy-based, countdown-aware)
- Rule-based agent (named-rule knowledge interface)
- CBR agent (case library)
- Learning CBR agent (online case acquisition)
- Bayesian stealth assessor with multinomial evidence model
- End-to-end evaluation harness
- 14 environment scenarios

### Known Issues

- **`DrillTile.condBehave` and `DynamiteTile.condBehave`** are nested
  functions inside `__init__`, never bound to the class. The
  `"picked up drill"` / `"picked up dynamite"` log messages are never
  emitted, which means the Stealth Assessor's `updateDrillComp` and
  `updateBlastComp` cannot trigger without a fix in [Tile.py](Tile.py). The
  `stateChange` mechanism still works correctly.
- **`DFSAgent` cannot solve countdown maps** because revisit pruning blocks
  the required 3 bumps. Use `BFSAgent` or `RuleBasedAgent` for countdown
  scenarios.
- **`tileMap = "?"` corruption** — when an agent (during real play, not
  simulation) walks into an unknown tile, `Environment.tileMap` is overwritten
  with the string `"?"`, breaking subsequent calls. Currently only triggered
  during simulated planning, not real episodes.

### Future Work

- Implement remaining brainstormed tiles: pit, teleport pair, ice (slide),
  switch, speedup. The assessor already has stub competencies for `pit` and
  `teleport`.
- Patch the `DrillTile`/`DynamiteTile` `condBehave` bug so the assessor can
  actually update those competencies.
- Replace the rule-based assessor with a Bayes Network for cleaner joint
  inference across competencies (current code computes each in isolation).
- Add a human-playable interface for collecting human action logs to compare
  against AI agents under the same assessment framework.
- Multi-episode learning curves for `LearningCBRAgent` — track competency
  acquisition over time.

---

## Development

### File Layout

```
cs-b552-spring-2026-finalProject/
├── README.md                 # this file
├── main.py                   # demo entry point
├── test.py                   # partial-knowledge demo
├── evaluate.py               # full evaluation harness
├── Agent.py                  # all agent classes
├── Environment.py            # 7x7 grid simulation
├── Tile.py                   # tile classes & registry
├── StealthAssesor.py         # Bayesian competency inference
├── tileMaps/
│   ├── env_1.txt … env_14.txt
│   └── mapDict.md
└── logs/
    ├── env_1_test.txt
    ├── partial_knowledge_test.txt
    └── testLog.txt
```

### Dependencies

Standard library only — no third-party packages required. Tested on Python
3.10+.

### Running Tests Manually

```bash
# Demo single agent
python3 main.py

# Demo partial knowledge
python3 test.py

# Full evaluation
python3 evaluate.py

# Stealth assessor self-test (uses env_14)
python3 StealthAssesor.py
```

---

*CS-B552 Knowledge-Based AI · Indiana University · Spring 2026*
