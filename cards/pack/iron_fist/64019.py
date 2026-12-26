from . import *

# No Time to Bleed
def GetAbilities():
    return [
        Discount(soldier=True),
        AbilityFactory.AfterPlayerPlayedCard(AbilityType.Response, "You", None,
            lambda effect, message: effect.this.HealthUnits([effect.GetInitiator().GetIdentity()], 1, effect)),
    ]
