"""Common operations for the Shadowland encounter sets."""
from cards.pack import *

A = AbilityFactory
T = AbilityType
FI = T.ForcedInterrupt
FR = T.ForcedResponse
LINKS = {
    12: (19, 22, 23, 24, 26),
    13: (19, 21, 23, 25, 27),
    14: (18, 21, 23, 24, 27),
    15: (19, 20, 22, 25, 26),
    16: (18, 20, 21, 25, 26),
    17: (18, 20, 22, 24, 27),
}


def number(face):
    return int(face.paper.card_id[2:5]) if face and face.paper.card_id.startswith("65") else None


def find(e, n):
    return next((x for x in Worlds.GetOnFieldCards(e) if number(x) == n), None)


def choose(p, *options):
    return p.AskChooseOneText(list(options)) == options[0]


def once(e, p, key):
    # Track by player, including repeated activations and changes of form.
    attr = "_shadowland_" + key
    if getattr(p, attr, None) == e.world.round_id:
        return False
    setattr(p, attr, e.world.round_id)
    return True


def damage(e, p, amount):
    return e.this.DealDamage([p.GetIdentity()], amount, e)


def indirect(e, p, amount):
    e.this.DealIndirectDamage(p.GetIdentity(), amount, e)


def status(e, p, name):
    return Faces.GiveStatus([p.GetIdentity()], name, e)


def threat(e, amount, scheme=None):
    return e.this.PlaceThreatOnSchemes([scheme] if scheme else "MainScheme", amount, e)


def remove(e, amount, scheme=None):
    return e.this.RemoveThreatFromSchemes([scheme] if scheme else "MainScheme", amount, e)


def reveal(fn):
    return A.WhenThisRevealed(None, lambda e, m: fn(e, m.GetToPlayer()))


def boost(fn):
    return A.WhenCardBecomeBoost("This", lambda e, m: fn(e, m.GetToPlayer(), m))


def defeated(fn, scheme=False):
    factory = A.WhenSchemeBeDefeated if scheme else A.WhenUnitBeDefeated
    return factory(T.WhenDefeated, "This", lambda e, m: fn(e, m.defeating_player or Worlds.GetFirstPlayer(e)))


def ally_defends(m):
    return getattr(m, "would_atk_message", None) and isinstance(m.would_atk_message.GetDefender(), Ally)


def reveal_if_ally(e, p, m):
    if ally_defends(m):
        e.this.Reveal(p, e)


def discard_control(e, p, **kw):
    return p.DiscardControlCards(e, **(kw or dict(control=True)))


def select_protege(e, m):
    # A matching villain is legal in standalone play (RR 1.8, Unique Icon).
    # The campaign checks off Daredevil and Elektra if chosen as heroes.
    pool = list(LINKS)
    if Worlds.IsCampaignSelected(e, "shadowland"):
        for n, name in ((13, "Daredevil"), (14, "Elektra")):
            if any(p.GetIdentity().IsName(name, check_all_face=True) for p in Worlds.GetPlayers(e)):
                pool.remove(n)
        if number(e.this) == 38:
            previous = CampaignLog.GetStrInternal("First villain", e).strip().casefold()
            pool = [n for n in pool if CardFactory.FindCardPapers(f"65{n:03}a")[0].name.casefold() != previous]
    n = Rand.RandomChoice(pool, e)
    e.world.shadowland_protege = n
    if number(e.this) == 1:
        villains = Worlds.GetScenario(e).villain_deck.Get()
        Faces.SetAside([v for v in villains if number(v) != n], e)


def shuffle_links(e):
    links = LINKS[e.world.shadowland_protege]
    Faces.ShuffleAllTo([x for x in e.world.aside_deck.Get() if number(x) in links], "EncounterDeck", e)


def win_on_defeat():
    # Other Dark Protégé villains remain set aside. The normal last-villain
    # rule checks that area for successors, so resolve the printed win here.
    return A.AfterUnitBeDefeated(FR, Villain, lambda e, m: Worlds.SetGameOver(True, e),
                                 conditions=[lambda e, m: number(m.trigger) == e.world.shadowland_protege])


def create_corruption(e):
    for p in Worlds.GetPlayers(e):
        card = CardFactory.GenerateCard("65072a,65072b", p.set_aside_deck, e.world)
        card.SetOwner(p)
        card.face.PutIntoPlay(p, e)
