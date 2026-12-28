from . import *

# Sai Strike
def GetAbilities():
    def strike(effect, message):
        effect.this.DealDamage(effect.targets, 3, effect)
        for face in effect.GetInitiator().GetControlCardsByType(upgrade=True):
            if face.paper.card_id == "63012":
                ShuffleNinja(effect)
    return [AttackEvent(strike)]
