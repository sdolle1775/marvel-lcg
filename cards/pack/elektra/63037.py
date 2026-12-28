from . import *

# Sabotage
def GetAbilities():
    def reveal(effect, message):
        scheme = Worlds.FindMainScheme(effect)
        if scheme:
            effect.this.RemoveThreatFromSchemes([scheme], 3, effect)
        ThisCardGainSurge(effect)
    return [
        AbilityFactory.WhenCardRevealed(AbilityType.WhenRevealed, "This", reveal),
        AbilityFactory.WhenCardBecomeBoost("This",
            lambda effect, message: Faces.GiveStatus(effect.targets, "Confused", effect)).SetTarget(Enemy, canbe_confused=True),
    ]
