from . import *

# The Fist Fits in the Hand
def GetAbilities():
    return [*AbilityFactory.GiveKeywordToInPlayWhenApplyThis(
        CardFinder(card_type=Minion, trait="HAND"), attack=1, scheme=1)]
