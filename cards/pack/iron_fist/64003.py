from . import *

# Dragon Punch
def GetAbilities():
    def punch(effect, message):
        player = effect.GetInitiator()
        hero = player.GetIdentity()
        choices = list(range(min(5, hero.GetCounters("chi")) + 1))
        count = player.AskChooseOneText(choices, [f"Spend {n} chi for {2 + 2*n} damage" for n in choices]) if len(choices) > 1 else 0
        if count:
            Faces.RemoveCountersOn([hero], count, "chi", effect)
        effect.this.DealDamage(effect.targets, 2 + 2 * count, effect)
        if count >= 3:
            Faces.GiveStatus([face for face in effect.targets if face.IsInPlay()], "Stunned", effect)
    return [AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, punch)
        .SetPlay().SetLabel("attack").SetTarget(Enemy)]
