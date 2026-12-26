from . import *

# Misdirect
def GetAbilities():
    def reveal(effect, message):
        player = message.GetToPlayer()
        target = player.AskChooseFace(Worlds.GetPlayersIdentities(effect), effect)
        if target:
            effect.this.HealthUnits([target], 4, effect)
        ThisCardGainSurge(effect)
    return [
        AbilityFactory.WhenCardRevealed(AbilityType.WhenRevealed, "This", reveal),
        AbilityFactory.WhenCardBecomeBoost("This",
            lambda effect, message: Faces.GiveStatus(effect.targets, "Stunned", effect)).SetTarget(Enemy, canbe_stunned=True),
    ]
