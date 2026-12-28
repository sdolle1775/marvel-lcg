from . import *

# Conditioned by the Hand
def GetAbilities():
    def harm(effect, message):
        player = effect.this.GetGaveToPlayer()
        targets = [face for face in Worlds.GetOnFieldFriendlyCharacters(effect) if face != player.GetIdentity()]
        if targets:
            target = player.AskChooseFace(targets, effect)
            effect.this.DealDamage([target], 3, effect)
    return [
        AbilityFactory.AfterPhaseEnd(AbilityType.ForcedResponse, "Player", harm,
            conditions=[lambda effect, message: effect.this.GetGaveToPlayer().IsHero()]),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.AlterEgoAction, DiscardThisCard)
            .SetCostFunc(CostFunc.Exhaust("YourIdentity")),
    ]
