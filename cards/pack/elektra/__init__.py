from cards.pack import *


NINJA_CARDS = ["63002", "63003", "63004"] * 2


def PrepareNinjaDeck(effect, message):
    player = effect.GetInitiator()
    deck = player.additional_deck
    cards = [face for face in player.set_aside_deck.Get() if face.paper.card_id in NINJA_CARDS]
    Faces.MoveAllTo(cards, deck, effect)
    deck.Shuffle(effect)


def ShuffleNinja(effect):
    top = effect.GetInitiator().additional_deck.GetTop()
    return top and Faces.ShuffleAllTo([top], "EncounterDeck", effect)


def NinjaAbilities():
    def give(effect, message):
        player = Worlds.FindPlayerByName("Elektra", effect)
        if player:
            player.GetIdentity().components.boostable.GiveBoostCard(effect.this, effect)

    def boost(effect, message):
        actor = message.would_message.trigger
        if actor.paper.card_id != "63001a":
            give(effect, message)
            return
        player = actor.GetControlByPlayer()
        if effect.this.paper.card_id == "63002":
            player.DrawUp(2, effect)
        elif effect.this.paper.card_id == "63003":
            if isinstance(message.being_message, Message.WhenUnitUseBasicPower):
                message.being_message.GainValue(3, effect)
            else:
                message.would_message.GainATKForThisAttack(3, effect)
        else:
            Faces.GiveStatus([actor], "Tough", effect)
        Faces.ShuffleAllTo([effect.this], player.additional_deck, effect)

    return [
        AbilityFactory.WhenCardRevealed(AbilityType.WhenRevealed, "This", give),
        AbilityFactory.WhenCardBecomeBoost("This", boost),
    ]


def HandDefeat():
    return AbilityFactory.WhenUnitBeDefeated(AbilityType.WhenDefeated, "This", ShuffleThisCardIntoEncounter)


def MartialDiscount():
    return AbilityFactory.ReduceCostToPlayThis(
        lambda effect: int(effect.GetInitiator().GetIdentity().HasTrait("MARTIAL ARTIST")))


def AttackEvent(operation):
    return AbilityFactory.WhenInYourPlayTurn(AbilityType.HeroAction, operation).SetPlay().SetLabel("attack").SetTarget(Enemy)


def AttackDefeatedTarget(effect, targets, damage):
    # Leaving play (e.g. Sidewinder escaping) isn't a defeat. Only check
    # the current hit, since Chain Reaction reuses the same effect.
    start = len(effect.context.end_attack_messages)
    effect.this.DealDamage(targets, damage, effect)
    return any(hit.has_defeated_target and hit.attacked in targets
               for attack in effect.context.end_attack_messages[start:]
               for hit in attack.atk_messages)


def ChooseAmount(player, maximum, label):
    amounts = list(range(maximum, 0, -1))
    return player.AskChooseOneText(amounts, [f"{n} {label}" for n in amounts])


def ChooseEnemy(effect, operation, exclude=()):
    # Follow-up choices still belong to the original attack. Combo Move
    # assigns all damage together, while Chain Reaction resolves each hit first.
    eligible = CardFinder(card_type=Enemy, check_face_fn=lambda face:
                          face not in exclude and not face.IsDefeated() and face.CanBeAttackBy(effect))
    effect.GetInitiator().ChooseAbilities(effect, AbilityFactory.ForChoiceAbility(
        "Choose an enemy", operation).SetTarget(eligible))
