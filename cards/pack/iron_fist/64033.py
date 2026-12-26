from . import *

# The Defenders
def GetAbilities():
    def resources(effect, message):
        player = effect.this.GetOwnerPlayer()
        count = sum(face.HasTrait("DEFENDER") for face in [player.GetIdentity(), *player.allies.Get()])
        return Resources("R" * min(count, 4))
    return [
        AbilityFactory.DoDiscardThisToGenerateResources(AbilityType.Interrupt, res_fn=resources),
        AbilityFactory.CheckThisCanDropPay(resources).AnyPlayerCanDoThis(player_identity_has_trait="DEFENDER"),
    ]
