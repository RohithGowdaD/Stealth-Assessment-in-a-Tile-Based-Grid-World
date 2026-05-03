# Usage

For a demo run:

```
python3 ./main.py
```

You will see a succession of states showing how the agent moves through a sample environment. The agent used has perfect knowledge and uses depth first search to plan an efficient route. A log of the run will be generated uner logs/env_1_test.txt

# Files

## Tile.py

Defines the `Tile` class. Each tile represents a single cell on the 7x7 grid.
Individual tile types are implemented as subclasses of the base `Tile` class, and a
dictionary maps tile IDs to their classes for easy instantiation from map files.

Each tile has the following attributes:

- **name**: identifier string for the tile type
- **id**: integer used in map files to place the tile on the grid
- **image**: 9-character ASCII art string rendered as a 3x3 block in `showMap`
- **conditional behavior**: a method called when the agent attempts to enter the tile,
  takes the agent's current state as an argument. Does nothing by default. May
  modify the tile's own collision flag. for example, the countdown tile becomes
  passable after being bumped three times
- **state change**: the state the agent will hold after successfully entering the tile.
  If `None`, the agent's state is unchanged. State-changing tiles are the primary
  mechanism through which the environment introduces competency requirements
- **collision**: boolean flag. If `True`, the agent's move is blocked. May be
  toggled by conditional behavior at runtime

The tile design involves a tradeoff between expressiveness and assessability.
State-modifying tiles (drill, dynamite, reverse) produce richer signal because
they change observable behavior across an entire run. Purely blocking tiles (wall,
rock) only generate signal when the agent fails, the agent must collide with them
to produce evidence. Pit and teleport introduce additional challenges: pit competency
can only be confirmed by avoidance, and teleport breaks the distance to goal signal
the assessor relies on for path planning, since a single step can produce a large
jump in Manhattan distance.

## Environment.py

Implements the environment class that contains all information about the environment.

- a 7x7 nested list of tiles representing the map
- the agent's state and location
- the number of inputs made by the agent so far, goal is to minimize

The `showMap` function prints the ascii art of the environment for easy viewing.

The `performAction` function takes an input from the agent and updates the state of
the environment accordingly. When an agent attempts to move into a tile, the tile's
conditional behavior is triggered first, which may block movement, update agent state,
or log an interaction. State-modifying tiles such as drill, dynamite, and reverse are
the primary source of competency signal, an agent that understands a rule will
interact with these tiles differently than one that does not.

Maps are defined as 7x7 grids of tile IDs stored in plain text files under `tileMaps/`.
For each tile type that introduces a competency, three categories of maps were designed:
maps where the rule is not needed in any solution, maps where the rule produces a
shorter path but an alternative exists, and maps where every solution requires the rule.
This three-category design ensures the stealth assessor sees varied evidence rather than
only pass/fail outcomes.

## Agent.py

Implements different types of agents to interact with the environment.

- Agent: effectively a parent class but also a funcitonal agent, moves are choosen randomly
- DFSAgent: has perfect knowledge of how the environment behaves and uses depth first search to plan the most efficient route

## Stealth Assessor

Provides the perform assessment function which, given a list of environment file names and a list of corresponding log outputs, will return a dictionary with the competencies predictions for each skill.

## main.py

Entry point to the program. Shows how to test an agent on some environment. Creates a logger that is passed to the environment to create logs. Logger can be configured to write to specific files.

## Logger

The logger is passed into the environment at initialization and records a structured
sequence of events after each action: the action taken, any tile interaction that
resulted (such as a collision or state change), the agent's coordinates, the Manhattan
distance to the goal, and the agent's current state. Log files are written to `logs/`.

The logger is the sole input to the stealth assessment system — the assessor has no
direct access to the environment or the agent, and must infer competency entirely from
the sequence of logged events. This mirrors the real stealth assessment setting, where
only observable behavior is available, not internal reasoning.

This approach has a key tradeoff: richer logs make the assessor more accurate but also
more tightly coupled to the specific environment design. Fields like distance to goal
and agent state are meaningful only because the environment is structured around
minimizing moves and explicit state changes. A more general stealth assessment system
would need to derive these signals from raw actions alone, which is a harder problem.
For the purposes of validating the assessment model against agents with known
competencies, the additional log fields are justified.

## tileMaps

Includes txt files to save tile maps for reuse. These are converted into lists in
`main.py` to generate tile maps for an environment. Each file defines a 7x7 grid of
tile IDs separated by commas.

For each tile type that introduces a competency, three categories of maps are provided:

- **Rule not needed**: a valid path to the goal exists that never requires interacting
  with the special tile
- **Rule helps**: the special tile provides a shorter path but a detour exists,
  a knowledgeable agent takes the shortcut, an ignorant one walks around
- **Rule required**: every path to the goal goes through the special tile, the agent
  cannot win without demonstrating the competency

This three-category design ensures the stealth assessor is exposed to varied evidence
rather than only pass/fail outcomes. The optional category in particular produces the
clearest signal. Competency can be inferred from efficiency rather than requiring the
agent to fail.

- `mapDict.md` includes a description of each map file, the tile types it targets,
  and which of the three categories it belongs to

# TODO

## Agents

- BFS (or A\* if you want) search algorithm
- CBR Agents
  - cases are (map + action -> new map) or maybe just (current position, state, tile you walk into -> new position)
  - determine subsets of cases (map + action -> new map) to know
  - knows nothing, learns new cases
- Rule based Agents
  - determine subsets of rules to test

## Stealth Assessment

- log -> knowledge probabilities

## Testing

- Test each agent we created on a series of environments including multiple runs of each environment saving logs
- send logs to Stealth Assessor, out matrix of probabilities of knowledge items
- compare to actual knowledge items to report accuracy
