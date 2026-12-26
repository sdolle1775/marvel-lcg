from . import *


def interrupt(e, p, choice):
    for card in Worlds.GetOnFieldCards(e):
        if card.is_treat_as_if_blank:
            continue
        n = number(card)
        if n == 46 and choice != "Trip" and card.bind_face == p.GetIdentity():
            kind = p.AskChooseOneText(["Minion", "Treachery", "Attachment", "SideScheme", "Environment", "Obligation"])
            top = Worlds.DiscardEncounterTopCard(e)
            if not top or top.paper.type != kind:
                card.DealIndirectDamage(p.GetIdentity(), 4, e)
                Faces.DiscardAll([card], e)
        if n == 48 and choice == "Trip":
            p.DiscardDeckTopCards(3, e)
        if n == 49 and choice != "Disarm":
            card.DealIndirectDamage(p.GetIdentity(), 2, e)


def trip(e, p, n):
    if n in (55, 56):
        x = Worlds.DiscardEncounterCardsUntil(e, card_type=Minion if n == 55 else EncounterSideScheme)
        if x:
            x.Reveal(p, e)
    elif n == 53:
        p.DiscardHandCards((1, 1), e)
        p.DiscardDeckTopCards(8, e)
    else:
        damage(e, p, 2 if n <= 51 else 3)
        if n in (50, 51):
            status(e, p, "Confused" if n == 50 else "Stunned")
        elif n == 52:
            p.DiscardDeckTopCards(3, e)
        else:
            p.GetIdentity().ExhaustInternal(e)


def disarm(e, p, n):
    if n == 50:
        if len(p.DiscardRandomHandCards(2, e)) == 2:
            eligible = [x for x in p.GetControlCharacters() if x.CanGainTough()]
            if eligible:
                Faces.GiveStatus([p.AskChooseFace(eligible, e)], "Tough", e)
    elif n == 51:
        enemies = Worlds.GetOnFieldEnemies(e)
        if enemies:
            e.this.DealDamage([p.AskChooseFace(enemies, e)], 2, e)
    elif n == 52:
        p.DrawUp(2, e)
    elif n == 53:
        remove(e, 4)
    elif n == 54:
        e.this.DealDamage([Worlds.FindVillain(e)], 3, e)
    elif n == 55:
        card = Search.PlayerDeckTop(e, p, 4)
        if card:
            Faces.AddToHand([card], p, e)
    elif n == 56:
        schemes = [s for s in Worlds.GetOnFieldSchemes(e) if s.threat]
        if schemes:
            remove(e, 3, p.AskChooseFace(schemes, e))


def resolve(e, p):
    n = number(e.this)
    hand = p.hand_cards.Get()
    options = []

    def perform(mode, cards=None):
        interrupt(e, p, mode)
        if p.is_eliminated:
            return
        if cards and not p.AskDiscardFace(cards, e):
            return
        if mode == "Trip":
            trip(e, p, n)
        elif mode == "Disarm":
            disarm(e, p, n)

    def pay(mode, cost):
        options.append(A.ForChoiceAbilityWithCost(Cost(cost), mode + " - " + cost,
                       lambda targets, res: perform(mode)))

    def discard(mode, cards):
        if cards:
            options.append(A.ForChoiceAbility(mode, lambda targets: perform(mode, cards)))

    if not any(number(x) == 47 and not x.is_treat_as_if_blank for x in p.GetEngagedMinions()):
        if n in (54, 55):
            pay("Avoid", "YY" if n == 54 else "BB")
        elif n in (52, 53):
            discard("Avoid", [x for x in hand if isinstance(x, Ally if n == 52 else Upgrade)])
        else:
            trait = {50: "THWART", 51: "DEFENSE", 56: "ATTACK"}[n]
            discard("Avoid", [x for x in hand if isinstance(x, Event) and x.HasTrait(trait)])
    if n in (54, 55):
        pay("Disarm", "BBR" if n == 54 else "YRR")
    elif n == 50:
        if len(hand) >= 2:
            options.append(A.ForChoiceAbility("Disarm", lambda targets: perform("Disarm")))
    elif n == 51:
        discard("Disarm", [x for x in hand if isinstance(x, ClassCard) and x.IsClass("IdentitySpecific")])
    else:
        discard("Disarm", [x for x in p.GetControlCardsByType(ally=n == 52, upgrade=n == 53, support=n == 56)
                           if not getattr(x, "permanent", False)])
    options.append(A.ForChoiceAbility("Trip", lambda targets: perform("Trip")))
    p.ChooseAbilities(e, *options)


def abilities(n, back):
    if n == 46:
        return [A.AttachToFaceWhenPutIntoPlay("YourIdentity")]
    if n == 47:
        return []  # Patrol and Toughness are keywords. Avoid is checked by resolve().
    if n == 48:
        return [boost(lambda e, p, m: threat(e, len(p.GetControlCharacters())))]
    if n == 49:
        return [boost(lambda e, p, m: e.this.DealDamage(p.GetControlCharacters(), 1, e))]
    return [reveal(resolve)]
