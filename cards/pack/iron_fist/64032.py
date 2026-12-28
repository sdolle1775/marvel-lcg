from . import *

# Sensei
def GetAbilities():
    def exact(effect, message):
        if message.trigger.GetControlBy() != effect.GetInitiator():
            return False
        if message.atk_message:
            return any(hit.has_defeated_target and not hit.excess_damage for hit in message.atk_message.atk_messages)
        return bool(message.thw_message and any(hit.would_thw_scheme_message.exact_defeat
            and SchemeSide2.IsType(hit.scheme) for hit in message.thw_message.after_thw_messages))
    return [Discount(2), AbilityFactory.WhenAllyWouldTakeConsequentialDamage(
        CardFinder(card_type=Ally, trait="MARTIAL ARTIST"), update_damage=-2, conditions=[exact])]
