from . import *

# Combo Move
def GetAbilities():
    def combo(effect, message):
        amount = 3 if effect.GetInitiator().GetIdentity().HasTrait("MARTIAL ARTIST") else 2
        selected = list(effect.targets)
        for _ in range(amount - 1):
            ChooseEnemy(effect, lambda targets: selected.extend(targets))
        effect.this.DealDamage(selected, 1, effect)
    return [AttackEvent(combo)]
