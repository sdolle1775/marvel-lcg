from cards.pack import *


def ChiCost(count):
    return CostFunc.Counter("YourIdentity", count, "chi")


def Discount(value=1, soldier=False):
    def reduction(effect):
        hero = effect.GetInitiator().GetIdentity()
        return value if hero.HasTrait("MARTIAL ARTIST") or (soldier and hero.HasTrait("SOLDIER")) else 0
    return AbilityFactory.ReduceCostToPlayThis(reduction)


def RepeatedHits(count):
    def attack(effect, message):
        player = effect.GetInitiator()
        effect.this.DealDamage(effect.targets, 1, effect)
        for _ in range(count - 1):
            # Recheck Guard and other attack restrictions after each hit.
            eligible = CardFinder(card_type=Enemy, check_face_fn=lambda face:
                                  not face.IsDefeated() and face.CanBeAttackBy(effect))
            player.ChooseAbilities(effect, AbilityFactory.ForChoiceAbility(
                "Deal 1 damage", lambda targets: effect.this.DealDamage(targets, 1, effect)
            ).SetTarget(eligible))
    return AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, attack).SetPlay().SetLabel("attack").SetTarget(Enemy)


def CraneDaughters(davos):
    return [c for c in davos.GetPlacedCardArea().Get() if c.paper.card_id == "64028"]
