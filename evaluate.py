"""End-to-end evaluation harness.

Runs every agent across every map, captures action logs in memory, feeds them
to the StealthAssessor, and compares inferred competencies against the
ground-truth knowledge each agent was constructed with. Produces a per-agent
confusion-matrix-style report and a summary accuracy table.
"""

import os
import random
from Environment import Environment
from Tile import tileDict
from Agent import (
    Agent, DFSAgent, BFSAgent, RuleBasedAgent,
    CBRAgent, LearningCBRAgent, FULL_CASE_LIBRARY,
)
from main import textToMap
from StealthAssesor import performAssessment


class MemoryLogger:
    """Logger that captures lines in a list instead of writing to disk."""
    def __init__(self):
        self.lines = []

    def log(self, text):
        self.lines.append(text)


COMPETENCIES = [
    "path", "rockCollision", "drill", "blast", "wallCollision",
    "oobCollision", "countdown", "reverseMovement", "teleport", "pit",
]


def makeAgents():
    """Return list of (name, agent_factory, ground_truth_competencies)."""
    allTiles = list(tileDict.keys())
    return [
        ("DFS-full", lambda: DFSAgent(allTiles),
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill",
             "blast", "countdown", "reverseMovement", "pit", "teleport"}),
        ("BFS-full", lambda: BFSAgent(allTiles),
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill",
             "blast", "countdown", "reverseMovement", "pit", "teleport"}),
        ("Rule-all", lambda: RuleBasedAgent(
            ["drill_rock", "dynamite_rock", "countdown", "reverse"]),
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill",
             "blast", "countdown", "reverseMovement"}),
        ("Rule-drill-only", lambda: RuleBasedAgent(["drill_rock"]),
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill"}),
        ("Rule-none", lambda: RuleBasedAgent([]),
            {"path", "rockCollision", "wallCollision", "oobCollision"}),
        ("CBR-full", lambda: CBRAgent(FULL_CASE_LIBRARY),
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill",
             "blast", "countdown", "reverseMovement"}),
        ("CBR-no-drill", lambda: CBRAgent(
            [c for c in FULL_CASE_LIBRARY if c.destTileId not in (3, 4)]),
            {"path", "wallCollision", "oobCollision", "blast", "countdown",
             "reverseMovement"}),
        ("Learning-CBR", LearningCBRAgent,
            {"path", "rockCollision", "wallCollision", "oobCollision", "drill",
             "blast", "countdown", "reverseMovement"}),
        ("Random", Agent,
            set()),
    ]


def runEpisode(agent, mapFile, maxMoves=100):
    """Run one episode, return the captured log lines."""
    logger = MemoryLogger()
    tileMap = textToMap(mapFile)
    env = Environment(tileMap, logger)

    while env.agentState != "win!" and env.movesUsed < maxMoves:
        try:
            action = agent.chooseAction(env)
        except (TypeError, IndexError):
            # agent failed to find a plan — fall back to random
            action = random.choice(['u', 'd', 'l', 'r'])
        if action is None:
            action = random.choice(['u', 'd', 'l', 'r'])
        env.performAction(action)
        if isinstance(agent, LearningCBRAgent):
            agent.observeResult(env)
        if env.tileMap == "?":
            break
        if env.agentState == "loss":
            break

    return logger.lines, env.agentState == "win!", env.movesUsed


def listEnvFiles():
    """Return sorted list of tilemap files."""
    base = "tileMaps"
    files = [f for f in os.listdir(base) if f.startswith("env_") and f.endswith(".txt")]
    files.sort(key=lambda f: int(f[len("env_"):-len(".txt")]))
    return [os.path.join(base, f) for f in files]


def classify(prob, lowThresh=0.3, highThresh=0.7):
    """Map a probability to KNOWN / UNKNOWN / UNCERTAIN."""
    if prob >= highThresh:
        return "KNOWN"
    if prob <= lowThresh:
        return "UNKNOWN"
    return "UNCERTAIN"


def evaluateAgent(agentName, agentFactory, truth, envFiles):
    """Run agent across all envs, assess, return (results dict, log summary)."""
    allLogs = []
    runSummary = []
    for envFile in envFiles:
        agent = agentFactory()
        logLines, won, moves = runEpisode(agent, envFile)
        allLogs.append(logLines)
        runSummary.append((envFile, won, moves))

    # Run the stealth assessor across all environment-log pairs
    inferred = performAssessmentSilent(envFiles, allLogs)

    # Compare inferred to ground-truth
    rows = []
    correct = 0
    total = 0
    for comp in COMPETENCIES:
        prob = inferred.get(comp, 0.5)
        verdict = classify(prob)
        actual = "KNOWN" if comp in truth else "UNKNOWN"
        # UNCERTAIN counts as half-credit
        if verdict == actual:
            outcome = "OK"
            correct += 1
        elif verdict == "UNCERTAIN":
            outcome = "UNSURE"
            correct += 0.5
        else:
            outcome = "WRONG"
        total += 1
        rows.append((comp, prob, verdict, actual, outcome))

    accuracy = correct / total if total else 0
    return rows, runSummary, accuracy


def performAssessmentSilent(envFiles, logs):
    """Wrap performAssessment without its print output."""
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return performAssessment(envFiles, logs)


def printAgentReport(name, rows, runSummary, accuracy):
    print(f"\n{'='*72}")
    print(f"Agent: {name}")
    print(f"{'='*72}")
    won = sum(1 for _, w, _ in runSummary if w)
    avgMoves = sum(m for _, _, m in runSummary) / len(runSummary)
    print(f"Episodes: {won}/{len(runSummary)} wins, avg moves = {avgMoves:.1f}")
    print(f"Competency accuracy: {accuracy*100:.1f}%")
    print(f"{'competency':<18}{'P(known)':>10}{'verdict':>12}{'truth':>10}{'outcome':>10}")
    print("-"*72)
    for comp, prob, verdict, actual, outcome in rows:
        print(f"{comp:<18}{prob:>10.3f}{verdict:>12}{actual:>10}{outcome:>10}")


def main():
    envFiles = listEnvFiles()
    print(f"Evaluating across {len(envFiles)} environments: {[os.path.basename(f) for f in envFiles]}")
    summary = []
    for name, factory, truth in makeAgents():
        rows, runSummary, accuracy = evaluateAgent(name, factory, truth, envFiles)
        printAgentReport(name, rows, runSummary, accuracy)
        won = sum(1 for _, w, _ in runSummary if w)
        summary.append((name, won, len(runSummary), accuracy))

    print(f"\n{'='*72}")
    print("OVERALL SUMMARY")
    print(f"{'='*72}")
    print(f"{'agent':<22}{'wins':>10}{'win-rate':>12}{'comp-accuracy':>18}")
    print("-"*72)
    for name, won, total, acc in summary:
        print(f"{name:<22}{won:>4}/{total:<5}{(won/total)*100:>10.1f}%{acc*100:>16.1f}%")


if __name__ == "__main__":
    main()
