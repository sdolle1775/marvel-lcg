from . import *

# Stealth Mastery
def GetAbilities():
    def stealth(effect, message):
        player = effect.GetInitiator()
        delta = player.AskChooseOneText([3, -3], ["Increase damage by 3", "Reduce damage by 3"])
        message.DealAdditionalDamage(delta, effect)
        Faces.MoveAllToDeck([effect.this], player.player_deck, "Top", effect)
    return [
        AbilityFactory.WhenUnitWouldAttack(AbilityType.ForcedInterrupt, "You", stealth),
        AbilityFactory.WhenUnitWouldAttack(AbilityType.ForcedInterrupt, Enemy, stealth, against_player="You"),
    ]
