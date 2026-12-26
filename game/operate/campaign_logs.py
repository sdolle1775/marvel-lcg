from typing import TypeAlias
from . import *

PLAYER_LIST_KEY: TypeAlias = Literal[
    "Obligations",
    "Rescued Allies",
    "Captive Allies",
    "Aspect Advantage: Reputation Track Reward",
    "Market Cards",
    "Cards in The Collection",
]

PLAYER_STR_KEY: TypeAlias = Literal[
    "Tech Upgrade",
    "tech upgrade removed from campaign",
    "Basic Upgrade",
    "Basic Condition replaced with Improved side",
    "Role",
    "S.H.I.E.L.D. Tech: Reputation Track Reward",
    "Planning Ahead: Reputation Track Reward",
    "Campaign Ally",
    "Campaign Aspect Upgrade",
    "Campaign Aspect Support",
]

PLAYER_INT_KEY: TypeAlias = Literal[
    "Remaining hit points",
    "Unspent Units",
]

LOG_LIST_KEY: TypeAlias = Literal[
    "Experimental Weapons added to encounter deck",
    "Players engaged with minions",
    "Allies removed from the campaign",
    "Community Service: Victory for Scenarios #1-4",
    "Osborn Tech: Reputation Track Penalty",
    "Last Ones Standing: Victory for Scenario #4 - The Sinister Six",
    "Future Past Cards in Encounter Deck",
    "Future Past Cards removed from campaign",
    "Role Upgrades removed from campaign",
    "Marauders Defeated",
    "Campaign Environments Earned",
    "Mission Side Schemes Removed from campaign",
    "Mission Side Schemes Defeated",
    "Overseers Defeated",
    "Evidence Earned",
    "Scenario 3 Adaptoid environments",
    "Scenario 4 Surviving Thunderbolts",
    "Headhunter Defeated",
    "Galactic Artifacts Side Schemes in the Victory Display",
]

LOG_INT_KEY: TypeAlias = Literal[
    "Number of delay counters on main scheme",
    "Reputation Track",
    "Waking Nightmare: Victory for Scenario #3 - Mysterio",
    "Morlocks Saved",
    "Scenario 3 Hope Summers Damage",
    "Scenario 4 Hope Summers Damage",
    "Evidence Seed",
    "Scenario 1 Minions and side schemes in play",
    "Scenario 2 Rescued Captives",
    "Evasion Counters",
]

LOG_STR_KEY: TypeAlias = Literal[
    "",
    "Frightened Police Defeated",
    "Enemy of My Enemy Defeated",
    "Find the Prisoners Defeated",
    "Surprise Attack Defeated",
    "Jubilee",
    "Scenario 1 Player Side Scheme",
    "Scenario 2 Player Side Scheme",
    "Scenario 3 Player Side Scheme",
    "Scenario 4 Player Side Scheme",
    "Scenario 5 Player Side Scheme",
    "Age of Apocalypse Scenario",
    "Power Stone Control",
    "Reveal Kree Supremacy",
    "Cosmo in campaign pool",
    "Security Breach in campaign pool",
    "Shawarma in campaign pool",
    "Black Swan in campaign pool",
    "Avengers Tower has the Damaged trait",
    "System Shock in campaign pool",
    "The Infinity Stones 1B was completed",
    "Norn Stone in campaign pool",
    "Odin in campaign pool",
    "Chief Medical Officer Flipped",
    "Chief Surveillance Officer Flipped",
    "Chief Tactical Officer Flipped",
]

class CampaignLog:

    @staticmethod
    def GetStrInternal(key: str, by_effect: 'Effect') -> str:
        if Stores.HasKey(key, by_effect):
            return Stores.GetStr(key, by_effect)
        else:
            return ""

    @staticmethod
    def GetIntInternal(key: str, by_effect: 'Effect') -> int:
        value = CampaignLog.GetStrInternal(key, by_effect)
        try:
            return int(value or 0)
        except ValueError:
            return 0

    @staticmethod
    def GetListInternal(key: str, by_effect: 'Effect') -> List[str]:
        value = CampaignLog.GetStrInternal(key, by_effect)
        if value:
            return [part.strip() for part in value.split(";") if part.strip()]
        else:
            return []

    ################################################################################
    #
    @staticmethod
    def GetStr(key: LOG_STR_KEY, by_effect: 'Effect') -> str:
        return CampaignLog.GetStrInternal(key, by_effect)

    @staticmethod
    def GetInt(key: LOG_INT_KEY, by_effect: 'Effect') -> int:
        return CampaignLog.GetIntInternal(key, by_effect)

    @staticmethod
    def GetList(key: LOG_LIST_KEY, by_effect: 'Effect') -> List[str]:
        return CampaignLog.GetListInternal(key, by_effect)

    ################################################################################
    #
    @staticmethod
    def GetStrByPlayer(key: PLAYER_STR_KEY, player_id: Literal[0, 1, 2, 3], by_effect: 'Effect') -> str:
        player_keys = [f"Player {player_id+1} {key}", f"{key} P{player_id+1}"]
        for player_key in player_keys:
            value = CampaignLog.GetStrInternal(player_key, by_effect)
            if value:
                return value
        return ""

    @staticmethod
    def GetListByPlayer(key: PLAYER_LIST_KEY, player_id: Literal[0, 1, 2, 3], by_effect: 'Effect') -> List[str]:
        player_keys = [f"Player {player_id+1} {key}", f"{key} P{player_id+1}"]
        for player_key in player_keys:
            value = CampaignLog.GetListInternal(player_key, by_effect)
            if value:
                return value
        return []

    @staticmethod
    def GetIntByPlayer(key: PLAYER_INT_KEY, player_id: Literal[0, 1, 2, 3], by_effect: 'Effect') -> int:
        player_keys = [f"Player {player_id+1} {key}", f"{key} P{player_id+1}"]
        for player_key in player_keys:
            value = CampaignLog.GetIntInternal(player_key, by_effect)
            if value:
                return value
        return 0

    @staticmethod
    def SetStr(key: str, value: str, world: 'World'):
        world.store.SetStr(key, value)
        if key != "Age of Apocalypse Scenario":
            world.campaign_updates[key] = value

    @staticmethod
    def RecordSpentUpgrade(effect: 'Effect') -> None:
        from game.operate.worlds import Worlds

        cid = effect.this.paper.card_id
        if cid.startswith("32") and Worlds.IsCampaignSelected(effect, "mutant_genesis"):
            key = "Role Upgrades removed from campaign"
            removed = CampaignLog.GetList(key, effect)
            if cid not in removed:
                CampaignLog.SetStr(key, ";".join([*removed, cid]), effect.world)
        elif cid.startswith("04") and Worlds.IsCampaignSelected(effect, "rise_of_red_skull"):
            player_id = effect.GetInitiator().player_id
            if CampaignLog.GetStrByPlayer("Tech Upgrade", player_id, effect) == cid:
                CampaignLog.SetStr(f"Player {player_id + 1} tech upgrade removed from campaign",
                                   "Yes", effect.world)
