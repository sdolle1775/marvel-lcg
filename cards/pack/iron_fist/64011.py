from . import *

# Keep 'Em Coming
def GetAbilities():
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction,
        lambda effect, message: Faces.ReadyAll(effect.targets, effect))
        .SetCostFunc(ChiCost(2)).SetTarget("YourIdentity", canbe_ready=True)]
