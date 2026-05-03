from typing import List
from Tile import *


class Environment:
    def __init__(self, idMap: List[List[int]], logger):
        self.logger = logger
        self.logging = True
        self.movesUsed = 0
        self.mapSize = 7
        self.unknownEncountered = False
        tileMap = []
        for l in idMap:
            row = []
            for tileId in l:
                tileClass = tileDict[tileId]
                row.append(tileClass())
            tileMap.append(row)
        self.tileMap = tileMap

        # Link teleport tile pairs: first two TeleportTiles found are paired together
        self._linkTeleportTiles()

        self.agentState = ""

        #Find the coordinates of the agent/person (id = 1) in the map
        self.agentCoordinates = [0,0]
        self.updateCoordinates()

        if self.logger:
            self.logger.log("environment created...")

    def _linkTeleportTiles(self):
        """Find all TeleportTile instances and link them in pairs."""
        portals = []
        for i, row in enumerate(self.tileMap):
            for j, tile in enumerate(row):
                if isinstance(tile, TeleportTile):
                    portals.append((tile, [j, i]))
        # link sequentially in pairs: (0,1), (2,3), etc.
        for k in range(0, len(portals) - 1, 2):
            tileA, coordA = portals[k]
            tileB, coordB = portals[k + 1]
            tileA.linked_coord = coordB
            tileB.linked_coord = coordA

    def setLogging(self, v:bool):
        self.logging = v

    def getIdMap(self):
        if self.unknownEncountered:
            return "?"
        idMap = []
        for l in self.tileMap:
            row = []
            for tile in l:
                row.append(tile.tileId)
            idMap.append(row)
        return idMap

    def updateCoordinates(self):
        for i,row in enumerate(self.tileMap):
            for j,val in enumerate([t.getId() for t in row]):
                if val == 1:
                    self.agentCoordinates = [j, i]
                    break

    def showMap(self):
        mapSize = self.mapSize 
        # ensure the map is 7x7
        if (len(self.tileMap) != mapSize) or (not all([len(x)==mapSize for x in self.tileMap])):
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
    
    def getMap(self):
        return self.tileMap

    #force agent to move to some location
    def translateAgent(self, newCoord):
        self.tileMap[self.agentCoordinates[1]][self.agentCoordinates[0]] = EmptyTile()
        self.tileMap[newCoord[1]][newCoord[0]] = PersonTile()
        self.updateCoordinates()

    def tryMove(self, newCoord):
        mapX = newCoord[1]
        mapY = newCoord[0]

        #bump if moving OOB
        if mapX < 0 or mapY < 0 or mapX >= self.mapSize or mapY >= self.mapSize:
            if self.logging:
                self.logger.log("oob collision caused bump")
            return

        destTile = self.tileMap[mapX][mapY]

        #if the tile is unknown, flag it for the planning agent and stop
        if destTile.tileId == -1:
            self.unknownEncountered = True
            return

        #if the tile has conditional behavior berform it
        result = destTile.condBehave(self.agentState)
        if self.logging and isinstance(result, str) :
            self.logger.log(result)

        if destTile.collision:
            #cannot go through collision
            if self.logging:
                self.logger.log("collision caused bump with" + destTile.name)
            return

        if isinstance(destTile.stateChange,str):
            self.agentState = destTile.stateChange

        self.translateAgent(newCoord)

        # If the agent just stepped on a teleport tile, warp to the linked coord
        if isinstance(destTile, TeleportTile) and destTile.linked_coord is not None:
            self.translateAgent(destTile.linked_coord)
            if self.logging:
                lx, ly = destTile.linked_coord
                self.logger.log(f"teleported to [{lx},{ly}]")


        

    def getGoalCoordinates(self):
        """Find the coordinates of the goal tile (id=2) in the map."""
        for i, row in enumerate(self.tileMap):
            for j, tile in enumerate(row):
                if tile.tileId == 2:
                    return [j, i]
        return None

    def getDistanceToGoal(self):
        """Manhattan distance from agent to goal. Returns -1 if goal not found."""
        goal = self.getGoalCoordinates()
        if goal is None:
            return -1
        return abs(self.agentCoordinates[0] - goal[0]) + abs(self.agentCoordinates[1] - goal[1])

    #all of the environment rules are encoded in this function
    def performAction(self, action: str):
        self.movesUsed += 1

        if self.logging:
            self.logger.log("performed action: " + action)

        #check valid action
        try:
            #action must be up down left right
            if action.lower() not in ["u","d","l","r"]:
                print("Invalid Action!")
                return
        except:
            print("Invalid Action type!")
            return

        agentX = self.agentCoordinates[0]
        agentY = self.agentCoordinates[1]

        moveDir = 1

        if self.agentState == 'reverse':
            moveDir = -1

        match action.lower():
            case "u":
                #move up
                self.tryMove([agentX, agentY-moveDir])
            case "d":
                #move down
                self.tryMove([agentX, agentY+moveDir])
            case "l":
                #move left
                self.tryMove([agentX-moveDir, agentY])
            case "r":
                #move right
                self.tryMove([agentX+moveDir, agentY])

        # Log post-action state: coordinates, distance to goal, agent state
        if self.logging:
            x, y = self.agentCoordinates
            dist = self.getDistanceToGoal()
            self.logger.log(f"coordinates: [{x},{y}]")
            self.logger.log(f"distance to goal: {dist}")
            self.logger.log(f"agent state: {self.agentState if self.agentState else 'default'}")



        

if __name__ == "__main__":
    # test class implementation
    l = [
            [2,0,0,0,0,0,0],
            [0,5,4,4,0,0,0],
            [0,5,0,4,4,4,4],
            [0,5,0,3,0,0,0],
            [0,5,0,0,1,0,0],
            [0,5,0,0,0,0,0],
            [0,0,0,0,0,0,0],
        ]
    myEnv = Environment(l, None)
    myEnv.setLogging(False)

    myEnv.showMap()

    moveList = ["l", "l", "l", "u", "u", "u", "u", "d" , "r", "u","u","u","l","l","l"]

    for m in moveList:
        myEnv.performAction(m)
        myEnv.showMap()