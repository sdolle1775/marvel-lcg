from . import *

# Steel Serpent
def GetAbilities():
    def options(effect, message):
        return CraneDaughters(message.attacker) + Worlds.GetOnFieldMinions(effect, CardFinder(name="Crane Daughter"))

    def empower(effect, message):
        player = message.against_player or Worlds.GetFirstPlayer(effect)
        daughter = player.AskChooseFace(options(effect, message), effect)
        if not daughter:
            return
        if daughter.IsInPlay():
            if not daughter.Death(effect.this, effect):
                return
        else:
            Faces.DiscardAll([daughter], effect)
        message.GainATKForThisAttack(3, effect)
    return [AbilityFactory.WhenUnitWouldAttack(AbilityType.ForcedInterrupt, CardFinder(name="Davos"), empower,
        conditions=[lambda effect, message: bool(options(effect, message))])]
