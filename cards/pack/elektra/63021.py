from . import *

# Shuriken
def GetAbilities():
    return [
        MartialDiscount(),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction,
            lambda effect, message: effect.this.DealDamage(effect.targets, 1, effect))
            .SetCostFunc(CostFunc.Counter("This", 1, "shuriken")).SetTarget(Enemy),
    ]
