from . import *

# Flow of Battle
def GetAbilities():
    return [
        AbilityFactory.CanPlayThisUpgradeCard(conditions=[
            lambda effect, message: effect.GetInitiator().GetIdentity().HasTrait("MARTIAL ARTIST")]),
        AbilityFactory.AfterUnitAttackAndDefeatUnit(AbilityType.HeroResponse, "You", Enemy,
            lambda effect, message: effect.GetInitiator().DrawUp(3, effect), has_excess_damage=False)
            .SetCostFunc(CostFunc.Discard("This")),
    ]
