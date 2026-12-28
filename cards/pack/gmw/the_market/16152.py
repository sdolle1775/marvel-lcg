from . import *

# Contingency Plan

def GetAbilities() -> Sequence['Ability']:

    def contingency_plan(effect: 'Effect', message: 'Message.WhenPlayerInTurn') -> None:
        this = effect.this.CastTo(Event)
        Unused(this)

        initiator = effect.GetInitiator()
        faces = initiator.DiscardDeckTopCards(4, effect)
        value = FacesCounter.GetPrintedResourcesTypes(faces)
        if value:
            eligible = CardFinder(card_type=Enemy, check_face_fn=lambda face:
                                  not face.IsDefeated() and face.CanBeAttackBy(effect))
            targets = []
            initiator.ChooseAbilities(
                effect,
                AbilityFactory.ForChoiceAbility(
                    "Assign damage", targets.extend
                ).SetTarget(eligible, range=Select.ExactTargetCountUpToAvailable(value),
                            repeat_rules="Health")
            )
            # Finish the selection before opening the event's attack window.
            if targets:
                this.DealDamageTotal(targets, value, effect)
        initiator.DrawUp(1, effect)

    return [
        AbilityFactory.WhenInYourPlayTurn(
            AbilityType.HeroAction,
            contingency_plan
        ).SetPlay().SetLabel('attack')
        .SetHasNoTargetEffect(),
    ]

