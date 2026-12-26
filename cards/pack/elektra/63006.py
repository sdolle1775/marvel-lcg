from . import *

# Acrobatic Prowess
def GetAbilities():
    def acrobat(effect, message):
        hero = effect.GetInitiator().GetIdentity()
        Faces.ReadyAll([hero], effect)
        hero.GiveFacedownBoostCardsInternal(1, effect, None)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, acrobat).SetPlay()]
