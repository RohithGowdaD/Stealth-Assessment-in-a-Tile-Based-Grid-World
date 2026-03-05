# TODO

## Developing Environment
- Andrew uploads existing framework for updating state based on inputs
- Determine all the features that will be included
- implement rule based logic for each feature
- desing scenarios for each rule that...
    - do not involve the rule in any solution
    - invovle the rule in the optimal solution, but have alternatives
    - involve the rule in every solution
- logging system

## Agents
- Andrew uploads existing framework for an agent acting on the environment
- Determine what types of agents we will make (based on env. features)
    - random
    - rule based (knowing subset of rules)
    - rule based (full rules)
    - rule based (no rules, learning)
    - case based (subset of cases)
    - case based (no cases, learning)
    - rule based (total perfect knowledge)
    - etc.
- Implement each type of agent

## Stealth Assessment
- Design rule based system to infer knowledge concepts from logs
- Include explainable output that describes what rule was used to detect the concept.

## Testing
- Create a framework to test an agent against an environment scenario, gather the logs, and produce a set of knowledge concepts the agent knows
- Test each agent against each environment scenario, ensuring performance meets expectations
- Test the rule based system for knowledge concepts for accuracy
- Develop human testing environment for demonstration
