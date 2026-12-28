from . import *

# * Davos
def GetAbilities():
    def daughters(effect, message):
        for _ in range(3):
            face = Find.Find(effect, name="Crane Daughter",
                check_face_fn=lambda card: card not in CraneDaughters(effect.this))
            if not face:
                break
            effect.this.TuckCardUnderHere(face, effect)

    def shield(effect, message):
        face = CraneDaughters(effect.this)[0]
        message.SetBeInstead(effect)
        Faces.ShuffleAllTo([face], "EncounterDeck", effect)
    return [
        AbilityFactory.WhenCardRevealed(AbilityType.WhenRevealed, "This", daughters),
        AbilityFactory.WhenUnitWouldTakeDamage(AbilityType.ForcedInterrupt, "This", shield,
            conditions=[lambda effect, message: bool(CraneDaughters(effect.this))]),
    ]
