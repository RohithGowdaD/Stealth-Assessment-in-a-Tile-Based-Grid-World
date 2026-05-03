from Tile import *
from Environment import Environment
import random
import copy
from collections import deque


class Agent:

    def chooseAction(self, Env):
        return random.choice(['u','d','l','r'])

    def predictState(self, action, Env):
        return Env

    def identify(self):
        return "random choice agent"


# ── DFS Agent (original) ────────────────────────────────────────────────────────

class DFSAgent(Agent):
    """Plans a full path using depth-first search before making any move.
    tileKnowledge controls which tiles the agent can reason about; unknown
    tiles are masked to -1 so the agent avoids paths through them.

    Uses (coord, agentState, countdown_counts) as the visited key — bumps
    against countdown tiles count as distinct states so the agent can plan
    to bump the same tile multiple times.

    Uses copy.deepcopy for simulation so internal tile state (e.g.
    CountdownTile.count) is preserved across simulated moves.
    """

    def __init__(self, tileKnowledge):
        self.moveQueue = []
        self.tileKnowledge = tileKnowledge

    def identify(self):
        return "DFS total knowledge agent"

    def chooseAction(self, Env):
        if len(self.moveQueue) > 0:
            move = self.moveQueue[0]
            self.moveQueue = self.moveQueue[1:]
            return move
        startEnv = self._applyKnowledge(Env)
        res = self.DFS(startEnv, {self._stateKey(startEnv)})
        if res is None:
            return random.choice(['u','d','l','r'])
        self.moveQueue = res[1:]
        return res[0]

    def _applyKnowledge(self, Env):
        """Deepcopy and mask unknown tiles in-place."""
        newEnv = copy.deepcopy(Env)
        newEnv.logger = None
        newEnv.logging = False
        for i, row in enumerate(newEnv.tileMap):
            for j, tile in enumerate(row):
                if tile.tileId not in self.tileKnowledge:
                    newEnv.tileMap[i][j] = UnknownTile()
        return newEnv

    def _stateKey(self, Env):
        """Visited key includes countdown counts so bumps are not pruned."""
        counts = tuple(
            tile.count
            for row in Env.getMap()
            for tile in row
            if hasattr(tile, 'count')
        )
        return (tuple(Env.agentCoordinates), Env.agentState, counts)

    def DFS(self, Env, visitedKeys):
        possibleMoves = {'u','d','l','r'}
        moveResults = []
        for move in possibleMoves:
            moveRes = self.predictState(move, Env)
            if moveRes is None:
                continue
            key = self._stateKey(moveRes)
            if key in visitedKeys:
                continue
            moveValue = self.evaluateState(moveRes)
            moveResults.append((move, moveValue, moveRes, key))
        moveResults.sort(key=lambda x: x[1])

        for mR in moveResults:
            if mR[2].agentState == "win!":
                return [mR[0]]
            searchRes = self.DFS(mR[2], visitedKeys | {mR[3]})
            if searchRes:
                return [mR[0]] + searchRes
        return None

    def predictState(self, action, Env):
        """Deepcopy preserves CountdownTile.count across simulated moves."""
        newEnv = copy.deepcopy(Env)
        newEnv.logger = None
        newEnv.logging = False
        newEnv.performAction(action)
        if newEnv.unknownEncountered:
            return None
        return newEnv

    def evaluateState(self, Env):
        if Env.agentState == "win!":
            return 0
        tileMap = []
        for l in Env.getMap():
            tileMap.append([x.getId() for x in l])
        goalCoord = None
        personCoord = None
        for i, row in enumerate(tileMap):
            for j, val in enumerate(row):
                if val == 2:
                    goalCoord = [i, j]
                if val == 1:
                    personCoord = [i, j]
                if goalCoord and personCoord:
                    break
        if goalCoord is None or personCoord is None:
            return 0
        return abs(goalCoord[0] - personCoord[0]) + abs(goalCoord[1] - personCoord[1])


# ── BFS Agent ───────────────────────────────────────────────────────────────────

class BFSAgent(Agent):
    """Guarantees the shortest path using breadth-first search.

    Key differences from DFSAgent:
    - BFS explores level-by-level so the first path found is always shortest.
    - Uses deepcopy instead of recreating from idMap, which preserves
      tile internal state (e.g. CountdownTile.count). This means countdown
      tiles work correctly — the agent can plan to bump them 3 times.
    - State key includes countdown counts so bumping the same tile in
      different count states is treated as distinct, preventing early pruning.
    """

    def __init__(self, tileKnowledge):
        self.moveQueue = []
        self.tileKnowledge = tileKnowledge

    def identify(self):
        return "BFS agent"

    def chooseAction(self, Env):
        if self.moveQueue:
            move = self.moveQueue[0]
            self.moveQueue = self.moveQueue[1:]
            return move
        path = self._BFS(Env)
        if path:
            self.moveQueue = path[1:]
            return path[0]
        return random.choice(['u','d','l','r'])

    def _applyKnowledge(self, Env):
        """Deepcopy the environment and mask unknown tiles in-place."""
        newEnv = copy.deepcopy(Env)
        newEnv.logger = None
        newEnv.logging = False
        for i, row in enumerate(newEnv.tileMap):
            for j, tile in enumerate(row):
                if tile.tileId not in self.tileKnowledge:
                    newEnv.tileMap[i][j] = UnknownTile()
        return newEnv

    def _simulate(self, action, Env):
        """Deepcopy preserves CountdownTile.count across simulation steps."""
        newEnv = copy.deepcopy(Env)
        newEnv.logger = None
        newEnv.logging = False
        newEnv.performAction(action)
        if newEnv.unknownEncountered:
            return None
        return newEnv

    def _stateKey(self, Env):
        """Include countdown counts in key so bumps are not pruned early."""
        counts = tuple(
            tile.count
            for row in Env.getMap()
            for tile in row
            if hasattr(tile, 'count')
        )
        return (tuple(Env.agentCoordinates), Env.agentState, counts)

    def _BFS(self, Env):
        startEnv = self._applyKnowledge(Env)
        queue = deque([(startEnv, [])])
        visited = {self._stateKey(startEnv)}

        while queue:
            currentEnv, path = queue.popleft()
            for move in ['u', 'd', 'l', 'r']:
                nextEnv = self._simulate(move, currentEnv)
                if nextEnv is None:
                    continue
                if nextEnv.agentState == "win!":
                    return path + [move]
                key = self._stateKey(nextEnv)
                if key not in visited:
                    visited.add(key)
                    queue.append((nextEnv, path + [move]))
        return None


# ── Rule-Based Agent ────────────────────────────────────────────────────────────

# Maps human-readable rule names to the tile IDs involved in that rule.
# Knowing a rule means the agent can reason about both sides of the interaction.
RULE_TILE_MAP = {
    "drill_rock":    [3, 4],   # drill removes rock collision
    "dynamite_rock": [6, 4],   # dynamite blasts through rock
    "countdown":     [7],      # countdown tile opens after 3 bumps
    "reverse":       [8],      # reverse tile flips movement direction
}

# Tiles every agent implicitly knows: empty, person, goal, wall
BASE_TILE_KNOWLEDGE = [0, 1, 2, 5]


class RuleBasedAgent(BFSAgent):
    """BFS agent whose knowledge is expressed as named rules rather than tile IDs.

    Pass a subset of rule names to simulate an agent with partial knowledge.
    Internally converts rules to tileKnowledge and delegates to BFSAgent.

    Examples
    --------
    RuleBasedAgent(["drill_rock"])                 # knows only drill-rock rule
    RuleBasedAgent(["drill_rock", "countdown"])    # knows two rules
    RuleBasedAgent(list(RULE_TILE_MAP.keys()))     # knows all rules
    RuleBasedAgent([])                             # knows no rules (avoids all specials)
    """

    def __init__(self, knownRules):
        self.knownRules = knownRules
        tileKnowledge = list(BASE_TILE_KNOWLEDGE)
        for rule in knownRules:
            tileKnowledge.extend(RULE_TILE_MAP.get(rule, []))
        super().__init__(list(set(tileKnowledge)))

    def identify(self):
        if self.knownRules:
            return f"rule based agent (knows: {', '.join(self.knownRules)})"
        return "rule based agent (no rules)"


# ── Case-Based Reasoning ────────────────────────────────────────────────────────

class MoveCase:
    """One case encoding what happens when the agent steps into a tile.

    Captures: (agentState, destTileId) -> (moved, newState)
    - agentState : agent state before the action
    - destTileId : tile ID of the destination cell
    - moved      : True if the agent successfully entered the tile, False if bumped
    - newState   : agent state after the action
    """

    def __init__(self, agentState, destTileId, moved, newState):
        self.agentState = agentState
        self.destTileId = destTileId
        self.moved = moved
        self.newState = newState

    def matches(self, agentState, destTileId):
        return self.agentState == agentState and self.destTileId == destTileId

    def __repr__(self):
        outcome = "moved" if self.moved else "bumped"
        return f"Case(state={self.agentState!r}, tile={self.destTileId}, {outcome}, newState={self.newState!r})"


# Complete library encoding every tile rule as cases.
# Give a CBRAgent a subset of these to simulate partial knowledge.
FULL_CASE_LIBRARY = [
    # ── empty tile (id=0) ──────────────────────────────────────────
    MoveCase("",         0, True,  ""),
    MoveCase("drill",    0, True,  "drill"),
    MoveCase("dynamite", 0, True,  "dynamite"),
    MoveCase("reverse",  0, True,  "reverse"),
    # ── goal tile (id=2) ───────────────────────────────────────────
    MoveCase("",         2, True,  "win!"),
    MoveCase("drill",    2, True,  "win!"),
    MoveCase("dynamite", 2, True,  "win!"),
    MoveCase("reverse",  2, True,  "win!"),
    # ── drill tile (id=3) ──────────────────────────────────────────
    MoveCase("",         3, True,  "drill"),
    MoveCase("drill",    3, True,  "drill"),
    MoveCase("dynamite", 3, True,  "drill"),
    # ── rock tile (id=4) ───────────────────────────────────────────
    MoveCase("",         4, False, ""),        # blocked without tool
    MoveCase("drill",    4, True,  "drill"),   # drill passes through
    MoveCase("dynamite", 4, True,  ""),        # dynamite blasts, loses state
    MoveCase("reverse",  4, False, "reverse"), # reversed but still blocked
    # ── wall tile (id=5) ───────────────────────────────────────────
    MoveCase("",         5, False, ""),
    MoveCase("drill",    5, False, "drill"),
    MoveCase("dynamite", 5, False, "dynamite"),
    MoveCase("reverse",  5, False, "reverse"),
    # ── dynamite tile (id=6) ───────────────────────────────────────
    MoveCase("",         6, True,  "dynamite"),
    MoveCase("drill",    6, True,  "dynamite"),
    # ── countdown tile (id=7) ──────────────────────────────────────
    MoveCase("",         7, False, ""),        # bumped, count decreases (env handles internally)
    MoveCase("drill",    7, False, "drill"),
    MoveCase("dynamite", 7, False, "dynamite"),
    # ── reverse tile (id=8) ────────────────────────────────────────
    MoveCase("",         8, True,  "reverse"),
    MoveCase("drill",    8, True,  "reverse"),
]


def _destCoord(action, coord, agentState):
    """Compute destination coordinate, respecting reverse state."""
    x, y = coord
    d = -1 if agentState == "reverse" else 1
    return {"u": [x, y - d], "d": [x, y + d],
            "l": [x - d, y], "r": [x + d, y]}[action]


class CBRAgent(Agent):
    """Plans using a case library instead of a full environment simulator.

    Instead of cloning the Environment and running its hardcoded rules,
    this agent consults its case library to predict what will happen when
    it steps onto a tile. BFS over these case-based predictions finds the
    shortest path the agent believes exists given its cases.

    Give it a subset of FULL_CASE_LIBRARY to simulate partial knowledge.
    Give it FULL_CASE_LIBRARY for a fully-knowledgeable CBR agent.
    """

    def __init__(self, caseLibrary):
        self.caseLibrary = list(caseLibrary)
        self.moveQueue = []

    def identify(self):
        return f"CBR agent ({len(self.caseLibrary)} cases)"

    def chooseAction(self, Env):
        if self.moveQueue:
            move = self.moveQueue[0]
            self.moveQueue = self.moveQueue[1:]
            return move
        path = self._BFS(Env)
        if path:
            self.moveQueue = path[1:]
            return path[0]
        return random.choice(['u','d','l','r'])

    def _lookupCase(self, agentState, destTileId):
        for case in self.caseLibrary:
            if case.matches(agentState, destTileId):
                return case
        return None

    def _simulateStep(self, action, coord, agentState, idMap):
        """One-step prediction using the case library.

        Returns (newCoord, newState, newIdMap) or None if outcome unknown.
        newIdMap is updated: old position cleared, new position set to person.
        """
        mapSize = len(idMap)
        dest = _destCoord(action, coord, agentState)
        dx, dy = dest
        if dx < 0 or dy < 0 or dx >= mapSize or dy >= mapSize:
            return coord, agentState, idMap  # out of bounds, stay

        destTileId = idMap[dy][dx]
        case = self._lookupCase(agentState, destTileId)
        if case is None:
            return None, None, None  # unknown outcome, skip this path

        if case.moved:
            newCoord = dest
            # update idMap: old cell becomes empty, new cell becomes person
            newIdMap = [list(row) for row in idMap]
            newIdMap[coord[1]][coord[0]] = 0
            newIdMap[dy][dx] = 1
        else:
            newCoord = coord
            newIdMap = idMap  # map unchanged on bump

        return newCoord, case.newState, newIdMap

    def _BFS(self, Env):
        idMap = Env.getIdMap()
        startCoord = list(Env.agentCoordinates)
        startState = Env.agentState

        def mapKey(m):
            return tuple(tuple(r) for r in m)

        startKey = (tuple(startCoord), startState, mapKey(idMap))
        queue = deque([(startCoord, startState, idMap, [])])
        visited = {startKey}

        while queue:
            coord, state, curMap, path = queue.popleft()
            for move in ['u', 'd', 'l', 'r']:
                newCoord, newState, newMap = self._simulateStep(move, coord, state, curMap)
                if newCoord is None:
                    continue
                if newState == "win!":
                    return path + [move]
                key = (tuple(newCoord), newState, mapKey(newMap))
                if key not in visited:
                    visited.add(key)
                    queue.append((newCoord, newState, newMap, path + [move]))
        return None


class LearningCBRAgent(CBRAgent):
    """CBR agent that starts with zero cases and learns from experience.

    Every time the real environment executes a move, call observeResult(Env)
    so the agent can record what actually happened and expand its case library.

    Over time the agent builds up cases and plans better routes. Early in a
    run it falls back to random moves when its case library cannot find a path.

    Usage in the main loop
    ----------------------
    while not done:
        action = agent.chooseAction(myEnv)
        myEnv.performAction(action)
        agent.observeResult(myEnv)       # <-- required for learning
        myEnv.showMap()
    """

    def __init__(self):
        super().__init__([])
        self._prevCoord = None
        self._prevState = None
        self._prevAction = None
        self._prevIdMap = None

    def identify(self):
        return f"learning CBR agent ({len(self.caseLibrary)} cases learned)"

    def chooseAction(self, Env):
        # snapshot current state before deciding
        self._prevCoord = list(Env.agentCoordinates)
        self._prevState = Env.agentState
        self._prevIdMap = Env.getIdMap()
        # replan every turn because case library may have grown
        self.moveQueue = []
        path = self._BFS(Env)
        if path:
            self._prevAction = path[0]
            self.moveQueue = path[1:]
            return path[0]
        self._prevAction = random.choice(['u','d','l','r'])
        return self._prevAction

    def observeResult(self, Env):
        """Record what actually happened after the last action as a new case."""
        if self._prevCoord is None or self._prevAction is None:
            return

        dest = _destCoord(self._prevAction, self._prevCoord, self._prevState)
        dx, dy = dest
        mapSize = len(self._prevIdMap)
        if dx < 0 or dy < 0 or dx >= mapSize or dy >= mapSize:
            return  # OOB move, nothing to learn

        destTileId = self._prevIdMap[dy][dx]
        moved = (list(Env.agentCoordinates) == dest)
        newState = Env.agentState

        # only add if we don't already have a case for this (state, tile) pair
        if not any(c.matches(self._prevState, destTileId) for c in self.caseLibrary):
            newCase = MoveCase(self._prevState, destTileId, moved, newState)
            self.caseLibrary.append(newCase)
