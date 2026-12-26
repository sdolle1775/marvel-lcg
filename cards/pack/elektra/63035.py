from . import *

# Backstab
def GetAbilities():
    def reveal(effect, message):
        villain = Worlds.ChooseVillain(effect)
        if villain:
            effect.this.DealDamage([villain], 4, effect)
        ThisCardGainSurge(effect)

    def boost(effect, message):
        if message.activating_enemy:
            effect.this.DealDamage([message.activating_enemy], 2, effect)
        else:
            message.GainBoostIcon(2, effect)
    return [
        AbilityFactory.WhenCardRevealed(AbilityType.WhenRevealed, "This", reveal),
        AbilityFactory.WhenCardBecomeBoost("This", boost),
    ]
