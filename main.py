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
        print("Tile map:\n",tileMap)
        fh.close()
        return tileMap

def main():
    #Observe the agents performance on some environment
    myAgent = DFSAgent()
    tileMap = textToMap("tileMaps/env_1.txt")

    myEnv = Environment(tileMap)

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
