from . import *

# Killer Blow
def GetAbilities():
    def strike(effect, message):
        amount = ChooseAmount(effect.GetInitiator(), 5, "damage")
        target = effect.targets[0]
        effect.this.DealDamage(effect.targets, amount, effect)
        if target.IsDefeated() or not target.IsInPlay():
            ShuffleNinja(effect)
    return [AttackEvent(strike)]
