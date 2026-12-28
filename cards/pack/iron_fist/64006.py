from . import *

# * Lei Kung
def GetAbilities():
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.Action,
        lambda effect, message: effect.GetInitiator().DrawUp(1, effect))
        .SetCostFunc(CostFunc.Exhaust("This")).SetCostFunc(ChiCost(1))]
