from . import *

NINJAS = CardFinder(card_type=Minion, trait="NINJA")


def reinforce(e, p):
    cards = Worlds.DiscardEncounterCards(2, e)
    first = next((x for x in cards if isinstance(x, Minion) and x.printed_teamwork), None)
    if first:
        first.Reveal(p, e)


def kirigi(e, p):
    if not choose(p, "Spend 2 resources", "Shuffle Kirigi back") or not p.AskSpendResources(Cost("2"), e):
        ShuffleThisCardIntoEncounter(e, None)


def kirigi_boost(e, p, m):
    if ally_defends(m):
        m.GainBoostIcon(2, e)
        m.would_atk_message.GainOverKill(e)


def regroup(e, p):
    cards = NINJAS.Checks(Worlds.GetEncounterDiscardPileCards(e))
    if cards:
        Faces.ShuffleAllTo(cards, "EncounterDeck", e)


def abilities(n, back):
    if n == 28:
        return [
            A.UnitCannotBeAttacked(NINJAS, conditions=[
                lambda e, m: m.being_attack != e.this and
                m.being_attack.GetEngagedPlayer() == e.this.GetEngagedPlayer()
            ]),
            boost(reveal_if_ally),
        ]
    if n == 29:
        return [defeated(kirigi), boost(kirigi_boost)]
    if n <= 34:
        result = [defeated(reinforce)]
        if n in (31, 34):
            result.append(A.UnitAttackGainKeyword("This", ranged=n == 31, piercing=n == 34))
        return result
    if n == 35:
        return [
            *A.GiveKeywordToInPlayWhenApplyThis(NINJAS, health=1),
            A.ThreatCannotBeRemovedFromWhile("This", while_face_is_in_play=NINJAS),
            A.WhenCardBecomeBoost("This", RevealThisCard),
        ]
    return [reveal(regroup), boost(lambda e, p, m: regroup(e, p))]
