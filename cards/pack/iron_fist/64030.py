from . import *

# Death by a Thousand Cuts
def GetAbilities():
    return [
        Discount(soldier=True),
        AbilityFactory.AfterPlayerPlayedCard(AbilityType.Response, "You", None,
            lambda effect, message: effect.this.DealDamage(effect.targets, 1, effect))
            .SetLabel("attack").SetTarget(Enemy),
    ]
