from dataclasses import replace

from . import *


def setup(e, m):
    shuffle_links(e)
    scenario = Worlds.GetScenario(e)
    deck = Deck2(scenario, DeckType.AdditionalDeck, CardFace)
    discard = Deck2(scenario, DeckType.AdditionalDiscardPile, CardFace)
    deck.BindDiscardPile(discard, lambda deck, effect: None)
    e.world.additional_decks.append(deck)
    e.world.trap_deck = deck
    traps = [x for x in Worlds.GetEncounterDeck(e).Get() if x.HasTrait("TRAP!")]
    Faces.BindDiscardPile(traps, discard)
    Faces.ShuffleAllTo(traps, deck, e)
    Message.WhenDeckCreated_Text(deck)


def refill(deck, e):
    if not deck.GetSize() and deck.bind_discard_pile.GetSize():
        deck.ShuffleWithDiscardPile(False, e)


def trap(e, p):
    deck = e.world.trap_deck
    refill(deck, e)
    card = deck.GetTop()
    if card:
        Faces.MoveAllToProcessingArea([card], e)
        refill(deck, e)
        card.Reveal(p, e)
        refill(deck, e)


def mix(e, count, discards=True):
    deck = e.world.trap_deck
    cards = deck.bind_discard_pile.Get() if discards else []
    cards.extend(Worlds.GetEncounterDeck(e).GetTops(count))
    Faces.ShuffleAllTo(cards, deck, e)


def passage(e, p, reveal_trap=True):
    corridors = find(e, 37)
    if corridors:
        Faces.RemoveCountersOn([corridors], 1, "passage", e)
        if e.world.is_game_over:
            return
    if reveal_trap:
        trap(e, p)


def activate(e, m):
    m.SetBeInstead(e)
    p = m.GetToPlayer() if isinstance(m, Message.WhenEnemyWouldActivate) else m.GetAgainstPlayer()
    passage(e, p or Worlds.GetFirstPlayer(e))


def into(e, p):
    size = (7 if Worlds.IsExpert(e) else 10) * Worlds.GetPlayerNumIcon(e)
    Faces.PlaceCountersOn([find(e, 37)], size, "passage", e)


def redirect(e, m):
    amount = m.will_take_damage
    m.SetBeInstead(e)
    remove(e, amount, e.this)


def chosen(e):
    return next(x for x in e.world.aside_deck.Get() if number(x) == e.world.shadowland_protege)


def chamber(e, p):
    corridors = find(e, 37)
    if corridors:
        Faces.SetAside([corridors], e)
    shadow = getattr(e.world, "whisper_minion", None)
    if shadow and shadow.IsInPlay():
        Faces.RemoveAllFromGame([shadow], e)
    v = chosen(e)
    if Worlds.IsExpert(e):
        v.card.Flip(e, call_reveal=False)
    v.card.face.Reveal(p, e)


def expert(e, p):
    if Worlds.IsExpert(e):
        for who in Worlds.GetPlayers(e):
            Worlds.FindVillain(e).DoActivate(who, e)


def thwart(e, m):
    p = m.trigger.GetControlBy()
    if isinstance(p, Player) and once(e, p, "chamber"):
        trap(e, p)


def whisper(e, p):
    if not find(e, 37):
        Faces.SetAside([e.this], e)
        Worlds.FindVillain(e).DoSchemes(p, e)
        return
    # Use a temporary minion face with the selected side's actual attack
    # abilities. Keep the untouched double-sided villain for stage two.
    face = chosen(e)
    stats = {key: face.paper.desc[key] for key in ("ATK", "SCH")}
    stats.update(HP="6", Guard="1", Villainous="1", Boost="0")
    paper = replace(face.paper, type="Minion", desc=stats, traits=face.paper.traits + ["ELITE"])
    minion = CardFactory.CreateFace(paper, e.world)
    minion.ability.Add(defeated(lambda effect, player: Faces.RemoveAllFromGame([effect.this], effect)))
    scenario = Worlds.GetScenario(e)
    card = Card(scenario, minion, world=e.world)
    CardFactory.CardInstantiate(card, e.world.aside_deck, scenario, e.world)
    Message.AfterCardsGenerated_Text(card)
    e.world.whisper_minion = minion
    minion.PutIntoPlay(p, e)
    e.this.AttachTo2(minion, e)


def encounter(e, p):
    n = number(e.this)
    if n == 41:
        if find(e, 37):
            mix(e, 2, False)
        else:
            trap(e, p)
    elif n == 42:
        if find(e, 37):
            passage(e, p, False)
        else:
            threat(e, Worlds.GetPlayerNumIcon(e), e.this)
    elif n == 43:
        remove(e, 5)
        found = Worlds.DiscardEncounterCardsUntil(e, check_face_fn=lambda x: isinstance(x, (Minion, EncounterSideScheme)))
        if found:
            found.Reveal(p, e)
    elif n == 44:
        Worlds.FindVillain(e).DoActivate(p, e)
    else:
        mix(e, 3)
        trap(e, p)


def boost_effect(e, p, m):
    n = number(e.this)
    if n == 41:
        e.this.PutIntoPlay(p, e)
    elif n == 43:
        threat(e, 3)
    elif n == 44:
        if getattr(m, "would_atk_message", None):
            m.GainBoostIcon(2, e)
            m.would_atk_message.GainOverKill(e)
    else:
        mix(e, 2)


def abilities(n, back):
    if n == 37:
        # Direct instructions to attack or scheme bypass DoActivate.
        return [A.WhenEnemyWouldActivate(FI, "This", activate),
                A.WhenUnitWouldAttack(FI, "This", activate),
                A.WhenUnitWouldScheme(FI, "This", activate),
                A.WhenTheLastCounterIsRemovedFromHere(T.NonKeyword, "passage", lambda e, m: Worlds.SetGameOver(False, e))]
    if n == 38:
        if not back:
            return [A.WhenGameBeginSetup(select_protege), A.WhenCardSetup("This", setup)]
        return [reveal(into), A.WhenUnitWouldTakeDamage(FI, CardFinder(card_type=Villain, name="Shifting Corridors"), redirect),
                A.WhenLastThreatRemoveFromThisScheme(FI, lambda e, m: e.this.Advance("2A", e))]
    if n == 39:
        return [reveal(expert), win_on_defeat(), A.AfterUnitThwartScheme(FR, Unit2, "This", thwart)] if back else [reveal(chamber)]
    if n == 40:
        return [reveal(whisper).NoOutOfPlayLimit()]
    if n == 42:
        return [reveal(encounter)]
    return [defeated(encounter, True) if n == 43 else reveal(encounter), boost(boost_effect)]
