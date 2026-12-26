from . import *

# * Moon Knight
def GetAbilities():
    def defend(effect, message):
        paid = effect.GetPaidResources(True)
        attacker = message.attacker
        if paid.HasColor("Y"):
            message.would_atk_message.PreventDamage(2, effect)
        if paid.HasColor("B"):
            boosts = attacker.components.boostable.GetDeck().Get()
            if boosts:
                chosen = effect.GetInitiator().AskChooseFace(boosts, effect)
                if chosen:
                    Faces.DiscardAll([chosen], effect)
        if paid.HasColor("R"):
            effect.this.DealDamage([attacker], 2, effect)
    return [AbilityFactory.WhenUnitDefendAgainstAttack(AbilityType.Interrupt, "This",
        defend, against_who=Enemy).SetCost(Cost("3", up_to=True))]
