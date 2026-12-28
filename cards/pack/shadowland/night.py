from . import *


def setup(e, m):
    for face in e.world.aside_deck.Get():
        if number(face) in (3, 4):
            face.PutIntoPlay(Worlds.GetFirstPlayer(e), e)
    shuffle_links(e)


def atop(e):
    v = find(e, 3)
    return bool(v and v.paper.card_id.endswith("b"))


def together(e):
    v, h = find(e, 3), find(e, 4)
    return bool(v and h and v.name == h.name)


def move(e, forced=False):
    location = find(e, 3)
    phase = (e.world.round_id, e.world.phase.IsVillainPhase())
    if location and (forced or getattr(e.world, "last_position_change", None) != phase):
        e.world.last_position_change = phase
        location.card.Flip(e)


def change_hero(e, m):
    p = e.GetInitiator()
    if e.this.paper.card_id.endswith("a"):
        flying = [x for x in p.GetControlCharacters() if x.HasTrait("AERIAL") and x.CanExhaust()]
        choices = ["Place 3 threat and stun your identity", "Spend 2 physical resources"]
        if flying:
            choices.append("Spend 1 resource and exhaust an aerial character")
        choice = p.AskChooseOneText(choices)
        if choice == choices[0]:
            placed = threat(e, 3)
            done = status(e, p, "Stunned") and placed == 3
        elif choice == choices[1]:
            done = p.AskSpendResources(Cost("RR"), e)
        else:
            done = p.AskSpendResources(Cost("1"), e) and p.AskChooseFace(flying, e).ExhaustInternal(e)
    else:
        choice = p.AskChooseOneText(["Deal 3 damage to your identity", "Spend 2 energy resources",
                                     "Discard an ally or upgrade"])
        if choice.startswith("Deal"):
            done = damage(e, p, 3) == 3
        elif choice.startswith("Spend"):
            done = p.AskSpendResources(Cost("YY"), e)
        else:
            done = discard_control(e, p, ally=True, upgrade=True)
    if done:
        e.this.card.Flip(e)


def expert_health(e, m):
    # 1B, 2A and 2B all grant this bonus. Removing and reapplying it
    # between stages can defeat a wounded villain during the transition.
    if Worlds.IsExpert(e):
        Worlds.FindVillain(e).GainHealthAndMaxHealth(3 * Worlds.GetPlayerNumIcon(e), e)


def next_side(e, m):
    m.SetBeInstead(e)
    card = m.trigger.card
    # During the flip, abilities such as Toughness can trigger a state
    # check before the new face resets. Do not carry lethal damage across.
    m.trigger.SetHealth(m.trigger.max_health, e)
    card.Flip(e)
    # ResetHealth clears modifiers, so restore the expert HP bonus too.
    card.face.ResetHealth(e)
    expert_health(e, None)
    move(e, True)
    for p in Worlds.GetPlayers(e):
        p.DealEncounterCards(1, e)


def lockdown(e, p):
    move(e, True)
    for who in Worlds.GetPlayers(e):
        x = Search.SearchForCard(e, who, include_encounter_deck=True,
                                 include_encounter_discard_pile=True, finder=CardFinder(card_type=Minion))
        if x:
            x.Reveal(who, e)


def encounter(e, p):
    n = number(e.this)
    v = Worlds.FindVillain(e)
    if n == 11 and p.IsHero():
        if atop(e):
            v.DoSchemes(p, e)
        else:
            v.DoAttackYou(p, e)
        return
    move(e)
    if n == 5:
        if atop(e):
            e.this.DoAttackYou(p, e)
        else:
            Faces.GiveStatus([v, e.this], "Tough", e)
    elif n == 6:
        if atop(e):
            discard_control(e, p)
        else:
            indirect(e, p, 2)
    elif n == 9:
        threat(e, Worlds.GetPlayerNumIcon(e), None if atop(e) else e.this)
    elif n == 10:
        if atop(e):
            threat(e, 2)
        else:
            damage(e, p, 2)
    elif n == 11:
        status(e, p, "Confused")


def abilities(n, back):
    if n <= 2 and not back:
        return [A.WhenGameBeginSetup(select_protege), A.WhenCardSetup("This", setup)] if n == 1 else [reveal(lockdown)]
    if n <= 2:
        return [
            win_on_defeat(),
            A.WhenUnitWouldBeDefeated(FI, Villain, next_side, conditions=[
                lambda e, m: m.trigger.paper.card_id.endswith("a")]),
            *A.GiveKeywordToInPlayWhenApplyThis(Villain, scheme=1, expert_mode_only=True),
            *([A.AfterCardEnterPlay(T.NonKeyword, "This", expert_health, include_face_changes=True)]
              if n == 1 else []),
        ]
    if n == 3:
        return [
            *A.GiveKeywordToInPlayWhenApplyThis(Unit2, attack=1, condition=together,
                                               change_on_event=OnEvent.CardInPlay(Environment)),
            A.WhenUnitWouldTakeDamage(FI, Unit2, lambda e, m: m.ReduceDamage(1, e),
                                      is_from_attack=True, conditions=[lambda e, m: not together(e)]),
            A.ThreatCannotBeRemovedFromWhile(MainScheme, conditions=[lambda e, m: not together(e)]),
        ]
    if n == 4:
        return [A.WhenInYourPlayTurn(T.Action, change_hero, conditions=[
            lambda e, m: e.GetInitiator() == Worlds.GetFirstPlayer(e)
        ]).SetName("Change hero position").AnyPlayerCanDoThis()]
    if n == 6:
        return [defeated(encounter), boost(reveal_if_ally)]
    if n == 7:
        return [defeated(encounter, True)]
    if n == 8:
        return [
            A.ThisGainKeyword(lambda e, ui: int(atop(e)), hazard=1, change_on_event=OnEvent.CardInPlay(Environment)),
            A.ThisGainKeyword(lambda e, ui: int(not atop(e)), acceleration_icon=1,
                              change_on_event=OnEvent.CardInPlay(Environment)),
        ]
    if n == 10:
        return [reveal(encounter), boost(lambda e, p, m: encounter(e, p))]
    return [reveal(encounter)]
