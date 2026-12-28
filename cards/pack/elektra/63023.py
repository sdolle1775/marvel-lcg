from . import *

# Hunting Shadows
def GetAbilities():
    def hunt(effect, message):
        card = Search.EncounterCardTop(effect, effect.GetInitiator(), 8)
        if card:
            Faces.MoveAllToDeck([card], Worlds.GetEncounterDeck(effect), "Top", effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, hunt).SetPlay()]
