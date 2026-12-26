from . import *

# * Daredevil
def GetAbilities():
    def prepare(effect, message):
        player = effect.GetInitiator()
        chosen = player.AskChooseFace(Worlds.GetEncounterDiscardPile(effect).Get(), effect)
        if chosen:
            Faces.MoveAllToDeck([chosen], Worlds.GetEncounterDeck(effect), "Top", effect)
    return [AbilityFactory.AfterUnitUseBasicPower(AbilityType.Response, "This", prepare,
        conditions=[lambda effect, message: bool(Worlds.GetEncounterDiscardPile(effect).GetSize())])]
