# test tile function
from main import textToMap, Logger
from Environment import Environment
from Tile import *
from Agent import *

def main():
    #Observe the agents performance on some environment
    logger = Logger('logs/partial_knowledge_test.txt')

    tileKnowledge = list(tileDict.keys())
    tileKnowledge.remove(3)

    myAgent = DFSAgent(tileKnowledge)
    agentName = myAgent.identify() + " (no drill knowledge)"
    print(agentName)
    logger.log("agent: " + agentName)

    mapFile = "tileMaps/env_1.txt"

    tileMap = textToMap(mapFile)
    logger.log("map:" + mapFile) 

    myEnv = Environment(tileMap, logger)

    logger.log("-----------")

    myEnv.showMap()

    #Continue choosing actinos until you win or run out of moves
    while myEnv.agentState != "win!" and myEnv.movesUsed < 100:
        action = myAgent.chooseAction(myEnv)
        myEnv.performAction(action)
        print("After performing", action)
        myEnv.showMap()

    print("\n\n~~~DONE~~~")



def main2():
    logger = Logger('logs/testLog.txt')
    mapFile = "tileMaps/env_1.txt"
    tileMap = textToMap(mapFile)
    myEnv = Environment(tileMap, logger)
    myEnv.showMap()

    actions = ['u','u','u','u','r','r','r','r']

    for action in actions:
        myEnv.performAction(action)
        print("After performing", action)
        myEnv.showMap()

    print("\n\n~~~DONE~~~")

if __name__ == "__main__":
    main()
