from . import *

# Tonfa
def GetAbilities():
    def tonfa(effect, message):
        hero = effect.GetInitiator().GetIdentity()
        choice = effect.GetInitiator().AskChooseOneText(["+1 DEF", "Retaliate 1"])
        if choice == "+1 DEF":
            hero.GainForThisActive(effect, message.would_atk_message, defense=1)
        else:
            hero.TemporaryGain(effect, message.would_atk_message, retaliate=1)
    return [Ability(AbilityType.HeroInterrupt, Message.WhenCalculatingAttackDamage, [
        lambda effect, message: message.target == effect.GetInitiator().GetIdentity(),
    ], tonfa).SetCostFunc(CostFunc.Exhaust("This"))]
