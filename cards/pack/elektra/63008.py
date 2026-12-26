from . import *

# Move Unseen
def GetAbilities():
    def unseen(effect, message):
        amount = ChooseAmount(effect.GetInitiator(), 4, "threat")
        effect.this.RemoveThreatFromSchemes(effect.targets, amount, effect)
        ShuffleNinja(effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, unseen)
        .SetPlay().SetLabel("thwart").SetTarget(Scheme2)]
