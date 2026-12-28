from .flower import *

BEAST = CardFinder(card_type=Villain, name="Krahllak")


def weaken(e, m):
    p = m.GetAgainstPlayer()
    if p and offer(e, p, "Resolve attack at full strength"):
        m.GainATKForThisAttack(-3, e)


def invitation(e, m):
    m.SetBeInstead(e)
    e.this.RemoveThreatFromSchemes([e.this], "All", e, ignore_crisis=True)
    for p in Worlds.GetPlayers(e):
        if not offer(e, p, "Take 3 damage and an encounter card", 2):
            damage(e, p, 3)
            p.DealEncounterCards(1, e)


def praised(e, p):
    for who in Worlds.GetPlayers(e):
        if overpowering(who):
            who.DiscardRandomHandCards(1, e)
        else:
            discard_control(e, who)
        if Worlds.IsExpert(e):
            who.DealEncounterCards(1, e)


def step_one(e, m):
    for p in Worlds.GetPlayers(e):
        if not offer(e, p, "Place 3 threat on Beast Be Praised"):
            threat(e, 3)


def shroud(e, m):
    p = m.attacker.GetControlBy() if m.attacker else None
    if isinstance(p, Player) and choose(p, "Prevent the attack and take 1 corruption", "Deal damage"):
        m.PreventDamage("All", e)
        corrupt(e, p)
        Faces.DiscardAll([e.this], e)


def spell(e, p):
    if not (choose(p, "Attach to your identity", "Take 4 damage and discard attachment")
            and e.this.AttachTo2(p.GetIdentity(), e)):
        damage(e, p, 4)
        status(e, p, "Stunned" if number(e.this) == 64 else "Confused")
        corrupt(e, p, -1)


def pay(e, m):
    if m.trigger == e.this.bind_face:
        corrupt(e, m.trigger.GetControlByPlayer())


def hero_action(e, m):
    n = number(e.this)
    p = e.GetInitiator()
    if n == 67:
        Faces.DiscardAll([e.this], e)
        corrupt(e, p, -1)
    elif corrupt(e, p, 2 if n == 63 else 1):
        if n == 63:
            Faces.DiscardAll([e.this], e)
        elif n == 66:
            e.this.DealDamage([e.this], 4, e)
        else:
            remove(e, 5, e.this)


def hellbride(e, p):
    if corrupt(e, p, 2) and not p.is_eliminated:
        p.GetIdentity().HealHealth(6, e)


def elders(e, p):
    if not offer(e, p, "Give Snakeroot Elders guard and patrol"):
        Faces.PlaceCountersOn([e.this], 1, "corruption", e)


def submit(e, p):
    if not offer(e, p, "Remove 1 corruption and suffer an attack"):
        corrupt(e, p, -1)
        Worlds.FindVillain(e).DoAttackYou(p, e)


def submit_boost(e, p, m):
    if not offer(e, p, "Stun your identity"):
        status(e, p, "Stunned")


def abilities(n, back):
    if n in (57, 58, 59, 68):
        result = [A.WhenUnitWouldAttack(FI, "This", weaken)]
        if n != 57:
            result.append(A.UnitAttackGainKeyword("This", overkill=True, piercing=n == 59))
        return result
    if n == 60:
        if not back:
            return []
        return [
            A.WhenMainSchemeStageWouldBeCompleted(FI, "This", invitation),
            Ability(FR, Message.AfterVillainAdvanced, [lambda e, m: m.trigger.IsName("Krahllak")],
                    lambda e, m: e.this.Advance("2A", e)),
        ]
    if n == 61:
        return [A.WhenMainSchemePhaseEnd(FR, step_one)] if back else [reveal(praised)]
    if n == 62:
        return [A.AttachToFaceWhenPutIntoPlay(BEAST),
                A.WhenUnitWouldTakeDamage(FI, BEAST, shroud, is_from_attack=True, at_least_damage=4)]
    if n in (64, 65):
        return [reveal(spell).NoOutOfPlayLimit(),
                A.AfterUnitMakeBasicAttack(FR, Hero, pay) if n == 64 else
                A.AfterUnitMakeThwart(FR, Hero, pay, is_basic_thwart=True)]
    if n == 69:
        return [reveal(elders), *A.GiveKeywordToInPlayWhenApplyThis(
            CardFinder(name="Snakeroot Elders", card_type=Minion), guard=1, patrol=1,
            condition=lambda e: bool(e.this.GetCounters("corruption")),
            change_on_event=OnEvent.Counter("This", "corruption"))]
    if n == 71:
        return [reveal(submit), boost(submit_boost)]
    action = A.WhenInYourPlayTurn(T.HeroAction, hero_action, conditions=[
        lambda e, m: (e.this.health <= 2 if n == 67 else bool(upgrade(e.GetInitiator())))
    ]).SetName({63: "Take 2 corruption to discard", 66: "Take corruption to damage Fist",
                67: "Exhaust to discard Hellbride", 70: "Take corruption to remove 5 threat"}[n]).AnyPlayerCanDoThis()
    if n == 63:
        return [A.AttachToFaceWhenPutIntoPlay(BEAST), *A.GiveKeywordToAttached(BEAST, retaliate=1),
                action, A.PlayerActionToDiscardThis(T.AlterEgoAction,
                    ex_operation=lambda e, m: corrupt(e, e.GetInitiator(), -1)).SetCost(Cost("BBB"))]
    if n == 67:
        return [defeated(hellbride), action.SetCostFunc(CostFunc.Exhaust("YourHero"))]
    return [action]
