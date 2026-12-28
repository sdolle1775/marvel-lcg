from . import *

# Hand Archer
def GetAbilities():
    return [HandDefeat(), AbilityFactory.UnitAttackGainKeyword("This", ranged=True)]
