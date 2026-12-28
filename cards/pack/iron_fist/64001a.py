from . import *

# * Iron Fist
def GetAbilities():
    def meditate(effect, message):
        Faces.PlaceCountersOn([effect.this], 1, "chi", effect)

    def recover(effect, message):
        # Conditioned by the Hand can eliminate Danny earlier in this same window.
        if effect.this.GetOwnerPlayer().is_eliminated:
            return
        excess = effect.this.GetCounters("chi") - 4
        if excess > 0:
            Faces.RemoveCountersOn([effect.this], excess, "chi", effect)
            effect.this.HealthUnits([effect.this], excess, effect)

    return [
        AbilityFactory.AfterPlayerPlayedCard(AbilityType.Response, "You", None, meditate),
        AbilityFactory.AfterPhaseEnd(AbilityType.ForcedResponse, "Player", recover),
    ]
