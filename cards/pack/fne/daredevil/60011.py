from . import *


def GetAbilities() -> Sequence['Ability']:

    def targets(effect: 'Effect'):
        # Determine all targets together, before any Guard minion can leave play.
        return [(enemy, len(enemy.GetAttachedUpgrades()))
                for enemy in Worlds.GetOnFieldEnemies(effect)
                if enemy.GetAttachedUpgrades() and enemy.CanBeAttackBy(effect)]

    def raising_hell(effect: 'Effect', message: 'Message.WhenPlayerInTurn') -> None:
        damage_per_upgrade = 3 if effect.GetInitiator().GetIdentity().HasTrait("AERIAL") else 2
        this = effect.this.CastTo(Event)
        for enemy, count in targets(effect):
            if enemy.IsInPlay():
                this.DealDamage(
                    [enemy],
                    damage_per_upgrade * count,
                    effect,
                    property=AttackProperty(),
                )

    return [
        AbilityFactory.WhenInYourPlayTurn(
            AbilityType.HeroAction,
            raising_hell,
            conditions=[lambda effect, message:
                        effect.GetInitiator().GetIdentity().IsStunned() or bool(targets(effect))],
        ).SetPlay().SetLabel("attack").SetHasNoTargetEffect(),
    ]
