from . import *

# * Moondragon
def GetAbilities():
    def enhance(effect, message):
        n = effect.GetInitiator().AskChooseOneText([1, 2, 3], ["+1", "+2", "+3"])
        message.GainValue(n, effect)
        effect.this.GainForThisActive(effect, message.would_message,
            attack_consequential_damage=n, thwart_consequential_damage=n)
    return [AbilityFactory.WhenUnitUseBasicPower(AbilityType.Interrupt, "This", enhance, powers=["ATK", "THW"])]
