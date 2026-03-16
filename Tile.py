

class Tile:
    # represents one square on the environment map

    #name and id identify the tile for functionality
    #image is exactly 9 characters - 3x3 tile on the map
    def __init__(self, name: str, tileId: int, image: str):
        self.name: str = name
        self.tileId: int = tileId
        self.image: str = image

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


tileDict = {
    0:EmptyTile,
    1:PersonTile
}
