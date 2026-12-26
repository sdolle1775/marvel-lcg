from . import *

# * Shang-Chi
def GetAbilities():
    def available(effect, message):
        return sum(item.ability == effect.ability for item in effect.world.stat.once_per_round_effects) < 2
    return [
        AbilityFactory.ThisEnterPlayWithCounters(10, "ring"),
        AbilityFactory.WhenInYourPlayTurn(AbilityType.Action,
            lambda effect, message: effect.this.DealDamage(effect.targets, 1, effect), conditions=[available])
            .SetCostFunc(CostFunc.Counter("This", 1, "ring")).SetTarget(Enemy),
    ]
