from . import *

# Hand Katana
def GetAbilities():
    def highest(effect, face):
        return face.printed_health == max(m.printed_health for m in
            Worlds.GetOnFieldMinions(effect, CardFinder(trait="HAND")))
    return [
        AbilityFactory.AttachToFaceWhenPutIntoPlay(
            CardFinder(card_type=Minion, trait="HAND", check_effect_fn=highest),
            otherwise_attach_to=Select.From(CardFinder(card_type=Villain,
                check_effect_fn=lambda effect, face: face == Worlds.FindVillain(effect)))),
        AbilityFactory.PlayerActionToDiscardThis(AbilityType.HeroAction).SetCost(Cost("2")),
    ]
