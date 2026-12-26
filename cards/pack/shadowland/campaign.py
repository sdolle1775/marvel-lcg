"""Apply entries from the same manual campaign log used by the other boxes."""
from .flower import *


def prepare(e, m):
    stage = number(e.this)
    if stage == 60:
        m.set_aside_card_ids.extend(["65020", "65021", "65022", "65023"])
    elif "black_flower" not in m.encounter_set_names:
        m.encounter_set_names.append("black_flower")


def log_value(e, p, key):
    return CampaignLog.GetStrInternal(f"Player {p.player_id + 1} {key}", e).strip()


def restore_health(e, p):
    if Worlds.IsExpert(e):
        hp = log_value(e, p, "Remaining hit points")
        hero = p.GetIdentity()
        if hp.isdecimal() and int(hp) < hero.max_health:
            if not int(hp) or choose(p, "Deal 1 encounter card and heal fully", "Keep recorded hit points"):
                p.DealEncounterCards(1, e)
                hero.ResetHealth(e)
            else:
                hero.SetHealth(int(hp), e)


def restore(e, p, stage):
    count = log_value(e, p, "Overpowering victories")
    limit = 1 if stage == 38 else 2
    if count.isdecimal() and int(count):
        corrupt(e, p, min(limit, int(count)))
    for index in range(1, limit + 1):
        name = log_value(e, p, f"Reward {index}")
        if not name:
            continue
        card = next((x for x in p.player_deck.Get()
                     if isinstance(x, (Upgrade, Support)) and x.has_printed_cost and x.printed_cost.val <= 2
                     and (x.paper.card_id == name or x.name.casefold() == name.casefold())), None)
        if card and choose(p, f"Start with {card.name} and take 1 corruption", "Leave it in your deck"):
            if card.PutIntoPlay(p, e):
                corrupt(e, p)


def apply_log(e, m):
    stage = number(e.this)
    players = Worlds.GetPlayers(e)
    if stage != 1:
        for p in players:
            restore(e, p, stage)
    if stage in (1, 38):
        threat(e, (1 if stage == 1 else 3) * Worlds.GetPlayerNumIcon(e))
    if stage == 60:
        minions = [x for x in e.world.aside_deck.Get() if number(x) in (20, 21, 22, 23)]
        Rand.Shuffle(minions, e)
        for p in players:
            p.DealEncounterCard(minions.pop(), e)
        if minions:
            Faces.ShuffleAllTo(minions, "EncounterDeck", e)
    if stage != 1:
        for p in players:
            restore_health(e, p)


def campaign(back):
    if back:
        return AbilityFactoryCampaign.WhenCampaignSetup(apply_log, campaign_id="shadowland")
    return A.WhenGameBeginSetup(prepare, conditions=[lambda e, m: Worlds.IsCampaignSelected(e, "shadowland")])
