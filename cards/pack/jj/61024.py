from . import *

# Entrapment
def GetAbilities():
    def change_form_cost(targets, effect):
        player = effect.GetInitiator()
        player.GetIdentity().ChangeToForm(Hero, effect)
        return Hero.IsType(player.GetIdentity())

    def can_attack(effect, message):
        # A stunned identity can still attempt the attack to clear its status.
        return effect.GetInitiator().GetIdentity().IsStunned() or message.trigger.CanBeAttackBy(effect)

    def entrapment(effect, message):
        effect.this.DealDamage([message.trigger], message.placed_threat, effect)

    return [AbilityFactory.AfterUnitSchemeEnd(AbilityType.AlterEgoResponse, Villain, entrapment,
        conditions=[can_attack])
        .SetCostFunc(CostFunc.Custom(None, change_form_cost))
        .SetCostFunc(CostFunc.Discard("This")).SetLabel("attack")]
