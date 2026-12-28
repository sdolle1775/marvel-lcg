from . import *

# Channel the Iron Fist
def GetAbilities():
    return [AbilityFactory.WhenUnitWouldAttack(AbilityType.HeroInterrupt, "You",
        lambda effect, message: message.DealAdditionalDamage(2 if message.IsBasicAttack() else 1, effect))
        .SetCostFunc(ChiCost(1))]
