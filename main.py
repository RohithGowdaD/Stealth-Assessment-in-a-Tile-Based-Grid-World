from Environment import Environment
from Tile import *
from Agent import *

def textToMap(fname):
    with open(fname) as fh:
        lines = fh.readlines()
        
        tileMap = []
        
        for line in lines:
            if not line[0].isdigit():
                continue
            else:
                row = line.split(",")
                row = [int(n.strip()) for n in row]
                tileMap.append(row)
        #print("Tile map:\n",tileMap)
        fh.close()
        return tileMap

class Logger:
    #store run information for analysis
    def __init__(self, logFileName: str):
        self.fileName = logFileName
        with open(self.fileName, 'w') as fh:
            fh.write("Begin Log\n----------\n")
            fh.close()

    def log(self, logText: str):
        with open(self.fileName, 'a') as fh:
            fh.write(logText + "\n")
            fh.close()

def main():
    #Observe the agents performance on some environment
    logger = Logger('logs/env_1_test.txt')

    myAgent = DFSAgent(list(tileDict.keys())) #total knowledge agent
    agentName = myAgent.identify()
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


if __name__ == "__main__":
    main()
