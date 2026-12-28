from . import *

# History with the Hand
def GetAbilities():
    return [
        AbilityFactory.CanPlayThisUpgradeCard(conditions=[lambda effect, message: effect.GetInitiator().IsHero()]),
        *AbilityFactory.GiveKeywordToInPlayWhenApplyThis(Identity, control_by="You", hand_size=1),
        AbilityFactory.AfterUnitChangeForm(AbilityType.ForcedResponse, "You", DiscardThisCard),
    ]
