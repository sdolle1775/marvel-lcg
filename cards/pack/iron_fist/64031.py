from . import *

# Zen-Like Calm
def GetAbilities():
    def heal(effect, message):
        target = effect.targets[0]
        healed = effect.this.HealthUnits([target], 1, effect)
        if healed and target.health >= target.max_health:
            effect.GetInitiator().ChooseAbilities(effect, AbilityFactory.ForChoiceAbility(
                "Heal another character", lambda others: effect.this.HealthUnits(others, 1, effect))
                .SetTarget(CardFinder(card_type=Unit2, check_face_fn=lambda face: face != target and face.health < face.max_health)))
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.Action, heal)
        .SetPlay().SetTarget(Unit2, trait="MARTIAL ARTIST", canbe_heal=True)]
