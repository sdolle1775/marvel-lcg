from . import *

# Chain Reaction
def GetAbilities():
    def chain(effect, message):
        hit = []
        def strike(targets):
            target = targets[0]
            hit.append(target)
            effect.this.DealDamage(targets, 3 if len(hit) == 3 else 2, effect)
            if len(hit) < 3 and (target.IsDefeated() or not target.IsInPlay()):
                ChooseEnemy(effect, strike, hit)
        strike(effect.targets)
    return [AttackEvent(chain)]
