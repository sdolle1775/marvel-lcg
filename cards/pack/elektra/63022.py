from . import *

# * Stone
def GetAbilities():
    def heal(effect, message):
        effect.this.HealthUnits([effect.this], 2, effect)
    return [
        AbilityFactory.AfterUnitAttackAndDefeatUnit(AbilityType.Response, "This", Enemy, heal, has_excess_damage=False),
        AbilityFactory.AfterUnitDefeatedScheme(AbilityType.Response, "This", SchemeSide2, heal,
            conditions=[lambda effect, message: message.exact_defeat]),
    ]
