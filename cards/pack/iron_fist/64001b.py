from . import *

# * Danny Rand
def GetAbilities():
    def meditation(effect, message):
        player = effect.GetInitiator()
        face = Search.PlayerCard(effect, player, include_player_deck=True,
            include_discard_pile=True, trait="TECHNIQUE")
        if face:
            face.PutIntoPlay(player, effect)

    return [
        *AbilityFactory.GiveKeywordToInPlayWhenApplyThis(
            CardFinder(card_type=Upgrade, trait="TECHNIQUE"), control_by="You", temporary=-1),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.Action, meditation).LimitOncePerPhase(),
    ]
