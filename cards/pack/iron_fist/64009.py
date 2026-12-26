from . import *

# Embody the Dragon
def GetAbilities():
    return [
        *AbilityFactory.GiveKeywordToInPlayWhenApplyThis(Hero, control_by="You",
            get_new_value=lambda effect, face: effect.this.GetCounters("chi"),
            retaliate=1, change_on_event=OnEvent.Counter("This", "chi")),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction,
            lambda effect, message: Faces.PlaceCountersOn([effect.this], 1, "chi", effect))
            .SetCostFunc(ChiCost(1)),
    ]
