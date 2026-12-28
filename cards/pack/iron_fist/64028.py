from . import *

# Crane Daughter
def GetAbilities():
    def boost(effect, message):
        def tuck():
            davos = Worlds.GetOnFieldMinions(effect, CardFinder(name="Davos"))
            if davos:
                davos[0].TuckCardUnderHere(effect.this, effect)
        message.AfterThisActivation(effect, tuck)

    return [
        AbilityFactory.WhenUnitBeDefeated(AbilityType.WhenDefeated, "This", ShuffleThisCardIntoEncounter),
        AbilityFactory.WhenCardBecomeBoost("This", boost),
    ]
