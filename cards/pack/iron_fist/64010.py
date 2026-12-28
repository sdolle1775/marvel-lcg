from . import *

# Feel the Flow
def GetAbilities():
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction,
        lambda effect, message: effect.this.RemoveThreatFromSchemes(effect.targets, 1, effect))
        .SetCostFunc(ChiCost(1)).SetLabel("thwart").SetTarget(Scheme2)]
