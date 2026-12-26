from . import *

# Killer Blow
def GetAbilities():
    def strike(effect, message):
        amount = ChooseAmount(effect.GetInitiator(), 5, "damage")
        if AttackDefeatedTarget(effect, effect.targets, amount):
            ShuffleNinja(effect)
    return [AttackEvent(strike)]
