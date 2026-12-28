from . import *

# Helpful Bystander
def GetAbilities():
    def protect(effect, message):
        message.ChangeTarget(effect.this, effect)
        message.GainOverKill(effect)
    return [
        *AbilityFactory.GiveKeywordToInPlayWhenApplyThis(Hero, control_by="You", hand_size=1),
        AbilityFactory.WhenUnitWouldAttackUnit(AbilityType.ForcedInterrupt, Enemy, "YourIdentity", protect),
    ]
