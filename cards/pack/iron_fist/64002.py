from . import *

# Deep Breathing
def GetAbilities():
    def breathe(effect, message):
        player = effect.GetInitiator()
        face = player.DiscardDeckUntil(effect, check_face_fn=lambda face: face.paper.set_name == "Iron Fist")
        if face:
            player.GainCard(face, effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, breathe).SetPlay()]
