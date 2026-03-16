from typing import List
from Tile import EmptyTile, PersonTile, tileDict

class Environment:
    #maps tile Ids to their classes

    def __init__(self, idMap: List[List[int]]):
        self.movesUsed = 0
        tileMap = []
        for l in idMap:
            row = []
            for tileId in l:
                tileClass = tileDict[tileId]
                row.append(tileClass())
            tileMap.append(row)
        self.tileMap = tileMap

        self.agentState = ""

        #Find the coordinates of the agent/person (id = 1) in the map
        self.agentCoordiantes = [0,0]
        for i,row in enumerate(idMap):
            for j,val in enumerate(row):
                if val == 1:
                    self.agentCoordinates = [j, i]
                    break

                

    def showMap(self):
        mapSize = 7
        # ensure the map is 7x7
        if (len(self.tileMap) != mapSize) or (not all([len(x)==mapSize for x in self.tileMap])):
            print("Map size out of bounds")
            return

        #if map is the correct size
        mapStr = f"State:{self.agentState},Moves Used:{self.movesUsed}, Coordinates[{self.agentCoordinates[0]},{self.agentCoordinates[1]}]\n" 

        rowBorder = " " + "-"*29 + "\n"
        mapStr += rowBorder

        for i,row in enumerate(self.tileMap):
            l1 = " |"
            l2 = str(i) +"|"
            l3 = " |"
            for tile in row:
                i1, i2, i3 = tile.getImage()
                l1 += i1 + "|"
                l2 += i2 + "|"
                l3 += i3 + "|"
            mapStr += l1 + "\n" + l2 + "\n" + l3 + "\n" + rowBorder
        mapStr += "   0   1   2   3   4   5   6\n"
        
        print(mapStr)
        

if __name__ == "__main__":
    # test class implementation
    l = [
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,0,1,0,0],
            [0,0,0,0,0,0,0],
        ]
    myEnv = Environment(l)

    myEnv.showMap()
    print(myEnv.agentCoordinates)
