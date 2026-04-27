class Tile:
    # represents one square on the environment map

    #name and id identify the tile for functionality
    #image is exactly 9 characters - 3x3 tile on the map
    def __init__(self, name: str, tileId: int, image: str):
        self.name: str = name
        self.tileId: int = tileId
        self.image: str = image

        #boolean, False if you can walk on it
        self.collision = False
        #returns the new agent state after passing this tile
        self.stateChange = None
        
    #a function that does different things deppending on users state
    #nothing by default
    def condBehave(self, state):
        return

    #to easily print lines we will print the top row of each tile first
    #followed by other rows. Rows are separated for printing

    def getImage(self):
        return self.image[:3], self.image[3:6], self.image[6:9]

    def getName(self):
        return self.name
    def getId(self):
        return self.tileId

#Use subclasses to represent different possible tile types
class EmptyTile(Tile):
    def __init__(self):
        super().__init__("empty", 0, "         ")

class PersonTile(Tile):
    def __init__(self):
        name = "person"
        tileId = 1
        image = "_0_!|!/ \\"
        super().__init__(name, tileId, image)

class GoalTile(Tile):
    def __init__(self):
        name = "goal"
        tileId = 2
        image = "<|  | _|_"
        super().__init__(name, tileId, image)

        #if you reach the goal you win
        self.stateChange = "win!"

class DrillTile(Tile):
    def __init__(self):
        name = "drill"
        tileId = 3
        image = " ^ [_] U "
        super().__init__(name, tileId, image)

        #pick up the drill
        self.stateChange = "drill"

    def condBehave(self, state):
        return "picked up drill"

class RockTile(Tile):
    def __init__(self):
        name = "rock"
        tileId = 4 
        image = "/­\\| |\\_/"
        super().__init__(name, tileId, image)

        #cannot walk through a rock
        self.collision = True

    #if you have a drill you can drill through the rock
    def condBehave(self, state):
        if state == "drill":
            self.collision = False
            return "drilled through a rock"
        if state == "dynamite":
            self.collision = False
            self.stateChange = "" #dynamite is used, return to default state
            return "blasted through a rock"
        else: 
            return "bumped a rock"

class WallTile(Tile):
    def __init__(self):
        name = "wall"
        tileId = 5
        image = "___|X|___"
        super().__init__(name, tileId, image)

        #cannot walk through walls
        self.collision = True

    def condBehave(self, state):
        return "bumped a wall"

class DynamiteTile(Tile):
    def __init__(self):
        name = "dynamite"
        tileId = 6
        image = " | [ ][_]"
        super().__init__(name, tileId, image)

        self.stateChange = "dynamite"

    def condBehave(self, state):
        return "picked up dynamite"

class CountdownTile(Tile):
    def __init__(self):
        name = "countdown"
        tileId = 7
        self.count = 3
        image = f"\\ / {self.count} / \\"
        super().__init__(name,tileId,image)
        self.collision = True

    def condBehave(self,state):
        if self.count > 1:
            self.count -=1
            self.image = f"\\ / {self.count} / \\" 
            return "reudced count to " + str(self.count)
        else:
            self.collision = False
            return "countdown exhausted, tile is passable"

class ReverseTile(Tile):
    def __init__(self):
        name = "reverse"
        tileId = 8
        image = "<--| |-->"
        super().__init__(name,tileId,image)

        self.stateChange = "reverse"

    def condBehave(self, state):
        return "control reversed"

class UnknownTile(Tile):
    def __init__(self):
        name = "unknown"
        tileId = -1
        image = "    ?    "
        super().__init__(name,tileId,image)

        

class PitTile(Tile):
    '''
    A pit the agent must avoid. Stepping into it sets state to "loss" and ends
    the run. The agent must learn to route around pits — competency: pit avoidance.
    ASCII art: a hole in the ground.
    '''
    def __init__(self):
        name = "pit"
        tileId = 9
        image = "\\  /|  |/  \\"
        # trim/pad to exactly 9 chars
        image = "\\ /|  |/ \\"
        super().__init__(name, tileId, image)
        # passable (agent can walk in) but triggers loss
        self.stateChange = "loss"

    def condBehave(self, state):
        return "fell into a pit"


class TeleportTile(Tile):
    '''
    A portal tile. Two TeleportTiles share a linked_coord — stepping on one
    instantly moves the agent to the other. The Environment.tryMove must handle
    the actual translation after detecting this tile type.

    Competency: understanding that stepping on a portal moves you elsewhere.
    Without that knowledge, an agent will treat it as an unknown and avoid it,
    missing a potential shortcut (or walking into danger on the far side).

    linked_coord is set by the Environment after map construction, not here.
    '''
    def __init__(self):
        name = "teleport"
        tileId = 10
        image = "(@)| |(@ )"
        image = "(@)| |(@)"
        super().__init__(name, tileId, image)
        # destination is set externally by the environment
        self.linked_coord = None

    def condBehave(self, state):
        return "entered teleport portal"


'''
brainstorm - other ideas for tiles
As it is there is no way to reconstruct a tile the agent walks over, once they
leave a tile it is set to empty. This keeps the environment fully observable as
otherwise you would not know what the agent is standing on until it moves.

IMPLEMENTED:
- Pit (id=9): instant loss if stepped on — tests pit avoidance competency
- Teleport (id=10): pair of portals that warp the agent — tests portal knowledge

'''

tileDict = {
    -1: UnknownTile,
    0:  EmptyTile,
    1:  PersonTile,
    2:  GoalTile,
    3:  DrillTile,
    4:  RockTile,
    5:  WallTile,
    6:  DynamiteTile,
    7:  CountdownTile,
    8:  ReverseTile,
    9:  PitTile,
    10: TeleportTile,
}