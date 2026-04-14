# test tile function
from main import textToMap, Logger
from Environment import Environment

def main():
    logger = Logger('logs/testLog.txt')
    mapFile = "tileMaps/env_4.txt"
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
