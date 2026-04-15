from Tile import *
from Environment import Environment
import random
import copy

class Agent:

    #given the current environment decide which action to take
    def chooseAction(self, Env):
        return random.choice(['u','d','l','r'])

    #given some env predict the outcome of an action
    def predictState(self, action, Env):
        return Env

    #declar what type of agent you are
    def identify(self):
        return "random choice agent"

#use depth first search to explore move options to find optimal path to the goal
class DFSAgent(Agent):
    def __init__(self, tileKnowledge):
        self.moveQueue = []
        #tile knowledge is list of ids of tiles the agent knows the rules for
        self.tileKnowledge = tileKnowledge 

    def identify(self):
        return "DFS total knowledge agent"

    def chooseAction(self, Env):
        #agent thinks it has total knowlede and its plan will work
        if len(self.moveQueue) > 0:
            move = self.moveQueue[0]
            self.moveQueue = self.moveQueue[1:]
            return move
        #else search+plan and populate the queue
        res = self.DFS(Env, [Env.agentCoordinates])
        self.moveQueue = res[1:] #all but the first move we are doing
        return res[0]
        
    #helper functino for recursion
    def DFS(self, Env, locHistory):

        possibleMoves = {'u','d','l','r'} 

        #place moves in order of how close they bring you to the goal
        moveResults = []
        for move in possibleMoves:
            moveRes = self.predictState(move, Env)
            
            if moveRes.tileMap == "?":
                continue #TODO - could include probabilistic exploration
            #don't retrace steps
            #TODO - this will not work for the countdown tile must use BFS/A* for perfect performance
            if moveRes.agentCoordinates in locHistory:
                continue
            moveValue = self.evaluateState(moveRes)
            moveResults.append((move,moveValue, moveRes))
        #sort low to high value, value = distance from goal -> 0 is best
        moveResults.sort(key=lambda x: x[1])

        #search through results in order to find a path to the goal
        for mR in moveResults:
            if mR[2].agentState == "win!":
                #found a move to get directly to the goal
                return [mR[0]]

            searchRes = self.DFS(mR[2], locHistory+[mR[2].agentCoordinates])
            if searchRes:
                return [mR[0]] + searchRes


        #if none of the states return a solution backtrack
        return None

    #given a state and an action use knowledge to predict the result
    def predictState(self, action, Env):
        #get the actual state to simulate perfect judgement
        tileMap = Env.getIdMap()
        # mark unknown tiles as unknown
        revisedTileMap = [[-1 if val not in self.tileKnowledge  else val for val in row] for row in tileMap]

        newEnv = Environment(revisedTileMap, None)
        newEnv.setLogging(False) #test actions do not need to be logged
        newEnv.performAction(action)
        return newEnv
        


    def evaluateState(self, Env):
        if Env.agentState == "win!":
            #doesn't get better than that
            return 0
        #else
        #manhattan distance from agent to goal
        #convert map to ids
        tileMap = []
        for l in Env.getMap():
            tileMap.append([x.getId() for x in l])
        #find the goal tile and person tile
        goalCoord = None 
        personCoord = None
        for i,row in enumerate(tileMap):
            for j,val in enumerate(row):
                if val == 2:
                    goalCoord = [i, j]
                if val == 1:
                    personCoord = [i, j]
                if goalCoord and personCoord:
                    break
        return abs(goalCoord[0] - personCoord[0]) + abs(goalCoord[1] - personCoord[1])


        



