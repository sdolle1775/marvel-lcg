from . import *

# * White Tiger
def GetAbilities():
    def tiger(effect, message):
        if not ShuffleNinja(effect):
            effect.GetInitiator().GetIdentity().GiveFacedownBoostCardsInternal(1, effect, None)
    return [AbilityFactory.AfterUnitChangeForm(AbilityType.Response, "You", tiger, to_form=Hero)]
