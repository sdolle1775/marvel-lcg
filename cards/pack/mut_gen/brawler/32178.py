from . import *


# Brazen Defense

def GetAbilities() -> Sequence['Ability']:
    def brazen_defense(effect: 'Effect', message: 'Message.WhenUnitWouldAttack') -> None:
        message.PreventDamage(3, effect)
        effect.this.DealDamage([message.attacker], 3, effect)

    return [
        AbilityFactory.WhenUnitWouldAttack(
            AbilityType.HeroInterrupt,
            Enemy,
            brazen_defense,
        ).SetLabel("attack", "defense").SetCost(Cost("1"))
        .SetTarget("Trigger")
        .SetCostFunc(CostFunc.RemoveFromGame("This"))
        .SetCostFunc(CostFunc.RemoveFromCampaignLog("This")),
    ]
