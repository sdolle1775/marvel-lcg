from . import *

# * Iron Fist
def GetAbilities():
    def follow_up(effect, target):
        return any(hero and enemy == target.card for _, enemy, hero, _ in effect.world.stat.phase_attacks)

    def defeated(effect, message):
        return bool(message.atk_message and any(hit.has_defeated_target and follow_up(effect, hit.attacked)
            for hit in message.atk_message.atk_messages))

    return [
        AbilityFactory.AfterUnitAttackUnit(AbilityType.Response, "This", Enemy,
            lambda effect, message: Faces.GiveStatus([message.attacked], "Stunned", effect),
            conditions=[lambda effect, message: message.attacked.IsInPlay() and follow_up(effect, message.attacked)]),
        AbilityFactory.WhenAllyWouldTakeConsequentialDamage("This", update_damage=-2, conditions=[defeated]),
    ]
