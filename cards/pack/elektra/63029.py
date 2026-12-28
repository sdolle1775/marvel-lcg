from . import *

# * Aka
def GetAbilities():
    def boost(effect, message):
        player = Worlds.FindPlayerByName("Elektra", effect)
        if player:
            player.DealEncounterCard(effect.this, effect)
    return [HandDefeat(), AbilityFactory.WhenCardBecomeBoost("This", boost)]
