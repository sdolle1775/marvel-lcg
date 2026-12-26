from . import *

# Demoralize
def GetAbilities():
    def provoke(effect, message):
        target = effect.targets[0]
        target.DoAttackYou(effect.GetInitiator(), effect)
        if target.IsInPlay():
            Faces.GiveStatus([target], "Confused", effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, provoke).SetPlay().SetTarget(Enemy)]
