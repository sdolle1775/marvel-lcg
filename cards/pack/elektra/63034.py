from . import *

# * Double-Cross
def GetAbilities():
    def cross(effect, message):
        if any(face.paper.card_id == "63034" for face in Worlds.VictoryDisplay(effect).Get()):
            return
        cards = [face for face in Worlds.AsideDeck(effect).Get() if face.paper.card_id in ("63035", "63036", "63037")]
        deck = Worlds.GetEncounterDeck(effect)
        n = min(10, deck.GetSize())
        Faces.MoveAllToDeck(cards, deck, "Top", effect)
        deck.Shuffle(effect, only_for_most_top=n + len(cards))
    return [AbilityFactory.WhenSchemeBeDefeated(AbilityType.WhenDefeated, "This", cross)]
