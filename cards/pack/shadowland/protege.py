from . import *


def before_attack(e, m):
    p = m.GetAgainstPlayer()
    if not p:
        return
    if number(e.this) == 14:
        card = p.DiscardDeckTopCard(e)
        if getattr(card, "has_printed_cost", False) and card.printed_cost.val % 2:
            m.GainATKForThisAttack(1, e)
        else:
            m.GainPiercing(e)
            m.GainOverKill(e)
    else:
        choices = ["Spend a physical resource", "Stun your identity", "Take 2 indirect damage"]
        ans = p.AskChooseOneText(choices)
        if ans == choices[0]:
            if p.AskSpendResources(Cost("R"), e):
                return
            ans = p.AskChooseOneText(choices[1:])
        if ans == choices[1]:
            status(e, p, "Stunned")
        else:
            indirect(e, p, 2)


def after_attack(e, m):
    p = m.GetAgainstPlayer()
    if not p or p.is_eliminated:
        return
    n = number(e.this)
    if n == 12:
        minions = [x for x in Worlds.GetOnFieldMinions(e) if x.CanGainTough()]
        if minions and Faces.GiveStatus([p.AskChooseFace(minions, e)], "Tough", e):
            return
        cards = [x for x in Worlds.DiscardEncounterCards(3, e) if isinstance(x, Minion)]
        if cards:
            p.DealEncounterCard(p.AskChooseFace(cards, e), e)
    elif n == 16:
        if any(x.GetDefender() for x in m.would_atk_messages):
            threat(e, 1)
        else:
            indirect(e, p, 1)
    elif once(e, p, "tiger"):
        bonus = int(e.this.paper.card_id.endswith("a"))
        e.this.DoAttackYou(p, e, operation=lambda atk: atk.GainATKForThisAttack(bonus, e))


def daredevil(e, m):
    p = m.attacker.GetControlBy()
    if isinstance(p, Player) and once(e, p, "daredevil"):
        if p.hand_cards.GetSize() and choose(p, "Discard a random card", "Daredevil attacks"):
            p.DiscardRandomHandCards(1, e)
        else:
            e.this.DoAttackYou(p, e)


def art(e, m):
    m.GainATKForThisAttack(1, e)
    m.IfThisAttackDefeats(Unit2, lambda x: threat(e, 1), e)


def blessing(e, m):
    m.ReduceDamage(3, e)
    p = m.source.GetControlBy()
    if isinstance(p, Player):
        m.trigger.DoAttackYou(p, e, operation=lambda atk: atk.ReplaceTarget(m.source))
    Faces.DiscardAll([e.this], e)


def target_ally(e, m):
    p = m.GetAgainstPlayer()
    allies = p.GetControlAllies() if p else []
    if allies:
        highest = max(x.printed_cost.val for x in allies)
        # The ally is the initial target. A defender may still step in.
        m.ReplaceTarget(p.AskChooseFace([x for x in allies if x.printed_cost.val == highest], e))


def encounter(e, p):
    n = number(e.this)
    if n == 20:
        attacks = [x.DoAttackYou(p, e) for x in p.GetEngagedMinions() if x != e.this]
        if not any(attacks):
            Worlds.DiscardEncounterCards(3, e)
    elif n == 23:
        indirect(e, p, 2)
    elif n == 24:
        allies = p.GetControlAllies()
        if allies:
            Faces.RemoveAllFromGame([p.AskChooseFace(allies, e)], e)
        else:
            damage(e, p, 3)
    elif n == 25:
        cards = Worlds.GetEncounterDeck(e).GetTops(3)
        if cards:
            chosen = p.AskChooseFace(cards, e, peek=True)
            rest = [x for x in cards if x != chosen]
            Faces.MoveAllToProcessingArea(rest, e)
            chosen.Reveal(p, e)
            Faces.DiscardAll(rest, e)
    elif n == 26:
        if p.IsAlterEgo():
            p.GetIdentity().ChangeToForm(Hero, e)
        Worlds.FindVillain(e).DoAttackYou(p, e)
    else:
        result = Worlds.FindVillain(e).DoSchemes(p, e)
        if not result or result.placed_threat <= 2:
            Worlds.DiscardEncounterCards(3, e)


def abilities(n, back):
    if n == 13:
        return [A.AfterUnitAttackUnit(FR, Unit2, "This", daredevil)]
    if n in (14, 15):
        return [A.WhenUnitWouldAttack(FI, "This", before_attack)]
    if n < 18:
        return [A.AfterUnitAttackEnd(FR, "This", after_attack)]
    if n == 18:
        return [
            A.AttachToFaceWhenPutIntoPlay("YourIdentity"),
            A.WhenUnitWouldAttack(FI, Enemy, art, conditions=[
                lambda e, m: m.GetAgainstPlayer() and m.GetAgainstPlayer().GetIdentity() == e.this.bind_face]),
            A.PlayerActionToDiscardThis(T.AlterEgoAction).SetCost(Cost("YBR")),
        ]
    if n == 19:
        return [
            A.AttachToFaceWhenPutIntoPlay(Villain),
            A.WhenUnitWouldTakeDamage(FI, Villain, blessing, conditions=[
                lambda e, m: m.trigger == e.this.bind_face and isinstance(m.source, Unit2)]),
        ]
    if n == 21:
        return [A.AfterUnitAttackAndDamageUnit(FR, Unit2, "This",
                                               lambda e, m: Faces.GiveStatus([m.attacker], "Stunned", e))]
    if n == 22:
        return [A.UnitAttackGainKeyword("This", ranged=True), A.WhenUnitWouldAttack(FI, "This", target_ally)]
    if n in (24, 25):
        return [defeated(encounter, True)]
    if n >= 26:
        return [reveal(encounter), A.WhenCardBecomeBoost("This",
                lambda e, m: m.would_atk_message.GainOverKill(e) if n == 26 else threat(e, 2), during_attack=True)]
    return [reveal(encounter)]
