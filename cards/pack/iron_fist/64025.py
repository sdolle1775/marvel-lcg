from . import *

# * Thunder Dojo
def GetAbilities():
    def restore(effect, message):
        player = effect.GetInitiator()
        cards = CardFinder(card_type=Event, trait="ATTACK").Checks(player.discard_pile.Get())
        if cards:
            selected = player.AskChooseFaces(cards, (0, min(2, len(cards))), effect, not_move=True)
            if selected:
                Faces.ShuffleAllTo(selected, player.player_deck, effect)
    return [
        AbilityFactory.CanPlayThisSupportCard(conditions=[lambda effect, message:
            any(effect.GetInitiator().GetIdentity().HasTrait(t) for t in ("DEFENDER", "MARTIAL ARTIST"))]),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.AlterEgoAction, restore)
            .SetCostFunc(CostFunc.Exhaust("This")).AnyPlayerCanDoThis(),
    ]
