from . import *

# The Way of Things
def GetAbilities():
    def thwart(effect, message):
        player = effect.GetInitiator()
        effect.this.RemoveThreatFromSchemes(effect.targets, 2, effect)
        if player.GetIdentity().GetCounters("chi") < 2:
            return
        # Defeating a crisis scheme on the first thwart can open the main
        # scheme. Patrol or another crisis can still keep it unavailable.
        eligible = [s for s in Worlds.GetOnFieldSchemes(effect)
                    if not s.IsDefeated() and s.CanBeThwartBy(effect)]
        if eligible and player.MayChooseOneText(["Spend 2 chi to remove 2 threat"]):
            player.ChooseAbilities(effect, AbilityFactory.ForChoiceAbility("Remove 2 threat",
                lambda targets: effect.this.RemoveThreatFromSchemes(targets, 2, effect))
                .SetTarget(lambda _: eligible).SetCostFunc(ChiCost(2)))
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, thwart)
        .SetPlay().SetLabel("thwart").SetTarget(Scheme2)]
