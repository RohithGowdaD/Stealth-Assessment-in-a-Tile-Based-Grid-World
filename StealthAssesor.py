# Stealth Assessor
# Input is a environment file name and nested list of logs (may create helper function to process)
# output is a Dictionary of competence probabilities
from main import textToMap


#convert envFile name to id map and check for testable comps
def getTestableComps(envFile, idToComp):
    testables = set(["oobCollision"])

    idMap = textToMap(envFile)

    for row in idMap:
        for num in row:
            if num in idToComp.keys():
                testables.add(idToComp[num])

    return testables

def getNumMoves(log):
    return  len([l for l in log if l.startswith("performed action:")])

def hasClearPath(idMap):
    #TODO: perfect agent with no tile knowledge tries to win to verify
    return True

def distToGoal(idMap):
    p1 = None
    p2 = None

    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == 1:
                p1 = (r,c)
            elif val == 2:
                p2 = (r,c)

    if not p1 or not p2:
        return 0

    Xdistance = abs(p1[0] - p2[0]) 
    Ydistance = abs(p1[1] - p2[1])
    return Xdistance, Ydistance

def wanderTileOdds(tileId,idMap,startX,startY,numMoves):
    tileLocs = []
    
    #Find all locations of the tile
    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == tileId:
                tileLocs.append((r,c))

    possibleMoves = range(1,numMoves + 1)

    total = 0

    for l in possibleMoves:
        for r in possibleMoves:
            for u in possibleMoves:
                for d in possibleMoves:
                    endDest = (startX +l -r, startY + d - u)
                    if sum([l,u,d,r]) == numMoves and endDest in tileLocs:
                        total += math.factorial(numMoves) / (math.factorial(l) + math.factorial(r) + math.factorial(u) + math.factorial(d))
    
    odds = total / (4**numMoves)

    return odds


def updatePathComp(comps,log,idMap):
    #Evidence of pathfinding is how unlikely movement was
    numMoves = getNumMoves(log)

    #if the agent timed out...
    if numMoves >= 99:
        #if clear path agent likely can't path
        if hasClearPath(idMap):
            comps["path"] = 0.01
            return comps
        else:
            #otherwise blame the obstacles, no new evidence
            return comps
    #if agent reached the goal, calc odds of its path
    startX, startY = 0,0
    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == 1:
                startX, startY = r, c


    evidenceProb = wanderTileOdds(2,idMap,startX,startY,numMoves)

    #pessimistic success odds
    successGivenPath = 0.9

    #calculate new path prior
    probPath = (successGivenPath * comps["path"]) / ((successGivenPath * comps["path"]) + (evidenceProb * (1-comps["path"])))

    if probPath == 1:
        probPath -= 0.0001 #round out for uncertainty

    #update prior and return
    comps["path"] = probPath
    
    return comps

def hasOobCollision(log):
    for l in log:
        if l == "oob collision caused bump":
            return True
    return False

def updateOobComp(comps,log,idMap):
    #if logs contain no oobCollision no change
    if not hasOobCollision(log):
        return comps
    else:
    #intelligent agent would not go oob
        comps['oobCollision'] = 0.001
        return comps
        # more refined method, WIP
        '''
        #find agent starting point
        pAgent = (0,0)
        for r, row in enumerate(idMap):
            for c, val in enumerate(row):
                if val == 1:
                    pAgent = (r, c)
        #odds a random agent will go oob from this point in the number of moves
        nMoves = 0
        for l in log:
            nMoves += 1
            if l == "oob collision caused bump":
                break

        total = 0
        
        possibleMoves = range(1,nMoves+1)
        for l in possibleMoves:
            for u in possibleMoves:
                for d in possibleMoves:
                    for r in possibleMoves:
                        xCoord = pAgent[0] - r + l
                        yCoord = pAgent[1] - u + d
                        if sum([l,u,d,r]) == nMoves and (xCoord > 6 or xCoord < 0 or yCoord > 6 or yCoord < 0):
                            total += math.factorial(nMoves) / (math.factorial(l) + math.factorial(r) + math.factorial(u) + math.factorial(d))


        probRandCollision = total / (4**nMoves)

        # probability of this outcome knowing oob rule
        agentMistake = 0.1
        comps['oobCollision'] = (agentMistake * comps['oobCollision']) / ((agentMistake*comps['oobCollision']) + ((1 - comps['oobCollision'])*probRandCollision))
        '''

        return comps

def updateRockCollisionComp(comps,log,idMap):
    for l in log:
        if l == "bumped a rock":
            comps["rockCollision"] = 0.01

    return comps

def updateDrillComp(comps, log, idMap):
    #TODO: assumes drill is always on the gold path if it exists

    #How many moves to pick up the drill?
    drillMoves = 0
    rockMoves = 0

    tempMoves = 0
    for l in log:
        if l.startswith("performed action:"):
            tempMoves += 1
        if l == "picked up drill":
            drillMoves = tempMoves
            tempMoves = 0
        if l == "drilled through a rock":
            rockMoves = tempMoves
            break

    if drillMoves == 0 or rockMoves == 0:
        comps['drill'] = 0.01
        return comps

    # probability of wandering into a rock after getting the drill
    startX, startY = 0,0
    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == 3:
                startX, startY = r, c
    wanderRock = wanderTileOdds(4,idMap,startX,startY,rockMoves)
    
    prior = comps['drill']

    probDrill = 0.9 * prior / ((0.9*prior) + ((1-prior) * wanderRock))

    if probDrill == 1:
        probDrill -= 0.01

    comps['drill'] = probDrill

    return comps
    



def performAssessment(envFiles,logs):
    #prior probabilities of competencies
    comps = {
        "path" : 0.5,
        "rockCollision":0.5,
        "drill":0.5,
        "blast":0.5,
        "wallCollision":0.5,
        "oobCollision":0.5,
        "countdown":0.5,
        "reverseMovement":0.5,
        "teleport" : 0.5,
        "pit" : 0.5,
        "switch" : 0.5,
        "ice" : 0.5,
        "speedup" : 0.5
    }

    #mapping tile ids to the competencies they can be used to test
    idToComp={
        2:"path",
        3:"drill",
        4:"rockCollision",
        5:"wallCollision",
        6:"blast",
        7:"countdown",
        8:"reverseMovement",
    }

    compToFuncs = {
            "path":[updatePathComp],
            "oobCollision":[updateOobComp],
            "drill":[updateDrillComp],
            "rockCollision":[updateRockCollisionComp],
            }

    for i,fname in enumerate(envFiles):
        idMap = textToMap(fname)
        testable = getTestableComps(fname, idToComp)
        for comp in testable:
            for func in compToFuncs[comp]:
                # run the update function to get the new prior
                print("Testing for",comp)
                comps = func(comps, logs[i], idMap)
                print(comps)



    return comps

def printComps(comps):
    print("Competencies:\n")
    for k in comps.keys():
        print(k,":",comps[k])


def main():
    print("hello stealth assessment!")
    log = ["performed action: l", "performed action: u", "picked up drill", "performed action: u", "drilled through a rock"] + ["performed action: u"]*2 + ["performed action:r"]
    logs = [log]

    finalComps = performAssessment(['tileMaps/env_7.txt'],logs)

    printComps(finalComps)

   
    

if __name__ == "__main__":
    main()
