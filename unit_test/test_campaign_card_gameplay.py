"""Gameplay regressions for campaign cards and carryover between scenarios."""
import contextlib
import io
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from engine import Engine  # noqa: F401 - initialize engine imports before game modules
from game.game_run.campaign_settings import CampaignSettings
from game.scene import SceneLoader
from game.scene.replay.operation import CommandDescriptor
from game.test.headless import HeadlessDeviceManager
from game.test.v18_timing_harness import run_scene_with_devices
from unit_test.jj_luke_gameplay_helpers import Gameplay


HERO = 'puzzle.ChangeFormFor(0,"Hero")'
ROLES = "Role Upgrades removed from campaign"


class TestCampaignCards(Gameplay, unittest.TestCase):
    pack = "iron_fist"

    def observe(self, world, player, prompt):
        snapshot = super().observe(world, player, prompt)
        snapshot["updates"] = dict(world.campaign_updates)
        snapshot["options"] = {
            self.card_id(o): [world.object_manager.card_dict[int(i)].face.paper.card_id
                              for i in o.get("all_legal_targets", [])]
            for o in prompt.options
        }
        return snapshot

    def test_role_actions_respect_guard_and_patrol(self):
        for cid in ("32179", "32184", "32188", "32194"):
            with self.subTest(card=cid):
                s = self.play([HERO, 'puzzle.SetThreat("01097b",5)', 'puzzle.PutIntoPlay("65033")',
                               'puzzle.PutIntoPlay("01101")', 'puzzle.PutIntoPlay("01126")',
                               f'puzzle.PutIntoPlay("{cid}")', *self.hand("01088", "01089")])
                targets = s[-1]["options"][cid]
                if cid in ("32179", "32184"):
                    self.assertCountEqual(targets, ["01101", "65033"])
                else:
                    self.assertEqual(set(targets), {"01126"})

    def test_contingency_plan_assigns_all_damage_before_resolving(self):
        s = self.play([HERO, 'puzzle.PutIntoPlay("01101")',
                       'puzzle.CreatePlayerDeck("01088","01089","01090","01088")',
                       *self.hand("16152"), self.use("16152", "Play")])
        self.assertNotIn("01101", s[-1]["minions"])
        self.assertEqual(s[-1]["villain_health"], s[-2]["villain_health"])
        self.assertEqual(len(s[-1]["hand"]), 1)

    def test_brazen_defense_interrupts_the_attack_and_prevents_damage(self):
        event_names = []
        def decide(prompt):
            if any(o["name"].startswith("Brazen_Defense") for o in prompt.options):
                event_names.append(prompt.event_name)
            return self.choices(responses=("32178",))(prompt)

        s = self.play([HERO, 'puzzle.PutIntoPlay("32178")', *self.hand("01088"),
                       'puzzle.CreateEncounterDeck("62030")', 'puzzle.DoAttack("01094")'],
                      choose_other=decide)
        self.assertEqual(event_names, ["WhenUnitWouldAttack"])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], 3)
        # Rhino's 2 ATK plus two printed boosts, minus three prevented.
        self.assertEqual(s[-2]["health"] - s[-1]["health"], 1)
        self.assertNotIn("32178", s[-1]["controlled"])

    def test_spent_upgrades_use_the_actual_printed_copy_and_player(self):
        for cid, campaign, initial, expected in (
            ("32181", "mutant_genesis", {ROLES: "32184"}, {ROLES: "32184;32181"}),
            ("04156", "rise_of_red_skull", {"Player 1 Tech Upgrade": "04156"},
             {"Player 1 tech upgrade removed from campaign": "Yes"}),
            ("04156", "", {}, {}),
        ):
            with self.subTest(card=cid, campaign=campaign):
                def setup(scene):
                    if campaign:
                        scene.rules.append("mode_campaign")
                    scene.campaign.campaign_id = campaign
                    scene.campaign.campaign_log = initial.copy()
                use = self.use("64001a", "Attack", "01094") if cid == "32181" else self.use(cid)
                s = self.play([HERO, f'puzzle.PutIntoPlay("{cid}")', use], configure_scene=setup,
                              choose_other=self.choices(responses=(cid,)))
                self.assertEqual(s[-1]["updates"], expected)
                self.assertNotIn(cid, s[-1]["controlled"])

    def test_spending_war_cry_records_the_role_card_and_gives_tough(self):
        def setup(scene):
            scene.rules.append("mode_campaign")
            scene.campaign.campaign_id = "mutant_genesis"
        s = self.play([HERO, 'puzzle.PutIntoPlay("32180")', *self.hand("64003"),
                       self.use("64003", "Play", "01094")], configure_scene=setup)
        self.assertEqual(s[-1]["updates"], {ROLES: "32180"})
        self.assertNotIn("32180", s[-1]["controlled"])
        self.assertEqual(s[-1]["tough"], 1)

    def test_restored_hp_is_capped_and_obligations_follow_the_correct_player(self):
        scene = SceneLoader.NewScene("absorbing_man_expert", None, ["spider_man", "captain_marvel"], 103)
        scene.rules = ["v16_all", "v18_timing", "mode_campaign"]
        scene.campaign.campaign_id = "rise_of_red_skull"
        scene.campaign.campaign_log = {
            "Player 1 Remaining hit points": "18", "Player 2 Remaining hit points": "4",
            "Player 1 Obligations": "04163", "Player 2 Obligations": "04164; 04165; 04166;",
        }
        devices = HeadlessDeviceManager(stop_when=lambda p: p.event_name == "WhenPlayerInTurn")
        with contextlib.redirect_stdout(io.StringIO()):
            world = run_scene_with_devices(scene, devices).world
        self.assertIsNotNone(devices.stopped_prompt)
        first, second = world.const_seat_order_players
        self.assertEqual(first.GetIdentity().health, first.GetIdentity().max_health)
        self.assertEqual(second.GetIdentity().health, second.GetIdentity().max_health)
        self.assertEqual(world.campaign_updates, {"Player 2 Obligations": "04164;04165;04166;04163"})

    def test_zemo_prepares_one_board_and_only_earned_evidence(self):
        for campaign, expert in ((False, False), (True, False), (True, True)):
            with self.subTest(campaign=campaign, expert=expert):
                name = "baron_zemo_expert" if expert else "baron_zemo"
                scene = SceneLoader.NewScene(name, None, ["spider_man", "captain_marvel"], 103)
                scene.rules = ["v16_all", "v18_timing"]
                if campaign:
                    scene.rules.append("mode_campaign")
                    scene.campaign.campaign_id = "agents_of_shield"
                    scene.campaign.campaign_log = {"Evidence Seed": "42",
                        "Scenario 4 Chief Medical Officer Secret Counters": "1"}
                devices = HeadlessDeviceManager(stop_when=lambda p: p.event_name == "WhenPlayerInTurn")
                with contextlib.redirect_stdout(io.StringIO()):
                    world = run_scene_with_devices(scene, devices).world
                self.assertIsNotNone(devices.stopped_prompt)
                cards = [c.face for c in world.object_manager.card_dict.values()]
                members = [f for f in cards if f.paper.card_id[:5] in ("50181", "50182", "50183")]
                self.assertEqual(len(members), 3)
                self.assertTrue(all(f.IsInPlay() for f in members))
                secrets = sorted(f.GetCounters("secret") for f in members)
                self.assertEqual(secrets, [0, 0, 1] if campaign else [2, 2, 2])
                evidence = [f.paper.card_id for f in cards if f.paper.set_name == "Executive Board Evidence"]
                self.assertCountEqual(evidence, [str(i) for i in range(50185, 50194)])
                self.assertFalse(any("search_their_collection" in o["name"]
                                     for p in devices.prompts for o in p.options))

    def test_earned_evidence_waits_for_both_mulligans_then_expert_healing(self):
        scene = SceneLoader.NewScene("batroc_expert", None, ["spider_man", "captain_marvel"], 103)
        scene.rules = ["v16_all", "v18_timing", "mode_campaign"]
        scene.campaign.campaign_id = "agents_of_shield"
        scene.campaign.campaign_log = {"Evidence Seed": "42", "Evidence Earned": "50185",
                                       "Player 1 Remaining hit points": "5"}
        devices = HeadlessDeviceManager(stop_when=lambda p: p.event_name == "WhenPlayerInTurn")
        with contextlib.redirect_stdout(io.StringIO()):
            run_scene_with_devices(scene, devices)
        names = [p.options[0]["name"].lower().replace("_", " ") for p in devices.prompts if p.options]
        mulligans = [i for i, name in enumerate(names) if "mulligan" in name]
        evidence = [i for i, name in enumerate(names) if "search their collection" in name]
        recovery = [i for i, name in enumerate(names) if "environment to heal" in name]
        self.assertEqual((len(mulligans), len(evidence), len(recovery)), (2, 2, 1))
        self.assertLess(max(mulligans), min(evidence))
        self.assertLess(max(evidence), min(recovery))

    def test_accusation_uses_the_evidence_combination_and_counts_the_officer(self):
        # The default choices guess Medical. Seed 80 matches all three icons.
        # Seed 12 changes only opportunity, implicating Tactical instead.
        for seed, expected in (("80", [0, 0, 0]), ("12", [5, 2, 2])):
            with self.subTest(seed=seed):
                scene = SceneLoader.NewScene("baron_zemo", None, ["spider_man", "captain_marvel"], 103)
                scene.rules = ["v16_all", "v18_timing", "mode_campaign"]
                scene.campaign.campaign_id = "agents_of_shield"
                scene.campaign.campaign_log = {"Evidence Seed": seed}
                advanced = False

                def choose(prompt):
                    nonlocal advanced
                    if prompt.event_name != "WhenPlayerInTurn":
                        return HeadlessDeviceManager._DefaultChoice(prompt)
                    if advanced:
                        return None
                    advanced = True
                    Engine.game.controller_manager.console.SetCommand(
                        'puzzle.FindOrCreateFace("50167b").Advance("2A",DebugRule(hero))',
                        Engine.game.world)
                    return CommandDescriptor()

                with contextlib.redirect_stdout(io.StringIO()):
                    world = run_scene_with_devices(scene, HeadlessDeviceManager(choice_provider=choose)).world
                self.assertEqual([f.paper.card_id for f in world.area_schemes_main.Get()], ["50169b"])
                members = {c.face.paper.card_id[:5]: c.face for c in world.object_manager.card_dict.values()
                           if c.face.paper.card_id[:5] in ("50181", "50182", "50183")}
                self.assertEqual([members[k].GetCounters("secret") for k in sorted(members)], expected)

    def test_save_only_the_winning_live_campaign_without_overwriting_edits(self):
        initial = {ROLES: "32184", "Player 1 Role": "Commander"}
        campaign = SimpleNamespace(campaign_id="mutant_genesis", campaign_log=initial.copy())
        world = SimpleNamespace(
            rule=SimpleNamespace(mode_campaign=SimpleNamespace(val=True)),
            scene=SimpleNamespace(is_puzzle=False, campaign=campaign),
            game_over=SimpleNamespace(players_won=True, is_game_exit_or_undo=False),
            controller_manager=SimpleNamespace(replay=SimpleNamespace(is_replay=False)),
            campaign_updates={ROLES: "32184;32181"})
        with tempfile.TemporaryDirectory() as folder, patch("game.test.Test.IsInTesting", return_value=False):
            path = str(Path(folder) / "campaign.json")
            CampaignSettings.Update("mutant_genesis", initial, path)
            for obj, key in ((world.rule.mode_campaign, "val"), (world.game_over, "players_won"),
                             (world.game_over, "is_game_exit_or_undo"), (world.scene, "is_puzzle"),
                             (world.controller_manager.replay, "is_replay")):
                with patch.object(obj, key, not getattr(obj, key)):
                    self.assertFalse(CampaignSettings.RecordVictory(world, path))
            self.assertTrue(CampaignSettings.RecordVictory(world, path))
            self.assertEqual(campaign.campaign_log, initial)
            self.assertEqual(CampaignSettings.Load(path)["mutant_genesis"],
                             {**initial, **world.campaign_updates})
            CampaignSettings.Update("mutant_genesis", {"Player 1 Role": "Defender"}, path)
            self.assertFalse(CampaignSettings.RecordVictory(world, path))
            CampaignSettings.Clear("mutant_genesis", path)
            self.assertFalse(CampaignSettings.RecordVictory(world, path))
            self.assertEqual(CampaignSettings.Load(path), {})
