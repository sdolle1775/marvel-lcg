from . import *

# * Elektra Natchios
def GetAbilities():
    return [
        AbilityFactory.BeginGameWithSetAside(NINJA_CARDS, PrepareNinjaDeck),
        AbilityFactory.WhenUnitWouldChangeForm(AbilityType.Interrupt, "This",
            lambda effect, message: ShuffleNinja(effect), to_form=Hero,
            conditions=[lambda effect, message: bool(effect.GetInitiator().additional_deck.GetSize())]),
    ]
