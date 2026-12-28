from . import *

# Redirection Mastery
def GetAbilities():
    def redirect(effect, message):
        effect.this.DealDamage([message.attacker], message.would_atk_message.defense_used, effect)
    return [
        AbilityFactory.CanPlayThisUpgradeCard("Players"),
        AbilityFactory.AfterUnitDefendAgainstAttack(AbilityType.HeroResponse, "You", redirect,
            conditions=[lambda effect, message: message.would_atk_message.exact_defense and message.attacker.IsInPlay()]),
    ]
