from . import *

# * Elektra
def GetAbilities():
    def instinct(effect, message):
        message.CancelBoostAbility(effect)
        message.trigger.GainBoostIcons(1, effect)
    return [AbilityFactory.WhenBoostCardTurnedFaceUp(AbilityType.Interrupt, "Ability", instinct,
        boost_for_card="This")]
