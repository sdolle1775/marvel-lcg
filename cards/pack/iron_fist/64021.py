from . import *

# * Colleen Wing
def GetAbilities():
    def follow_up(effect, message):
        if not message.atk_message:
            return False
        targets = [target.card for target in message.atk_message.attacked_targets]
        return any(martial and attacker != effect.this.card and enemy in targets
            for attacker, enemy, _, martial in effect.world.stat.phase_attacks)
    return [AbilityFactory.WhenAllyWouldTakeConsequentialDamage("This", update_damage=-1, conditions=[follow_up])]
