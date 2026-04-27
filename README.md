# Usage
For a demo run:
```
python3 ./main.py
```
You will see a succession of states showing how the agent moves through a sample environment. The agent used has perfect knowledge and uses depth first search to plan an efficient route. A log of the run will be generated uner logs/env\_1\_test.txt

# Files

## Tile.py
Defines the tile class. Each tile represents a square on the grid the agent must navigage. individual tile types are defined as subclasses of the main Tile class, a dictionary maps the ids to the classes for easy use. Each tile has a:
- name
- id number
- image: visual representation with ascii art
- conditional behavior: a function that the tile will perform when the agent tries to walk on it. Takes the agent's state as an argument. Does nothing by default.
- state change: a state that the agent will have after walking on the tile. If null the agent's state will not be changed.
- collision: a boolean value. If true, the agent will not move if it attemtps to walk on this tile. May be modified in the conditional behavior.

## Environment.py
Implements the environment class that contains all information about the environment.
- a 7x7 nested list of tiles representing the map
- the agent's state and location
- the number of inputs made by the agent so far, goal is to minimize
The showMap function prints the ascii art of the environment for easy viewing.

The performAction function takes an input from the agent and updates the state of the environment accordingly.

## Agent.py
Implements different types of agents to interact with the environment.
- Agent: effectively a parent class but also a funcitonal agent, moves are choosen randomly
- DFSAgent: has perfect knowledge of how the environment behaves and uses depth first search to plan the most efficient route

## Stealth Assessor
Provides the perform assessment function which, given a list of environment file names and a list of corresponding log outputs, will return a dictionary with the competencies predictions for each skill.

## main.py
Entry point to the program. Shows how to test an agent on some environment. Creates a logger that is passed to the environment to create logs. Logger can be configured to write to specific files.

## logs
Includes txt files created by logger to document the events of each interaction with the environment

## tileMaps
Includes txt files to save tile maps for reuse. These are converted into lists in main.py to generate tile maps for an environment
- mapDict.md includes information about each of the map files

# TODO

## Developing Environment
- brainstorm ideas for "tiles" with interesting behavior
- implement tile class and rule based logic for each tile type
- desing scenarios (environment maps) for each rule that...
    - do not involve the rule in any solution
    - invovle the rule in the optimal solution, but have alternatives
    - involve the rule in every solution
- if necessary, add other things to the logger that could be useful in determining agent knowledge such as coordinates after a move, distance from goal, and state.

## Agents
- Determine what types of agents we will make (based on env. features)
    - random 
        - already implemented
    - rule based (knowing subset of rules)
    - rule based (full rules)
    - rule based (no rules, learning)
    - case based (subset of cases)
    - case based (no cases, learning)
    - rule based (total perfect knowledge)
        - DFS (done)
        - BFS
    - etc.
- Implement each type of agent
- Implement BFS search to guarantee the shortest path based on available knowledge

## Stealth Assessment
- Design rule based system to infer knowledge concepts from logs
- Include explainable output that describes what rule was used to detect the concept.

## Testing
- Create a framework to test an agent against an environment scenario, gather the logs, and produce a set of knowledge concepts the agent knows
- Test each agent against each environment scenario, ensuring performance meets expectations
- Test the rule based system for knowledge concepts for accuracy
- Develop human testing environment for demonstration
