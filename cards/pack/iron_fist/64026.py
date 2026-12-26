from . import *

# Lack of Chi
def GetAbilities():
    def move(effect, message):
        hero = message.GetGaveToPlayer().GetIdentity()
        count = hero.GetCounters("chi")
        if count:
            Faces.RemoveCountersOn([hero], count, "chi", effect)
            Faces.PlaceCountersOn([effect.this], count, "chi", effect)

    def divert(effect, message):
        message.SetBeInstead(effect)
        Faces.PlaceCountersOn([effect.this], message.counters, "chi", effect)
        if effect.this.GetCounters("chi") >= 4:
            Faces.DiscardAll([effect.this], effect)
    return [
        AbilityFactory.WhenThisObligationGiveToYou(move),
        AbilityFactory.WhenCardWouldBePlacedCounter(AbilityType.ForcedInterrupt, CardFinder(card_type=Identity), "chi", divert,
            conditions=[lambda effect, message: message.trigger == effect.this.bind_face]),
    ]
