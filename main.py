from Environment import Environment
from Tile import *
from Agent import *

def main():
    #Observe the agents performance on some environment
    myAgent = DFSAgent()
    tileMap =  [
            [2,0,0,0,0,0,0],
            [0,5,4,4,0,0,0],
            [0,5,0,4,4,4,4],
            [0,5,0,3,0,0,0],
            [0,5,0,0,1,0,0],
            [0,5,0,0,0,0,0],
            [0,0,0,0,0,0,0],
        ]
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
