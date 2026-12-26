from . import *


def upgrade(p):
    return next((x for x in p.GetControlUpgrade() if number(x) == 72), None)


def overpowering(p):
    card = upgrade(p)
    return card and card.HasTrait("OVERPOWERING")


def corrupt(e, p, value=1):
    card = upgrade(p)
    if not card:
        return False
    if value < 0:
        return Faces.RemoveCountersOn([card], -value, "corruption", e)
    return Faces.PlaceCountersOn([card], value, "corruption", e)


def offer(e, p, alternative, value=1):
    return upgrade(p) and choose(p, f"Place {value} corruption", alternative) and corrupt(e, p, value)


def threshold(e, m):
    if e.this.HasTrait("OVERPOWERING"):
        e.this.GetControlByPlayer().Eliminate(e)
    else:
        Faces.RemoveCountersOn([e.this], "All", "corruption", e)
        e.this.card.Flip(e)


def draw(e, m):
    p = e.GetInitiator()
    back = overpowering(p)
    if corrupt(e, p) and not p.is_eliminated:
        p.DrawUp(2 if back else 1, e)
        if back:
            p.DiscardHandCards((1, 1), e)


def black_boost(e, p, m):
    n = number(e.this)
    if n == 73:
        if p.hand_cards.GetSize() and not offer(e, p, "Discard 1 random card"):
            p.DiscardRandomHandCards(1, e)
        elif not p.hand_cards.GetSize():
            corrupt(e, p)
    elif n == 74:
        if not offer(e, p, "Add 3 boost icons"):
            m.GainBoostIcon(3, e)
    elif n == 76:
        if not offer(e, p, "Place 4 main threat"):
            threat(e, 4)
    elif not offer(e, p, "Take 4 indirect damage"):
        indirect(e, p, 4)


def encounter(e, p):
    n = number(e.this)
    if n == 75:
        for who in Worlds.GetPlayers(e):
            if not offer(e, who, "Place 3 threat on Binding Ritual"):
                threat(e, 3, e.this)
    elif n == 77:
        v = Worlds.FindVillain(e)
        if p.IsAlterEgo():
            if not offer(e, p, "The villain schemes with +2 SCH", 2):
                v.DoSchemes(p, e, operation=lambda m: m.GainSCHForThisScheme(2, e))
        elif overpowering(p):
            v.DoSchemes(p, e, operation=lambda m: m.GainSCHForThisScheme(1, e))
        else:
            v.DoAttackYou(p, e)
    else:
        corrupt(e, p)
        if overpowering(p):
            threat(e, 1)
        else:
            damage(e, p, 1)


def aka(e, m):
    p = m.GetAgainstPlayer()
    if p and offer(e, p, "Resolve Aka's attack"):
        m.CancelThisAttack(e)


def abilities(n, back):
    if n == 72:
        return [
            A.IfThereAreAtLeastCounterHere(5, "corruption", threshold),
            A.WhenInYourPlayTurn(T.Action, draw).SetCostFunc(CostFunc.Exhaust("This"))
             .SetName("Take corruption to draw cards"),
        ]
    if n == 73:
        return [A.WhenUnitWouldAttack(FI, "This", aka), boost(black_boost)]
    if n in (74, 76):
        return [defeated(lambda e, p: corrupt(e, p, 2), n == 76), boost(black_boost)]
    return [reveal(encounter)] + ([boost(black_boost)] if n == 78 else [])
