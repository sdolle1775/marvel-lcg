from . import *

# * Book of the Iron Fist
def GetAbilities():
    def read(effect, message):
        player = effect.GetInitiator()
        card = player.discard_pile.GetTop()
        if card and card.HasTrait("TECHNIQUE"):
            card.PutIntoPlay(player, effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, read)
        .SetCostFunc(CostFunc.Exhaust("This"))]
