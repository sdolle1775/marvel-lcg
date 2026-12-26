from . import *

# Chain Reaction
def GetAbilities():
    def chain(effect, message):
        hit = []
        def strike(targets):
            target = targets[0]
            hit.append(target)
            defeated = AttackDefeatedTarget(effect, targets, 3 if len(hit) == 3 else 2)
            if len(hit) < 3 and defeated:
                ChooseEnemy(effect, strike, hit)
        strike(effect.targets)
    return [AttackEvent(chain)]
