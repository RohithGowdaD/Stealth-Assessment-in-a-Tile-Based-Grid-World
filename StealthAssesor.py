# Stealth Assessor
# Input is a environment file name and nested list of logs (may create helper function to process)
# output is a Dictionary of competence probabilities
from main import textToMap
import math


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

def findStart(idMap, tileId):
    startX, startY = 0,0
    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == tileId:
                startX, startY = r, c

    return startX, startY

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

def hitTileOdds(tileId,idMap,startX,startY,numMoves):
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
                    if sum([l,u,d,r]) <= numMoves and endDest in tileLocs:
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
        probPath -= 0.01 #round out for uncertainty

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
        comps['oobCollision'] = 0.1
        return comps
        # more refined method, WIP

        return comps

def updateRockCollisionComp(comps,log,idMap):
    for l in log:
        if l == "bumped a rock":
            comps["rockCollision"] = 0.1
            return comps
    
    #Find odds of no collision if you don't know
    startX, startY = findStart(idMap, 1)
    numMoves = getNumMoves(log)
    oddsNoCollision = wanderTileOdds(2,idMap,startX,startY,numMoves)

    prior = comps["rockCollision"]

    pHasRockComp = (0.9 * prior) / ((0.9*prior)+((1-prior) * oddsNoCollision))

    if pHasRockComp == 1:
        pHasRockComp -= 0.01

    comps["rockCollision"] = pHasRockComp

    return comps

def updateWallCollisionComp(comps,log,idMap):
    for l in log:
        if l == "bumped a wall":
            comps["wallCollision"] = 0.1
            return comps
    
    #Find odds of no collision if you don't know
    startX, startY = findStart(idMap, 1)
    numMoves = getNumMoves(log)
    oddsNoCollision = wanderTileOdds(2,idMap,startX,startY,numMoves)

    prior = comps["wallCollision"]

    pHasComp = (0.9 * prior) / ((0.9*prior)+((1-prior) * oddsNoCollision))

    if pHasComp == 1:
        pHasComp -= 0.01

    comps["wallCollision"] = pHasComp
    return comps

def updateDrillComp(comps, log, idMap):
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
    

def updateBlastComp(comps, log, idMap):
    #How many moves to pick up the dynamite?
    dynamiteMoves = 0
    rockMoves = 0

    tempMoves = 0
    logLines = 0
    for l in log:
        if l.startswith("performed action:"):
            tempMoves += 1
        if l == "picked up dynamite":
            dynamiteMoves = tempMoves
            tempMoves = 0
        if l == "blasted through a rock":
            rockMoves = tempMoves
            break
        logLines += 1

    if dynamiteMoves == 0 or rockMoves == 0:
        comps['blast'] = 0.01
        return comps

    #case that you try to use dynamite like a drill
    if "bumped a rock" in log[logLines:]:
        comps['blast'] = 0.01
        return comps

    # probability of wandering into a rock after getting the dynamite
    startX, startY = 0,0
    for r, row in enumerate(idMap):
        for c, val in enumerate(row):
            if val == 6:
                startX, startY = r, c
    wanderRock = wanderTileOdds(4,idMap,startX,startY,rockMoves)
    
    prior = comps['blast']

    prob = 0.9 * prior / ((0.9*prior) + ((1-prior) * wanderRock))

    if prob == 1:
        prob -= 0.01

    comps['blast'] = prob

    return comps

def updateCountdownComp(comps, log, idMap):
    bump1 = 0
    bump2 = 0
    exhaust = 0
    tempMoves = 0

    for l in log:
        if l.startswith("performed action:"):
            tempMoves += 1
        if l.startswith("reduced count to"):
            if bump1 > 0:
                bump2 = tempMoves
            else:
                bump1 = tempMoves
            tempMoves = 0
        if l.startswith("countdown exhausted"):
            exhaust = tempMoves
            break
    if exhaust == 0:
        comps['countdown'] = 0.01
        return comps

    startX, startY = findStart(idMap,1) 

    bumpX, bumpY = findStart(idMap,8)

    bumpY -= 1

    randomExhaust = wanderTileOdds(8,idMap,startX,startY,bump1) * wanderTileOdds(8,idMap,bumpX,bumpY,bump2-bump1) * wanderTileOdds(8,idMap,bumpX,bumpY,exhaust - bump2)

    prior = comps['countdown']

    posterior = 0.9*prior / ((0.9*prior) + (1-prior)*randomExhaust)

    if posterior == 1:
        posterior -= 0.01

    comps['countdown'] = posterior

    return comps

def updateReverseComp(comps,log,idMap):
    afterReversal = 0
    reverseOccured = False

    for l in log:
        if reverseOccured and l.startswith("performed action"):
            afterReversal += 1
        if l.startswith("control reversed"):
            reverseOccured = True

    if not reverseOccured:
        comps['reverseMovement'] = 0.01
        return comps
    
    startX, startY = findStart(idMap, 8)

    randomGold = hitTileOdds(2,idMap,startX,startY,afterReversal)

    prior = comps['reverseMovement']

    posterior = (0.9*prior) / ((0.9*prior)+((1-prior)*randomGold))

    if posterior == 1:
        posterior -= 0.01 

    comps['reverseMovement'] = posterior

    return comps

def updatePitComp(comps,log,idMap):
    for l in log:
        if l.startswith("fell into a pit"):
            comps['pit'] = 0.1
            return comps
    numMoves = getNumMoves(log)

    #prop of randomly not hitting the pit
    startX, startY = findStart(idMap, 1)

    randomAvoid = 1 - hitTileOdds(9, idMap,startX,startY,numMoves)
    prior = comps['pit']

    posterior = (0.9*prior) / ((0.9*prior) + ((1-prior) * randomAvoid))

    if posterior == 1:
        posterior -= 0.01

    comps['pit'] = posterior
    return comps
    

def updateTeleportComp(comps,log,idMap):
    # assumes teleport is necessary / optimal
    tpMoves = 0
    hasTp = False
    for l in log:
        if l.startswith("performed action"):
            tpMoves += 1
        if l == "entered teleport portal":
            hasTp = True
            break
    if not hasTp:
        comps['teleport'] = 0.1
        return comps

    startX, startY = findStart(idMap, 1)

    randomTp = hitTileOdds(10,idMap,startX,startY,tpMoves)

    prior = comps['teleport']

    posterior = (0.9*prior) / ((0.9*prior) + ((1-prior)*randomTp))

    if posterior ==1:
        posterior -= 0.01

    comps['teleport'] = posterior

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
        9:"pit",
        10:"teleport"
    }

    compToFuncs = {
            "path":[updatePathComp],
            "oobCollision":[updateOobComp],
            "drill":[updateDrillComp],
            "rockCollision":[updateRockCollisionComp],
            "wallCollision":[updateWallCollisionComp],
            "blast":[updateBlastComp],
            "countdown":[updateCountdownComp],
            "reverseMovement":[updateReverseComp],
            "pit":[updatePitComp],
            "teleport":[updateTeleportComp],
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
    u = "performed action: u"
    l = "performed action: l"
    d = "performed action: d"
    r = "performed action: r"

    #testing for 

    log = [l,l,l,l]

    logs = [log]

    finalComps = performAssessment(['tileMaps/env_14.txt'],logs)

    printComps(finalComps)

   
    

if __name__ == "__main__":
    main()
