from typing import List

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
class emptyTile(Tile):
    def __init__(self):
        super().__init__("blank", 0, "         ")

class personTile(Tile):
    def __init__(self):
        name = "person"
        tileId = 1
        image = "_0_!|!/ \\"
        super().__init__(name, tileId, image)


if __name__ == "__main__":
    # test class implementation
    myTile = emptyTile()
    myTile2 = personTile()

    for tile in [myTile, myTile2]:
        print(tile.getName(), tile.getId())
        l1, l2, l3 = tile.getImage()
        print(l1, l2, l3, sep="\n")

