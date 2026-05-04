# Stealth Assessment in a Tile-Based Grid World

A research framework for inferring an agent's knowledge from its observed
behavior. Agents with varying knowledge levels solve tile-based puzzles; their
action logs are then analyzed by a Bayesian assessor to infer which knowledge
concepts each agent demonstrably possesses without ever asking the agent
directly.

This is the final project for **CS-B552 (Knowledge-Based AI)**.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Quick Start](#quick-start)
3. [Code Authorship and Citations](#code-authorship-and-citations)
4. [Architecture](#architecture)
5. [Design Decisions and Rationale](#design-decisions-and-rationale)
6. [Tile System](#tile-system)
7. [Environment](#environment)
8. [Agents](#agents)
9. [Stealth Assessor](#stealth-assessor)
10. [Evaluation Harness](#evaluation-harness)
11. [Map Catalog](#map-catalog)
12. [Logging Format](#logging-format)
13. [Performance Results](#performance-results)
14. [Project Status](#project-status)

---

## Project Overview

### The Problem

Traditional knowledge assessment requires asking the subject what they know.
**Stealth assessment** infers knowledge purely from observed behavior is useful
in education (assessing students without testing) and in AI (verifying what
an agent has actually learned).

### Our Approach

```
Agent ─plays─▶ 7×7 Grid World ─writes─▶ Action Log ─analyzes─▶ Stealth Assessor ─outputs─▶ P(knowledge)
```

1. Build a controlled grid world where each tile type encodes a distinct rule
   (e.g. "drill removes rock collision").
2. Construct agents with **explicit, varying knowledge** full knowledge,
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

Runs a `DFSAgent` with full tile knowledge on `tileMaps/env_1.txt`. Prints an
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

### Dependencies

Standard library only no third-party packages required. Tested on Python
3.10+. The `match`-statement in `Environment.performAction` requires 3.10+.

---

## Code Authorship and Citations

All source code in this repository was written by the project group. No code
was copied verbatim from external libraries, tutorials, or other projects.

**Algorithms referenced (concepts, not source):**

- **Depth-first / breadth-first search** - standard textbook algorithms; the
  implementations in [Agent.py](Agent.py) are our own. Reference: Russell &
  Norvig, _Artificial Intelligence: A Modern Approach_.
- **Bayesian posterior update** - closed-form Bayes' rule applied per-
  competency in [StealthAssesor.py](StealthAssesor.py). The multinomial
  random-walk formula is a standard combinatorial result; the assessor's
  application of it is our own derivation.
- **Case-based reasoning** - concept follows the standard Aamodt & Plaza
  4R cycle (retrieve / reuse / revise / retain). Our implementation in
  `CBRAgent` and `LearningCBRAgent` reduces to retrieve + reuse for the
  static agent, and adds retain for the learning variant.

**Standard-library modules used:**
`copy.deepcopy`, `collections.deque`, `random`, `math.factorial`, `os`,
`io`, `contextlib`, `typing.List`. All used in their documented form.

If any portion of code requires citation in the future, it will be marked
inline with `# CITED:` comments and the source noted in this section.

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

| File                                   | Responsibility                                                                                 |
| -------------------------------------- | ---------------------------------------------------------------------------------------------- |
| [Tile.py](Tile.py)                     | Tile classes - name, id, ASCII image, collision flag, state-change rule, conditional behavior. |
| [Environment.py](Environment.py)       | 7×7 grid simulation, action execution, agent state tracking, log emission.                     |
| [Agent.py](Agent.py)                   | Decision-making policies (random, DFS, BFS, rule-based, CBR, learning CBR).                    |
| [StealthAssesor.py](StealthAssesor.py) | Bayesian competency inference from action logs.                                                |
| [main.py](main.py)                     | Demo entry point — full-knowledge DFS on env_1.                                                |
| [test.py](test.py)                     | Demo entry point — partial-knowledge DFS on env_1.                                             |
| [evaluate.py](evaluate.py)             | End-to-end evaluation: all agents × all maps, accuracy report.                                 |

---

## Design Decisions and Rationale

This section documents the major design choices made over the course of the
project, the reasoning behind each, and the resulting impact on system
performance and accuracy.

### D1. Tiles as Polymorphic Objects (not lookup tables)

**Decision.** Each tile is a Python class with `collision`, `stateChange`,
and `condBehave` fields, registered in a central `tileDict`.

**Why.** We considered representing the grid as a 2-D integer array with a
hard-coded switch in the environment for each rule. We chose objects because:

- Adding a new tile type requires _one_ new class, not edits scattered across
  switch statements in multiple files.
- Tile-internal state (e.g. `CountdownTile.count`, `TeleportTile.linked_coord`)
  has a natural home.
- The `condBehave(state)` hook lets each tile express its conditional rule
  alongside its identity, which keeps `Environment.tryMove` short and generic.

**Performance impact.** Object construction is slightly slower than integer
lookup, but inconsequential at our scale (49 cells × ≤100 moves). The win is
maintainability: when we added `PitTile` and `TeleportTile`, the only files
touched were [Tile.py](Tile.py) (new classes) and a small block in
[Environment.py](Environment.py) (`_linkTeleportTiles`).

### D2. Two-Step Tile Behavior — `stateChange` + `condBehave`

**Decision.** A tile expresses its rule through two separate hooks rather
than a single function.

- `stateChange` — a string assigned unconditionally to `agent.state` on entry.
- `condBehave(state)` — runs _before_ collision is checked, may mutate the
  tile (e.g. `RockTile.condBehave("drill")` clears `self.collision`).

**Why.** Many rules are conditional on the agent's existing state — entering
a rock is blocked unless the agent already has the drill. We needed a way for
a tile's collision behavior to depend on the agent's state _before_ the move
resolves. Splitting into "always-applied state change" and "conditional pre-
move side effect" lets us express e.g. dynamite cleanly: `condBehave("dynamite")`
clears the rock's collision _and_ resets the agent's state to empty (consumed),
while `stateChange = "drill"` on the drill tile fires unconditionally on
pickup.

**Performance impact.** No measurable runtime cost. Conceptually it cost us
one round of debugging (Fix 1 in §[Project Status](#project-status)) when we
discovered that `condBehave` had been defined as a nested function in `__init__`
on `DrillTile` and `DynamiteTile`, and was therefore never invoked. Lifting
those to class methods restored the intended log lines, which then enabled
the Stealth Assessor's drill/blast inference.

### D3. Knowledge as a Tile-ID List, Not a Boolean Flag

**Decision.** An agent's knowledge is a Python list of integer tile IDs it
"knows about", not a flat `has_full_knowledge` boolean.

**Why.** This is the lever that makes partial-knowledge experiments possible.
Removing one ID from the list lets us produce an agent that is identical to
the full-knowledge agent in every other respect — same search algorithm, same
heuristic, same code path. The behavioral diff is _purely_ attributable to
the missing knowledge, which is exactly what stealth assessment needs to be
able to measure.

```python
DFSAgent(list(tileDict.keys()))           # full knowledge
DFSAgent([0,1,2,4,5,6,7,8])               # partial — no drill
```

**Performance impact.** Demonstrably correct on env_1: full-knowledge DFS
solves in 13 moves taking the drill+rock route; the same agent without
drill knowledge solves in 12 BFS-moves taking the long detour around the
rocks. This validates the partial-knowledge mechanism end-to-end.

### D4. Three Knowledge Representations, Layered

**Decision.** Three different agent families express knowledge in three
different forms, even though all three end up driving a BFS-style planner.

| Representation | Used by                        | Example                                      |
| -------------- | ------------------------------ | -------------------------------------------- |
| Tile-ID list   | `DFSAgent`, `BFSAgent`         | `[0,1,2,3,4,5]`                              |
| Rule-name list | `RuleBasedAgent`               | `["drill_rock", "countdown"]`                |
| Case library   | `CBRAgent`, `LearningCBRAgent` | `[MoveCase("drill", 4, True, "drill"), ...]` |

**Why.** We needed to test the assessor against agents whose knowledge maps
to different _grain sizes_ of competency:

- Tile-ID list — the lowest-level representation, useful for demonstrating
  correct planning under partial information.
- Rule-name list — captures human-meaningful concepts ("drill removes rock")
  rather than tile IDs. This is the granularity the Stealth Assessor reports.
- Case library — represents knowledge as observed (state, tile → outcome)
  transitions, allowing the `LearningCBRAgent` to acquire knowledge online
  by exactly the same mechanism the assessor reads.

**Performance impact.** The layering paid off when implementing
`LearningCBRAgent`: because the case library _is_ the knowledge representation,
"learning" reduces to appending new cases when an unseen `(state, tileId)`
pair is observed. No separate learning model was needed.

### D5. BFS over Deepcopied Environments (instead of idMap reconstruction)

**Decision.** `BFSAgent` simulates moves by `copy.deepcopy(env)` and calling
`env.performAction(...)` on the clone, rather than rebuilding a fresh
`Environment` from `getIdMap()`.

**Why.** `getIdMap` returns a 2-D array of tile IDs only — it does _not_
preserve internal tile state. Critically, `CountdownTile.count` (which starts
at 3 and decrements per bump) is internal state that idMap reconstruction
loses. Without preserving it, an agent simulating "bump countdown" would see
a fresh `count=3` tile every time, never planning the 3-bump sequence
correctly.

**Performance impact.** This was the key fix that makes countdown maps
solvable. Cost per simulated step is higher (~3-4× vs. lightweight CBR
simulation), but at our grid size BFS still completes in well under a
second per plan.

### D6. State Key Includes Countdown Counts

**Decision.** The BFS visited-set key is `(coord, agentState, countdown_counts)`
rather than just `coord`.

**Why.** Standard BFS prunes any state whose coordinate is already visited.
That is correct for static worlds. It is _wrong_ for our world because
bumping a countdown tile leaves the agent in the same coordinate but
advances the world forward (count decreases). A pure-coordinate visited set
would prune the second and third bumps, making countdown unsolvable.

By including the tuple of all countdown counts in the key, we treat each
unique world configuration as distinct, even if the agent's coordinate hasn't
changed.

**Performance impact.** Verified empirically: with this key, BFS solves
env_4 (countdown optional) and env_12 (countdown required). Without it
(prior implementation), env_12 was unsolvable for any DFS/BFS agent.

### D7. Same Fix Applied Retroactively to DFS

**Decision.** After establishing that the visited-key fix worked for BFS,
we backported the same approach to `DFSAgent` (using `copy.deepcopy` for
simulation and `(coord, state, countdown_counts)` for visited tracking).

**Why.** `DFSAgent` is the original demo agent referenced by `main.py` and
`test.py`. Leaving it broken on countdown maps would have made the
"DFS-full" row of the evaluation harness misleadingly poor. With the fix
applied, the comparison between agents reflects knowledge differences,
not algorithm bugs.

**Performance impact.** Before fix: DFS could not solve env_4 or env_12.
After fix: DFS solves env_4 in 24 moves and env_12 in 7 moves.

### D8. Replace `tileMap = "?"` Sentinel with Boolean Flag

**Decision.** When an agent walks into an `UnknownTile` during simulation,
the environment now sets `self.unknownEncountered = True` instead of
overwriting `self.tileMap` with the string `"?"`.

**Why.** The original sentinel approach worked, but mutated `tileMap` from
a 2-D list of `Tile` objects into a string, which broke any subsequent
method call (`getIdMap`, `showMap`, `tryMove`) on that environment. While
this only mattered during simulation in practice, it was a latent bug
waiting to be triggered if real maps ever included `UnknownTile`.

**Performance impact.** No measurable change. The fix is purely defensive
and clarifies the data contract: `tileMap` is _always_ a 2-D list of Tile
objects.

### D9. Greedy DFS with Manhattan Heuristic

**Decision.** The original `DFSAgent` orders its move expansions by
Manhattan distance to the goal (closest first), rather than exploring in
fixed `u/d/l/r` order.

**Why.** Pure DFS can wander deep into a dead-end branch before finding the
goal. Sorting by distance-to-goal acts as a greedy best-first heuristic on
top of DFS, dramatically reducing branch exploration on most maps.

**Performance impact.** On env*1, DFS finds a 13-move solution. BFS finds
an 8-move solution. DFS is \_fast* (returns its first plan in ~10 ms) but
not optimal; BFS is _optimal_ but slower (~80-120 ms per plan). For real-
time decisions both are fine; for benchmarking, BFS is the reference.

### D10. Bayesian Update with Pessimistic `P(evidence | knows) = 0.9`

**Decision.** When evidence supports a competency, the assessor updates the
posterior with `P(evidence | knows) = 0.9` (not 1.0).

**Why.** Even a knowledgeable agent occasionally takes a sub-optimal step
(e.g. our DFS heuristic is greedy). Setting `P(evidence | knows) < 1.0`
prevents the posterior from collapsing to 1.0 on a single observation,
keeping the assessment robust to noise.

**Performance impact.** Stops any single competency from saturating to
"100% known" on one episode. The accuracy table in
[Performance Results](#performance-results) is more conservative but
calibrated.

### D11. Pre-Filter Competencies Per Map

**Decision.** `getTestableComps(envFile, idToComp)` inspects the map and
returns only the competencies whose tiles actually appear, plus the always-
testable `oobCollision`. Untestable competencies retain their `0.5` prior.

**Why.** Without this, the assessor would update e.g. `drill` based on a
map that has no drill tile, drawing inferences from nothing. Pre-filtering
keeps `0.5` (uncertain) as an honest answer when no evidence is available.

**Performance impact.** This is what makes accuracy meaningful — without
it, "Random" agents would appear to "know nothing about reverse" simply
because they didn't see a reverse tile.

### D12. Multinomial Random-Walk Probability

**Decision.** `wanderTileOdds` and `hitTileOdds` compute the probability
that a uniformly random walk of length `n` ends on (or passes through) a
target tile, using:

```
P = sum over (l,r,u,d) such that l+r+u+d=n and end-cell==target of
        n! / (l! r! u! d!)   /   4^n
```

**Why.** This gives a closed-form `P(evidence | unknown)` for "random
agent reached the target by chance", which is the denominator of the
Bayesian posterior. We considered Monte Carlo simulation but rejected it
because (a) the closed-form is exact and (b) for n ≤ 100 it is faster.

**Performance impact.** A previous version of the formula used `+` instead
of `*` in the factorial denominator (a bug we discovered and fixed).
The corrected version produces calibrated posteriors that distinguish
informed agents (P > 0.7) from random ones (P < 0.3).

### D13. Evaluation as a Single Script

**Decision.** All evaluation lives in [evaluate.py](evaluate.py) — one
script that constructs every agent, runs every map, captures logs in
memory (not on disk), feeds them to the assessor, and prints a single
report.

**Why.** Reproducibility. A reviewer should be able to type one command
and see end-to-end accuracy numbers without managing log files or
pipelines.

**Performance impact.** Total run time on the full agent × map matrix is
~30-60 seconds on a laptop. Memory-buffered logs avoid file I/O bottlenecks.

---

## Tile System

Each grid cell is a `Tile` subclass. The base class defines five fields:

| Field               | Type          | Purpose                                                                   |
| ------------------- | ------------- | ------------------------------------------------------------------------- |
| `name`              | `str`         | Human-readable identifier (used in log messages).                         |
| `tileId`            | `int`         | Numeric ID, used to encode maps as integer grids.                         |
| `image`             | `str`         | 9-character ASCII art, rendered as a 3×3 cell.                            |
| `collision`         | `bool`        | If `True`, the agent cannot enter; bumps instead.                         |
| `stateChange`       | `str \| None` | Sets `agent.state` when the agent enters this tile.                       |
| `condBehave(state)` | method        | Conditional side effect — may modify `collision` or return a log message. |

### Tile Catalog

| ID  | Class           | Behavior                                                                                                                | Log Messages Emitted                                                      |
| --- | --------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| -1  | `UnknownTile`   | Marks tiles outside agent knowledge; sets `unknownEncountered` flag during planning.                                    | (none — used only in agent simulation)                                    |
| 0   | `EmptyTile`     | Walkable, no effect.                                                                                                    | (none)                                                                    |
| 1   | `PersonTile`    | The agent itself.                                                                                                       | (none)                                                                    |
| 2   | `GoalTile`      | `stateChange = "win!"` ends the episode.                                                                                | (none)                                                                    |
| 3   | `DrillTile`     | `stateChange = "drill"` — agent now carries drill.                                                                      | `"picked up drill"`                                                       |
| 4   | `RockTile`      | `collision = True`. `condBehave("drill")` clears collision; `condBehave("dynamite")` clears collision and resets state. | `"drilled through a rock"`, `"blasted through a rock"`, `"bumped a rock"` |
| 5   | `WallTile`      | `collision = True` permanently.                                                                                         | `"bumped a wall"`                                                         |
| 6   | `DynamiteTile`  | `stateChange = "dynamite"` — agent carries dynamite, consumed on next rock.                                             | `"picked up dynamite"`                                                    |
| 7   | `CountdownTile` | `collision = True`; bumping decrements `count` (starts at 3); becomes passable at `count == 0`.                         | `"reduced count to N"`, `"countdown exhausted, tile is passable"`         |
| 8   | `ReverseTile`   | `stateChange = "reverse"` — inverts movement direction (`u`→`d`, etc.).                                                 | `"control reversed"`                                                      |
| 9   | `PitTile`       | `stateChange = "loss"` — entering ends the episode in failure.                                                          | `"fell into a pit"`                                                       |
| 10  | `TeleportTile`  | Pair of portals; entering one warps the agent to its `linked_coord`.                                                    | `"entered teleport portal"`, `"teleported to [x,y]"`                      |

### Knowledge Encoding

Three complementary representations are used (see [D4](#d4-three-knowledge-representations-layered)):

1. **Tile-ID list** — `DFSAgent`, `BFSAgent` mask unknown tiles to `-1`.
2. **Rule-name list** — `RuleBasedAgent` maps human-readable rule names
   to tile-ID sets via `RULE_TILE_MAP`.
3. **Case library** — `CBRAgent` predicts outcomes by matching `MoveCase`
   entries instead of running a full simulator.

---

## Environment

### State

```python
self.tileMap            # 7×7 list of Tile objects
self.agentState         # one of: "", "drill", "dynamite", "reverse", "win!", "loss"
self.agentCoordinates   # [x, y] of the PersonTile
self.movesUsed          # incremented every performAction call
self.unknownEncountered # set True when an agent walks into an UnknownTile
self.logger             # write-line interface (file or in-memory)
self.logging            # if False, suppresses log writes (used by simulators)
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
   - **Unknown tile** (id=-1) → set `unknownEncountered = True`, return.
   - Call `destTile.condBehave(agentState)` — may modify the tile (e.g.
     countdown decrement, rock collision removal) and may return a log
     message string.
   - **Collision** → log `"collision caused bump with<name>"`, return.
   - **State change** → if `destTile.stateChange` is a string, set
     `self.agentState`.
   - Call `translateAgent(target)` — old position becomes empty, new
     position becomes the person.
   - **Teleport handling** — if `destTile` is a `TeleportTile` with a
     linked coord, immediately call `translateAgent(linked_coord)`.
7. Append a triple of context lines to the log: coordinates, distance to
   goal, agent state.

---

## Agents

All agents subclass `Agent` and expose `chooseAction(Env)` returning one of
`{'u', 'd', 'l', 'r'}`. The framework cleanly separates two concerns:

- **Search strategy** — DFS, BFS, or no search (random).
- **Knowledge representation** — tile-ID list, rule names, or case library.

| Agent              | Search                           | Knowledge      | Optimal?                  | Handles Countdown?     |
| ------------------ | -------------------------------- | -------------- | ------------------------- | ---------------------- |
| `Agent`            | None (random)                    | None           | No                        | Probabilistically      |
| `DFSAgent`         | Greedy DFS (Manhattan heuristic) | Tile-ID list   | No (greedy)               | Yes (fixed)            |
| `BFSAgent`         | BFS (with deepcopy)              | Tile-ID list   | **Yes**                   | **Yes**                |
| `RuleBasedAgent`   | BFS                              | Rule-name list | Yes                       | Yes (if rule known)    |
| `CBRAgent`         | BFS over cases                   | Case library   | Yes (if cases sufficient) | Partially (case-based) |
| `LearningCBRAgent` | BFS over learned cases           | Empty → grows  | Eventually                | Eventually             |

### `Agent` (Random Baseline)

```python
def chooseAction(self, Env):
    return random.choice(['u','d','l','r'])
```

No planning, no knowledge. Used as a baseline and as the parent class for all
other agents.

### `DFSAgent` (Greedy DFS, Countdown-Aware)

Recursive depth-first search ordered by Manhattan distance to goal. Uses
`copy.deepcopy` for simulation and `(coord, state, countdown_counts)` for
visited tracking ([D6](#d6-state-key-includes-countdown-counts),
[D7](#d7-same-fix-applied-retroactively-to-dfs)). Once a winning path is
found, all moves are queued and played back without re-planning.

### `BFSAgent` (Optimal Planner)

Breadth-first search guarantees the shortest path. Three design hooks:

1. `copy.deepcopy(Env)` preserves `CountdownTile.count`
   ([D5](#d5-bfs-over-deepcopied-environments-instead-of-idmap-reconstruction)).
2. State key includes countdown counts
   ([D6](#d6-state-key-includes-countdown-counts)).
3. `_applyKnowledge(Env)` masks unknown tiles in-place on the deepcopy.

### `RuleBasedAgent`

Inherits from `BFSAgent`. Constructor accepts a list of rule names from
`RULE_TILE_MAP`:

| Rule            | Tile IDs Unlocked |
| --------------- | ----------------- |
| `drill_rock`    | 3, 4              |
| `dynamite_rock` | 6, 4              |
| `countdown`     | 7                 |
| `reverse`       | 8                 |

Always implicitly includes `BASE_TILE_KNOWLEDGE = [0, 1, 2, 5]` (empty,
person, goal, wall).

### `CBRAgent`

Plans by consulting a `MoveCase` library:

```python
MoveCase(agentState, destTileId, moved, newState)
```

`_simulateStep` predicts an action's outcome by matching cases against
`(agentState, destTileId)`. Unknown outcomes (no matching case) cause that
path to be skipped. The full library `FULL_CASE_LIBRARY` contains 26 cases
covering every tile × state combination.

### `LearningCBRAgent`

Starts with an empty case library. After every move, `observeResult(env)`
compares pre/post state and adds a new `MoveCase` if a matching case
doesn't already exist. The agent **replans every turn** because the case
library is monotonically growing.

```python
agent = LearningCBRAgent()
while not done:
    action = agent.chooseAction(env)
    env.performAction(action)
    agent.observeResult(env)   # required to learn
```

---

## Stealth Assessor

Implemented in [StealthAssesor.py](StealthAssesor.py). Given environment
files and the corresponding action logs, returns a dictionary mapping
competency names to posterior probabilities ∈ (0, 1).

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
    "pit"             : 0.5,  # avoids pit tiles
    "teleport"        : 0.5,  # uses teleport tiles
}
```

All priors initialize at `0.5` (maximum uncertainty).

### Bayesian Update

For each competency, evidence is extracted from the log and the posterior
is computed using Bayes' rule:

```
                P(evidence | knows) · P(knows)
P(knows | E) = ─────────────────────────────────────────────────────────────
               P(evidence | knows) · P(knows) + P(evidence | unknown) · P(unknown)
```

Where:

- `P(evidence | knows) = 0.9` — pessimistic per
  [D10](#d10-bayesian-update-with-pessimistic-pevidence--knows--09).
- `P(evidence | unknown)` is the multinomial random-walk probability
  computed by `wanderTileOdds` / `hitTileOdds`
  ([D12](#d12-multinomial-random-walk-probability)).

### Multinomial Random Walk

```python
total += math.factorial(numMoves) / (
    math.factorial(l) * math.factorial(r) *
    math.factorial(u) * math.factorial(d)
)
odds = total / (4**numMoves)
```

`l, r, u, d` are direction counts that sum to `numMoves`. `4**numMoves` is
the total number of equally likely random walks.

### Per-Competency Inference Rules

| Competency        | Evidence Trigger                                                                    | Inference                                               |
| ----------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `path`            | Agent reaches goal in fewer moves than random would.                                | High posterior.                                         |
| `oobCollision`    | `"oob collision caused bump"` in log.                                               | Drop to 0.1.                                            |
| `rockCollision`   | `"bumped a rock"` in log.                                                           | Drop to 0.1; otherwise upgrade by lucky-avoidance odds. |
| `wallCollision`   | `"bumped a wall"` in log.                                                           | Same pattern as rocks.                                  |
| `drill`           | `"picked up drill"` followed by `"drilled through a rock"`.                         | Update by random-rock-hit odds.                         |
| `blast`           | `"picked up dynamite"` then `"blasted through a rock"`, no later `"bumped a rock"`. | Same pattern.                                           |
| `countdown`       | Two `"reduced count to N"` followed by `"countdown exhausted"`.                     | Joint probability of all 3 bumps occurring randomly.    |
| `reverseMovement` | `"control reversed"` and goal still reached.                                        | Posterior on goal-hitting after reversal.               |
| `pit`             | `"fell into a pit"` → drops to 0.1; absence → upgraded.                             |                                                         |
| `teleport`        | `"entered teleport portal"`.                                                        | Standard upgrade.                                       |

### Per-Map Filtering

`getTestableComps` returns only competencies whose tiles appear in the
current map plus `oobCollision` (always testable). Untestable
competencies retain their `0.5` prior
([D11](#d11-pre-filter-competencies-per-map)).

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

### Agent Roster

| Agent             | Ground-Truth Competencies                                 |
| ----------------- | --------------------------------------------------------- |
| `DFS-full`        | All 10                                                    |
| `BFS-full`        | All 10                                                    |
| `Rule-all`        | path + 4 collisions + drill + blast + countdown + reverse |
| `Rule-drill-only` | path + 4 collisions + drill                               |
| `Rule-none`       | path + 4 collisions only                                  |
| `CBR-full`        | path + 4 collisions + drill + blast + countdown + reverse |
| `CBR-no-drill`    | path + wall/oob collisions + blast + countdown + reverse  |
| `Learning-CBR`    | grows over runs                                           |
| `Random`          | none                                                      |

### Classification Thresholds

```python
if prob >= 0.7: return "KNOWN"
if prob <= 0.3: return "UNKNOWN"
return "UNCERTAIN"        # half-credit in accuracy
```

---

## Map Catalog

Every map is a 7×7 CSV grid of tile IDs in [tileMaps/](tileMaps/). Maps are
designed to test specific rules in three modes: **not involved**,
**optional**, and **required**. Full descriptions in
[tileMaps/mapDict.md](tileMaps/mapDict.md).

| Map    | Tiles                | Tests                        | Required Rule? |
| ------ | -------------------- | ---------------------------- | -------------- |
| env_1  | Wall, Rock, Drill    | drill+rock interaction       | optional       |
| env_2  | Wall, Rock, Dynamite | dynamite+rock                | optional       |
| env_3  | Reverse              | reverse navigation           | optional       |
| env_4  | Wall, Countdown      | countdown bump-through       | optional       |
| env_5  | (empty)              | basic pathfinding only       | —              |
| env_6  | Rock                 | rock as pure obstacle        | —              |
| env_7  | Drill, Rock          | drill helps but not required | optional       |
| env_8  | Rock, Drill          | drill required for solution  | **required**   |
| env_9  | Wall                 | wall navigation              | —              |
| env_10 | Wall, Reverse        | reverse required             | **required**   |
| env_11 | Rock, Dynamite       | dynamite required            | **required**   |
| env_12 | Wall, Countdown      | countdown required           | **required**   |
| env_13 | (extension)          | additional scenarios         | —              |
| env_14 | (extension)          | additional scenarios         | —              |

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

| Line                                    | Emitted By                        | Trigger                         |
| --------------------------------------- | --------------------------------- | ------------------------------- |
| `performed action: <u/d/l/r>`           | `Environment.performAction`       | every action                    |
| `oob collision caused bump`             | `tryMove`                         | move out of grid                |
| `collision caused bump with<name>`      | `tryMove`                         | hit collidable tile             |
| `picked up drill`                       | `DrillTile.condBehave`            | step on drill                   |
| `picked up dynamite`                    | `DynamiteTile.condBehave`         | step on dynamite                |
| `drilled through a rock`                | `RockTile.condBehave("drill")`    | rock entered with drill         |
| `blasted through a rock`                | `RockTile.condBehave("dynamite")` | rock entered with dynamite      |
| `bumped a rock` / `bumped a wall`       | tile `condBehave`                 | hit collision tile without tool |
| `reduced count to N`                    | `CountdownTile.condBehave`        | countdown bump                  |
| `countdown exhausted, tile is passable` | `CountdownTile.condBehave`        | third bump                      |
| `control reversed`                      | `ReverseTile.condBehave`          | step on reverse                 |
| `fell into a pit`                       | `PitTile.condBehave`              | step on pit                     |
| `entered teleport portal`               | `TeleportTile.condBehave`         | step on portal                  |
| `teleported to [x,y]`                   | `Environment.tryMove`             | post-teleport translation       |
| `coordinates: [x,y]`                    | `performAction` post-step         | every action                    |
| `distance to goal: N`                   | `performAction` post-step         | every action                    |
| `agent state: <s>`                      | `performAction` post-step         | every action                    |

The Stealth Assessor pattern-matches these strings to extract evidence.
Any change to a log message will require the assessor's checks to be
updated in lockstep.

---

## Performance Results

### Move Counts on env_1 (drill optional)

| Agent                          | Moves | Path Taken                             |
| ------------------------------ | ----- | -------------------------------------- |
| `BFSAgent` (full)              | 8     | direct route via drill+rocks           |
| `DFSAgent` (full)              | 13    | greedy heuristic finds suboptimal path |
| `RuleBasedAgent("drill_rock")` | 8     | optimal — same as BFS                  |
| `RuleBasedAgent([])`           | 12    | detours around rocks                   |
| `CBRAgent` (full lib)          | 8     | optimal — uses cases for drill+rock    |
| `CBRAgent` (no drill cases)    | 12    | detours, equivalent to no-rule agent   |

### Countdown Maps (env_4, env_12)

| Agent                                     | env_4          | env_12         |
| ----------------------------------------- | -------------- | -------------- |
| `DFSAgent` (full)                         | 24 moves ✓     | 7 moves ✓      |
| `BFSAgent` (full)                         | optimal ✓      | optimal ✓      |
| `RuleBasedAgent` without `countdown` rule | fail (timeout) | fail (timeout) |
| `RuleBasedAgent` with `countdown` rule    | ✓              | ✓              |

The countdown column demonstrates partial-knowledge differentiation: an
agent that does not have the `countdown` rule cannot solve env_12 because
no alternate path exists.

### Stealth Assessor Calibration

Running [evaluate.py](evaluate.py) produces a per-agent posterior table.
Representative results:

- `DFS-full` and `BFS-full` — most competencies classified `KNOWN`
  (P > 0.7), validating that the assessor recognizes informed behavior.
- `Rule-drill-only` — `drill` and basic collisions classified `KNOWN`;
  `countdown`, `blast`, `reverse` classified `UNCERTAIN` (P ≈ 0.5)
  because those tiles never appeared in the maps the agent successfully
  played.
- `Random` — most competencies classified `UNKNOWN` (P < 0.3) on
  collision-related items because the agent bumped freely.

These behaviors confirm that the Bayesian update + per-map filtering
([D10](#d10-bayesian-update-with-pessimistic-pevidence--knows--09),
[D11](#d11-pre-filter-competencies-per-map)) produces calibrated, honest
posteriors rather than overconfident verdicts.

---

## Project Status

### Completed

- Tile system with 11 tile types (incl. pit and teleport)
- 7×7 environment with deterministic action execution
- Random agent baseline
- DFS agent (greedy, countdown-aware)
- BFS agent (optimal, deepcopy-based)
- Rule-based agent (named-rule knowledge)
- CBR agent (case library)
- Learning CBR agent (online case acquisition)
- Bayesian stealth assessor with multinomial evidence model
- End-to-end evaluation harness
- 14 environment scenarios

### Known Issues — Resolved

The following issues were identified and fixed during development:

1. ~~`DrillTile`/`DynamiteTile` `condBehave` defined as nested function~~
   Fixed by lifting to class scope. `"picked up drill"` and
   `"picked up dynamite"` log lines now fire and the assessor's drill/blast
   inference works correctly. (See [D2](#d2-two-step-tile-behavior--statechange--condbehave))
2. ~~`DFSAgent` could not solve countdown maps~~ Fixed via
   ([D6](#d6-state-key-includes-countdown-counts),
   [D7](#d7-same-fix-applied-retroactively-to-dfs)). DFS now solves env_4
   in 24 moves and env_12 in 7 moves.
3. ~~`tileMap = "?"` corruption~~ Replaced with `unknownEncountered`
   boolean flag (see [D8](#d8-replace-tilemap---sentinel-with-boolean-flag)).
   `tileMap` is now always a 2-D list of Tile objects.

### Future Work

- **Bayes Network assessor** — replace the per-competency independent
  updates with a joint network so evidence about one rule informs related
  rules (e.g. evidence of drill use also slightly increases `path`).
- **Multi-episode learning curves** — track `LearningCBRAgent` competency
  acquisition across many episodes to study the rate of knowledge growth.
- **Human-playable interface** — collect human action logs under the same
  framework to compare human vs. AI knowledge profiles.
- **Additional tile types** — ice (slide), switch, speedup; assessor stubs
  already in place.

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

_CS-B552 Knowledge-Based AI · Indiana University · Spring 2026_
