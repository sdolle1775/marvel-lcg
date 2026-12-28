from . import *

# Elektra's Sai
def GetAbilities():
    def sai(effect, message):
        effect.this.DealDamage(effect.targets, 1, effect)
        matching = CardFinder(card_type=Event, check_face_fn=lambda face:
            face.HasTrait("ACROBATIC") or face.HasTrait("ATTACK"))
        # Looking at a payment preview must not consume the discount.
        discount = effect.this.effect.RegisterTemp(
            AbilityFactory.ReduceCostToPlayFaceWhen(matching, 1, "You"),
            unregister_after_exec=False, until_phase_end=True)
        effect.this.effect.RegisterTemp(
            AbilityFactory.AfterPlayerPlayedCard(AbilityType.Temp0, "You", matching,
                lambda temp, played: Effects.UnRegister(discount)),
            unregister_after_exec=True, until_phase_end=True)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, sai)
        .SetCostFunc(CostFunc.Exhaust("This")).SetTarget(Enemy)]
