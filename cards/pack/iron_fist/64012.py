from . import *

# Redirect Chi
def GetAbilities():
    return [AbilityFactory.CanGenerateResources(AbilityType.HeroResource, Resources("GG"))
        .SetCostFunc(ChiCost(2))]
