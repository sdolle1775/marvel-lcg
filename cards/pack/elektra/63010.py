from . import *

# * Resurrection Altar
def GetAbilities():
    def resurrect(effect, message):
        message.SetBeInstead(effect)
        hero = message.trigger
        hero.SetHealth(min(9, hero.max_health), effect)
        Find.FindAndReveal(effect, effect.GetInitiator(), name="Conditioned by the Hand")
    return [AbilityFactory.WhenUnitWouldBeDefeated(AbilityType.Interrupt, "YourIdentity", resurrect)
        .SetCostFunc(CostFunc.RemoveFromGame("This"))]
