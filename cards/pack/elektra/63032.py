from . import *

# Hand Blademaster
def GetAbilities():
    return [
        HandDefeat(),
        *AbilityFactory.GiveKeywordToInPlayWhenApplyThis(
            CardFinder(card_type=Minion, trait="HAND"), attack=1, scheme=1,
            get_new_value=lambda effect, face: int(face == effect.this and any(
                other != face and other.HasTrait("HAND") for other in Worlds.GetOnFieldMinions(effect)))),
    ]
