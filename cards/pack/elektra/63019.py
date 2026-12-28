from . import *

# Nerve Strike
def GetAbilities():
    def nerve(effect, message):
        effect.this.DealDamage(effect.targets, 2, effect)
        if effect.targets[0].IsInPlay():
            status = effect.GetInitiator().AskChooseOneText(["Stunned", "Confused"])
            Faces.GiveStatus(effect.targets, status, effect)
    return [MartialDiscount(), AttackEvent(nerve)]
