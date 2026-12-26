"""Normal catalog, starter-deck launch and artwork coverage for the two packs."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import tempfile
from unittest.mock import patch

from PIL import Image

from engine import Engine
from engine.file import Cache
from engine.file.artwork import ArtworkManifest, ArtworkLibrary, ArtworkError
from engine.file.artwork_selection import required_images
from engine.lib import Json
from engine.log import Log, Notify
from cards.database import CardsDB
from game.scene import SceneLoader
from game.scene.replay.operation import CommandDescriptor
from game.test.headless import HeadlessDeviceManager
from game.test.v18_timing_harness import initialize_database, run_scene_with_devices
from game.world.world_render import WorldRender

from unit_test.jj_luke_gameplay_helpers import Gameplay
from game.card.factory import CardFactory
from game.operate.worlds import Worlds
from build import Build

ROOT = Path(__file__).resolve().parents[1]
HEROES = (("elektra", "Elektra", "63001b"), ("iron_fist", "Iron Fist", "64001b"))


class TestPackRegistration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Avoid mutating the catalogs used by other artwork tests.
        stack = contextlib.ExitStack()
        cls.addClassCleanup(stack.close)
        for name in ("papers", "ability_link_cards", "full_link_cards",
                     "sets_cards", "linked_papers", "ability_cache"):
            stack.enter_context(patch.object(CardsDB, name, {}))
        for name, value in (("cards_custom_files", []), ("cards_json_file", ""),
                            ("checksum_ok", True)):
            stack.enter_context(patch.object(CardsDB, name, value))
        stack.enter_context(patch.object(Cache, "link_pic", {}))
        initialize_database()

    def test_cooperative_start_and_dependencies(self):
        slugs = [slug for slug, _, _ in HEROES]
        game = self.run_normal_game(slugs, through_round=True)
        self.assertEqual(game.world.round_id, 2)
        scene = SceneLoader.NewScene("rhino", None, slugs, 6364)
        manifest = ArtworkManifest.load(ROOT / "data/artwork-manifest.json")
        images = required_images(scene, manifest.data, kind="scene")
        self.assertTrue({"63002", "63003", "63004", "64026", "64029"} <= set(images))
        for cid in images:
            self.assertIsNotNone(manifest.canonical_id(cid), cid)

    def test_pinned_single_face_installation(self):
        def encode(image):
            stream = io.BytesIO()
            image.save(stream, format="PNG", compress_level=0)
            return stream.getvalue()

        src = Image.new("RGB", (6, 4), "white")
        src.putpixel((5, 1), (0, 0, 0))
        raw = encode(src)
        rotated = encode(src.transpose(Image.Transpose.ROTATE_90))
        meta = dict(schema_version=1, catalog_id="test-face", release_ready=True,
            cards={"63034": dict(sha256=hashlib.sha256(rotated).hexdigest(), bytes=len(rotated),
                format="png", width=4, height=6, pack_id="face")},
            packs={"face": dict(encoding="image", rotate=90, url="https://example.com/face.png",
                files=["63034"], sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))})
        with tempfile.TemporaryDirectory() as folder:
            library = ArtworkLibrary(ArtworkManifest(meta), folder)
            path = Path(folder) / "face.png"
            path.write_bytes(raw[:-1] + b"x")
            with self.assertRaises(ArtworkError):
                library._extract("face", path)
            self.assertIsNone(library.get_image("63034"))
            path.write_bytes(raw)
            library._extract("face", path)
            self.assertEqual(library.get_image("63034"), rotated)

    def run_normal_game(self, heroes, through_round=False):
        scene=SceneLoader.NewScene("rhino",None,heroes,610620)
        scene.campaign.expert=False
        # No experimental metadata loader, injected hero descriptor or test-rule override.
        def choose(prompt):
            self.assertLess(len(devices.prompts),100)
            if prompt.event_name=="WhenPlayerInTurn":
                if not through_round or Engine.game.world.round_id>=2:
                    return None
                return CommandDescriptor()
            return CommandDescriptor() if prompt.show_cancel else HeadlessDeviceManager._DefaultChoice(prompt)
        devices=HeadlessDeviceManager(choice_provider=choose)
        with (contextlib.redirect_stdout(io.StringIO()), patch.object(WorldRender,"ErrorOccurred") as errors,
              patch.object(Log,"Warn") as warnings, patch.object(Notify,"Game") as notices,
              patch.object(Engine,"SaveCrash")):
            game=run_scene_with_devices(scene,devices)
        errors.assert_not_called()
        warnings.assert_not_called()
        notices.assert_not_called()
        self.assertIsNotNone(devices.stopped_prompt)
        self.assertEqual(devices.stopped_prompt.event_name,"WhenPlayerInTurn")
        self.assertEqual(game.world.event_manager.timing_occurrences,[])
        return game

    def test_both_normal_starters_launch_and_complete_a_round(self):
        for slug, name, identity in HEROES:
            with self.subTest(hero=name):
                game=self.run_normal_game([slug],through_round=True)
                player=game.world.const_players[0]
                self.assertEqual(player.name,name)
                self.assertEqual(player.GetIdentity().paper.card_id,identity)
                self.assertEqual(game.world.round_id,2)
                if slug == "elektra":
                    self.assertEqual(sorted(c.paper.card_id for c in player.additional_deck.Get()),
                                     ["63002", "63002", "63003", "63003", "63004", "63004"])

HERO = 'puzzle.ChangeFormFor(0,"Hero")'


class TestNewPacks(Gameplay, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cards = json.loads((ROOT / "data/cards.json").read_text(encoding="utf8"))
        cls.data = {slug: cards[slug] for slug in ("elektra", "iron_fist")}

    def observe(self, world, player, prompt):
        snapshot = super().observe(world, player, prompt)
        snapshot.update(chi=player.GetIdentity().GetCounters("chi"),
                        ninja=player.additional_deck.GetSize(),
                        boost=player.GetIdentity().components.boostable.GetDeck().GetSize())
        return snapshot

    def test_all_faces(self):
        world = SimpleNamespace(GetPlayerNumIcon=lambda: 2)
        manifest = ArtworkManifest.load(ROOT / "data/artwork-manifest.json")
        self.assertEqual(sum(map(len, self.data.values())), 74)
        for pack, cards in self.data.items():
            for card in cards:
                cid = card["card_id"]
                with self.subTest(card=cid), patch.object(Build, "release", False):
                    face = CardFactory.CreateFace(CardsDB.papers[cid], world)
                    self.assertTrue(face.ability.abilities)
                    self.assertIn(manifest.canonical_id(cid), manifest.cards)

    def test_catalog(self):
        for path in ("cards.json", "sets_info.json"):
            self.assertEqual(Json.LoadInternal(str(ROOT/"data"/path))[1], "Ok")
        for pack in self.data:
            deck = json.loads((ROOT/f"deck/starter/{pack}.json").read_text())
            self.assertEqual((len(deck["hero_deck"]),len(deck["player_deck"])),(15,25))
            self.assertEqual(len(deck["nemesis_set"]),5)
            self.assertEqual(deck["nemesis_set"], json.loads(
                (ROOT/f"data/nemesis/{pack}_nemesis.json").read_text())["encounters"])

    def test_all_playable_cards_in_hand(self):
        for pack, cards in self.data.items():
            with self.subTest(pack=pack):
                ids = [c["card_id"] for c in cards if "RES" in c["desc"]]
                self.run_commands(pack, [*self.hand(*ids), HERO])

    def test_enter_play(self):
        for pack, cards in self.data.items():
            for card in cards:
                if card["type"] in ("Ally", "Upgrade", "Support", "PlayerSideScheme",
                                    "Minion", "SideScheme", "Attachment"):
                    cid = card["card_id"]
                    with self.subTest(card=cid):
                        self.run_commands(pack, [HERO, f'puzzle.PutIntoPlay("{cid}")'])

    def test_ninja_attack(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.CreateEncounterDeck("63003")', self.use("63001a","Attack","01094")])
        self.assertEqual(s[-1]["ninja"], 7)
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"], 4)
        self.assertEqual(s[-1]["boost"], 0)

    def test_ninja_thwart(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PlaceThreat("01097b",4)', 'puzzle.CreateEncounterDeck("63003")',
                       self.use("63001a","Thwart")])
        self.assertEqual(s[-2]["main_threat"]-s[-1]["main_threat"], 3)

    def test_iron_fist_chi(self):
        self.pack = "iron_fist"
        s = self.play([HERO, *self.hand("64010"), self.use("64010","Play")],
                      choose_other=self.choices(responses=("64001a",)))
        self.assertEqual(s[-1]["chi"],1)

    def test_dragon_punch(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.Counter(hero,"chi",3)', *self.hand("64003","01088"),
                       self.use("64003","Play","01094")], choose_other=self.choices(names=("Spend 3 chi",)))
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], 8)
        self.assertEqual(s[-1]["chi"],0)
        self.assertTrue(self.face(s[-1],"01094")["stunned"])

    def test_ninja_cancel(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.CreateEncounterDeck("63003")', self.use("63001a","Attack","01094")],
                      choose_other=self.choices(responses=("63001a",)))
        self.assertEqual(s[-1]["ninja"], 6)
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"], 2)

    def test_form_change_and_white_tiger(self):
        self.pack = "elektra"
        s = self.play(['puzzle.PutIntoPlay("63011")', self.use("63001b", "Change_Form")],
            choose_other=self.choices(responses=("63001b", "63011")))
        self.assertEqual(s[-1]["ninja"], 4)

    def test_queued_boost_and_villainous_stack(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.CreateEncounterDeck("63004","63003")',
                       *self.hand("63006","01088"), self.use("63006","Play"),
                       self.use("63001a","Attack","01094")])
        self.assertEqual(s[-2]["boost"],1)
        self.assertEqual(s[-1]["boost"],0)
        self.assertEqual(s[-1]["tough"],1)
        self.assertEqual(s[-1]["ninja"],8)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],4)

    def test_black_cat(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("63016")', 'puzzle.CreateEncounterDeck("63030")',
                       self.use("63016","Attack","01094")])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],4)

    def test_hand_minions(self):
        self.pack = "elektra"
        s = self.play(['puzzle.PutIntoPlay("63032")','puzzle.PutIntoPlay("63030")',
                       'puzzle.PutIntoPlay("63033")','puzzle.PutIntoPlay("63031")'])
        self.assertEqual(self.face(s[-1],"63032")["sch"],3)
        self.assertEqual(self.face(s[-1],"63033")["sch"],2)

    def test_davos(self):
        self.pack = "iron_fist"
        s = self.play(['puzzle.Reveal("64027")', 'puzzle.Damage("64027",4)'])
        self.assertEqual(self.face(s[-1],"64027")["hp"],5)
        davos = self.last_game.world.GetFirstPlayer().GetEngagedMinions()[0]
        self.assertEqual(davos.GetPlacedCardArea().GetSize(),2)

    def test_lack_of_chi(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.Counter(hero,"chi",3)', 'puzzle.Reveal("64026")',
                       'puzzle.Counter(hero,"chi",1)', 'puzzle.Counter(hero,"chi",1)'])
        self.assertEqual([x["chi"] for x in s[-3:]], [0,0,1])

    def test_excess_chi(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.Damage(hero,4)', 'puzzle.Counter(hero,"chi",7)', "END_TURN"])
        self.assertEqual(s[-1]["chi"],4)

    def test_free_technique(self):
        self.pack = "iron_fist"
        s = self.play(['puzzle.CreatePlayerDiscardPile("64010")', self.use("64001b","Action")])
        self.assertTrue(set(s[-1]["controlled"]) & {"64008","64009","64010","64011","64012"})
        self.assertNotIn(("64001b","Action"), s[-1]["actions"])
        self.assertEqual(s[-1]["chi"],0)

    def test_multihit(self):
        self.pack = "iron_fist"
        for cid,count in (("64004",3),("64023",2)):
            with self.subTest(card=cid):
                s = self.play([HERO,*self.hand(cid, "01088"),self.use(cid, "Play","01094")])
                self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],count)

    def test_guard_blocks_follow_up_attack_choices(self):
        for card, damage in (("63017", 3), ("64004", 3), ("64023", 2)):
            with self.subTest(card=card):
                self.pack = "elektra" if card == "63017" else "iron_fist"
                s = self.play([HERO, 'puzzle.PutIntoPlay("01101")', *self.hand(card, "01088"),
                               self.use(card, "Play", "01101")])
                self.assertEqual(s[-2]["villain_health"], s[-1]["villain_health"])
                self.assertEqual(sum(f["hp"] for f in s[-1]["field"] if f["cid"] == "01101"), 3 - damage)

    def test_tough_blocks_combo_move_together_but_only_one_fists_of_fury_hit(self):
        for pack, card, damage in (("elektra", "63017", 0), ("iron_fist", "64004", 2)):
            with self.subTest(card=card):
                self.pack = pack
                s = self.play([HERO, 'puzzle.Tough("01094")', *self.hand(card, "01088"),
                               self.use(card, "Play", "01094")])
                self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], damage)

    def test_defeating_guard_opens_later_hits(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.PutIntoPlay("01101")', 'puzzle.Damage("01101",2)',
                       *self.hand("64004", "01088"), self.use("64004", "Play", "01101")])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], 2)

    def test_chain_reaction_cannot_skip_a_remaining_guard(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("01101")', 'puzzle.PutIntoPlay("63032")',
                       'puzzle.Damage("63032",1)', *self.hand("63018","01088"),
                       self.use("63018","Play","63032")])
        self.assertEqual(s[-2]["villain_health"], s[-1]["villain_health"])
        self.assertEqual(self.face(s[-1],"01101")["hp"], 1)

    def test_raising_hell_respects_guard_before_play_and_during_damage(self):
        self.pack = "iron_fist"
        s = self.play([HERO, *self.hand("60011", "01088"),
                       'puzzle.FindOrCreateFace("60005").AttachTo2(puzzle.FindOrCreateFace("01094"),DebugRule(hero))',
                       'puzzle.PutIntoPlay("01101")',
                       'puzzle.FindOrCreateFace("60031").AttachTo2(puzzle.FindOrCreateFace("01101"),DebugRule(hero))',
                       self.use("60011","Play")])
        self.assertIn(("60011","Play"), s[-4]["actions"])
        self.assertNotIn(("60011","Play"), s[-3]["actions"])
        self.assertEqual(s[-2]["villain_health"], s[-1]["villain_health"])
        self.assertEqual(self.face(s[-1],"01101")["hp"], 1)

    def test_sai(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63012")',*self.hand("63009","63006","01088"),
                       self.use("63012",target="01094"),("63009","Play","01094")])
        self.assertEqual(s[-2]["costs"]["63009"],["0"])
        self.assertEqual(s[-2]["costs"]["63006"],["0"])
        self.assertEqual(s[-1]["costs"]["63006"],["1"])
        self.assertEqual(s[-1]["ninja"],5)

    def test_persistent_techniques(self):
        self.pack = "iron_fist"
        s = self.play(['puzzle.PutIntoPlay("64010")','END_TURN'])
        self.assertIn("64010",s[-1]["controlled"])
        s = self.play([HERO,'puzzle.PutIntoPlay("64010")','END_TURN'])
        self.assertNotIn("64010",s[-1]["controlled"])


    def test_revealed_ninja(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.Reveal("63002")'])
        self.assertEqual(s[-1]["boost"], 1)

    def test_defensive_ninja_strike(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.CreateEncounterDeck("63003")', 'puzzle.Boost("63031")'],
            choose_other=self.choices(names=("Defense",)))
        self.assertEqual(s[-1]["health"],9)
        self.assertEqual(s[-1]["ninja"],7)

    def test_technique_costs(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.Counter(hero,"chi",4)', 'puzzle.PutIntoPlay("64009")',
                       self.use("64009"), 'puzzle.PutIntoPlay("64010")', 'puzzle.SetThreat("01097b",3)',
                       self.use("64010"), 'puzzle.PutIntoPlay("64011")', self.use("64001a","Attack"),self.use("64011")])
        self.assertEqual(s[-1]["chi"],0)
        self.assertEqual(s[-1]["main_threat"],2)
        self.assertFalse(s[-1]["exhausted"])

    def test_channel(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.Counter(hero,"chi",1)','puzzle.PutIntoPlay("64008")',
                       self.use("64001a","Attack")],choose_other=self.choices(responses=("64008",)))
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],4)
        self.assertEqual(s[-1]["chi"],0)

    def test_defenders(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64022")',*self.hand("64003","64033"),
                       self.use("64003","Play","01094")])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],2)
        self.assertEqual(self.face(s[-1],"64001a")["defense"],3)

    def test_iron_fist_allies(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.PutIntoPlay("64021")', 'puzzle.PutIntoPlay("64014")',
                       self.use("64001a","Attack","01094"),self.use("64021","Attack","01094"),
                       self.use("64014","Attack","01094")],choose_other=self.choices(responses=("64014",)))
        self.assertEqual(self.face(s[-1],"64021")["hp"],3)
        self.assertTrue(self.face(s[-1],"01094")["stunned"])

    def test_exact_defense(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64018")','puzzle.Boost("63029")'],
            choose_other=self.choices(names=("Defense",),responses=("64018",)))
        self.assertEqual(s[-1]["health"],10)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],2)

    def test_bystander(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64013")','puzzle.Boost("63031")'])
        self.assertEqual(s[-1]["health"],7)
        self.assertNotIn("64013",s[-1]["controlled"])

    def test_steel_serpent(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.Reveal("64027")','puzzle.PutIntoPlay("64029")',
                       'puzzle.DoAttack("64027")'])
        self.assertEqual(s[-1]["health"],5)

    def test_shang_chi(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63015")',self.use("63015",target="01094"),
                       self.use("63015",target="01094")])
        self.assertEqual(s[-3]["villain_health"] - s[-1]["villain_health"],2)
        self.assertNotIn("63015",[cid for cid,name in s[-1]["actions"] if name=="Action"])

    def test_chain_and_killer_blow(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("63032")', 'puzzle.Damage("63032",1)',
                       *self.hand("63018","01088"), self.use("63018","Play","63032")])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],2)
        s = self.play([HERO, 'puzzle.PutIntoPlay("63032")', *self.hand("63007","01088"),
                       self.use("63007","Play","63032")])
        self.assertEqual(s[-1]["ninja"],5)

    def test_sidewinder_escaping_does_not_count_as_a_defeat(self):
        self.pack = "elektra"
        for cid in ("63007", "63018"):
            with self.subTest(card=cid):
                s = self.play([HERO, 'puzzle.PutIntoPlay("62033")',
                               'puzzle.CreateEncounterDeck("62030","62030")',
                               *self.hand(cid, "01088"), self.use(cid,"Play","62033")])
                self.assertIn("62033", s[-1]["encounters"])
                self.assertEqual(s[-1]["ninja"], s[-2]["ninja"])
                self.assertEqual(s[-1]["villain_health"], s[-2]["villain_health"])

    def test_linked_treacheries(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.Damage(hero,4)','puzzle.Reveal("63036")',
                       'puzzle.SetThreat("01097b",5)','puzzle.Reveal("63037")','puzzle.Reveal("63035")'])
        self.assertEqual(s[-1]["health"],9)
        self.assertEqual(s[-1]["main_threat"],2)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],4)


    def test_moondragon(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("63038")',self.use("63038","Attack","01094")],
            choose_other=self.choices(responses=("63038",), names=("+2",)))
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],3)
        self.assertEqual(self.face(s[-1],"63038")["hp"],2)

    def test_nerve_strike(self):
        self.pack = "elektra"
        s = self.play([HERO,*self.hand("63019","01088"),self.use("63019","Play","01094")],
                      choose_other=self.choices(names=("Confused",)))
        self.assertEqual(s[-2]["costs"]["63019"],["2"])
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],2)
        self.assertTrue(self.face(s[-1],"01094")["confused"])

    def test_double_cross(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("63034")',*self.hand("64005","01088"),
                       self.use("64005","Play","63034")])
        self.assertNotIn("63034",s[-1]["side_schemes"])
        deck = Worlds.GetAllVillains(self.last_game.world)[0].encounter_deck
        self.assertTrue({"63035","63036","63037"} <= {x.paper.card_id for x in deck.GetTops(13)})

    def test_defense_tonfa(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64020")','puzzle.Boost("63032")'],
            choose_other=self.choices(names=("Defense","+1 DEF"),responses=("64020",)))
        self.assertEqual(s[-1]["health"],10)
        self.assertTrue(self.face(s[-1],"64020")["exhausted"])

    def test_sensei(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64032")','puzzle.PutIntoPlay("64021")',
                       'puzzle.PutIntoPlay("63032")','puzzle.Damage("63032",1)',
                       self.use("64021","Attack","63032")])
        self.assertEqual(self.face(s[-1],"64021")["hp"],3)

    def test_altar(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63010")','puzzle.Damage(hero,10)'],
                       choose_other=self.choices(responses=("63010",)))
        self.assertEqual(s[-1]["health"],9)
        self.assertIn("63028",[card["cid"] for card in s[-1]["field"]])
        self.assertNotIn("63010",s[-1]["controlled"])

    def test_shuriken(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63021")',*[self.use("63021",target="01094")]*3])
        self.assertEqual(s[-4]["villain_health"] - s[-1]["villain_health"],3)
        self.assertNotIn("63021",s[-1]["controlled"])

    def test_deep_breathing(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.CreatePlayerDeck("64011","01088","01089")',
                       *self.hand("64002"),self.use("64002","Play")])
        self.assertIn("64011",s[-1]["hand"])
        self.assertIn("01088",s[-1]["discard"])

    def test_ninja_stars_when_enemy_attacks(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.Boost("63002")','puzzle.CreateEncounterDeck("63031")',
                       self.use("63001a","Attack","01094")])
        self.assertEqual(s[-2]["boost"], 1)
        self.assertEqual(len(s[-1]["hand"])-len(s[-2]["hand"]),2)
        self.assertEqual(s[-1]["ninja"],7)

    def test_martial_combo(self):
        self.pack = "elektra"
        s = self.play([HERO,*self.hand("63017","01088"),self.use("63017","Play","01094")])
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],3)

    def test_hero_form_history(self):
        self.pack = "elektra"
        s = self.play([*self.hand("63013"),HERO,self.use("63013","Play"), 'puzzle.ChangeFormFor(0,"Identity")'])
        self.assertNotIn("63013",s[1]["costs"])
        self.assertNotIn("63013",s[-1]["controlled"])

    def test_restore_attacks(self):
        self.pack = "iron_fist"
        def select_both(prompt):
            option = prompt.options[0]
            if option["name"] == "Alter-Ego_Action":
                return CommandDescriptor(HeadlessDeviceManager._DescriptorId(option),
                                         [str(t) for t in option["all_legal_targets"]], [])
            return NotImplemented

        s = self.play(['puzzle.PutIntoPlay("64025")','puzzle.CreatePlayerDiscardPile("64003","64004")',
                       self.use("64025")], choose_other=select_both)
        self.assertTrue(self.face(s[-1],"64025")["exhausted"])
        self.assertEqual(s[-1]["discard"], [])
        self.assertCountEqual(s[-1]["deck"], [*s[-2]["deck"], "64003", "64004"])

    def test_technique_resource(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.Counter(hero,"chi",2)','puzzle.PutIntoPlay("64012")',
                       *self.hand("64003"),self.use("64003","Play","01094")])
        self.assertEqual(s[-1]["chi"],0)
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],2)


    def test_flow_of_battle(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63020")','puzzle.PutIntoPlay("63032")',
                       *self.hand("63009","01088"),self.use("63009","Play","63032")],
            choose_other=self.choices(responses=("63020",)))
        self.assertEqual(len(s[-1]["hand"]),3)
        self.assertNotIn("63020",s[-1]["controlled"])

    def test_demoralize(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.CreateEncounterDeck("63031")',*self.hand("64016"),
                       self.use("64016","Play","01094")])
        self.assertEqual(s[-1]["health"],6)
        self.assertTrue(self.face(s[-1],"01094")["confused"])

    def test_book_and_lei_kung(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.Counter(hero,"chi",1)','puzzle.PutIntoPlay("64006")',
                       'puzzle.PutIntoPlay("64007")','puzzle.CreatePlayerDiscardPile("64009")',
                       self.use("64007"),self.use("64006")])
        self.assertIn("64009",s[-1]["controlled"])
        self.assertEqual(s[-1]["chi"],0)
        self.assertEqual(len(s[-1]["hand"])-len(s[-2]["hand"]),1)

    def test_temporary_responses_include_playing_themselves(self):
        self.pack = "iron_fist"
        for cid in ("64019","64030"):
            with self.subTest(card=cid):
                s = self.play([HERO,'puzzle.Damage(hero,2)',*self.hand(cid,"01088"),self.use(cid,"Play")],
                              choose_other=self.choices(responses=(cid,)))
                self.assertEqual(s[-2]["costs"][cid],["1"])
                if cid == "64019":
                    self.assertEqual(s[-1]["health"],9)
                else:
                    self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],1)

    def test_conditioned_by_the_hand(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63005")','puzzle.Reveal("63028")',"END_TURN"])
        self.assertNotIn("63005",s[-1]["controlled"])

    def test_stealth_mastery(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63014")','puzzle.CreateEncounterDeck("63031")',
                       self.use("63001a","Attack","01094")],choose_other=self.choices(names=("Increase damage",)))
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],6)
        self.assertEqual(s[-1]["deck"][-1],"63014")

    def test_move_unseen_and_hunting_shadows(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.SetThreat("01097b",5)',*self.hand("63008","01088"),
                       self.use("63008","Play","01097b"), *self.hand("63023"),self.use("63023","Play")])
        self.assertEqual(s[-1]["main_threat"],1)
        self.assertEqual(s[-1]["ninja"],5)

    def test_the_way_of_things(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.SetThreat("01097b",5)','puzzle.Counter(hero,"chi",2)',
                       *self.hand("64005","01088"),self.use("64005","Play","01097b")],
                       choose_other=self.choices(names=("Spend 2 chi",)))
        self.assertEqual(s[-1]["chi"],0)
        self.assertEqual(s[-1]["main_threat"],1)

    def test_zen_like_calm(self):
        self.pack = "iron_fist"
        s = self.play([HERO,'puzzle.PutIntoPlay("64021")','puzzle.Damage("64021",1)',
                       'puzzle.Damage(hero,1)',*self.hand("64031"),self.use("64031","Play","64021")])
        self.assertEqual(self.face(s[-1],"64021")["hp"],3)
        self.assertEqual(s[-1]["health"],10)

    def test_zen_like_calm_requires_an_injured_martial_artist(self):
        self.pack = "iron_fist"
        s = self.play([HERO, *self.hand("64031"), 'puzzle.Damage(hero,1)'])
        self.assertNotIn(("64031","Play"), s[-2]["actions"])
        self.assertIn(("64031","Play"), s[-1]["actions"])

    def test_patrol_restricts_second_thwart_and_prevents_wasting_chi(self):
        self.pack = "iron_fist"
        for side, spent in (("01126", 2), ("01107", 0)):
            with self.subTest(side=side):
                s = self.play([HERO, 'puzzle.SetThreat("01097b",5)', 'puzzle.PutIntoPlay("65033")',
                               f'puzzle.PutIntoPlay("{side}")', 'puzzle.Counter(hero,"chi",2)',
                               *self.hand("64005","01088"), self.use("64005","Play",side)],
                              choose_other=self.choices(names=("Spend 2 chi",)))
                self.assertEqual(s[-1]["main_threat"], 5)
                self.assertEqual(s[-1]["chi"], 2 - spent)
                self.assertNotIn(side, s[-1]["side_schemes"])

    def test_removing_crisis_opens_main_scheme_for_second_thwart(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.SetThreat("01097b",5)', 'puzzle.PutIntoPlay("60094")',
                       'puzzle.SetThreat("60094",2)', 'puzzle.Counter(hero,"chi",2)',
                       *self.hand("64005","01088"), self.use("64005","Play","60094")],
                      choose_other=self.choices(names=("Spend 2 chi",)))
        self.assertNotIn("60094", s[-1]["side_schemes"])
        self.assertEqual(s[-1]["main_threat"], 3)
        self.assertEqual(s[-1]["chi"], 0)

    def test_enemy_only_boost_on_hero(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.CreateEncounterDeck("60090")', self.use("63001a","Attack","01094")])
        self.assertEqual(s[-1]["boost"],0)
        self.assertEqual(s[-1]["tough"],0)


    def test_defenders_from_another_player(self):
        self.pack = "iron_fist"
        def two_players(scene):
            scene.players.append(SceneLoader.NewScene("rhino",None,["elektra"],6364).players[0])
        s = self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")','puzzle.ClearHandFor(1)',
                       'puzzle.CreateHandCardsFor(1,"64033")',*self.hand("64004"),
                       self.use("64004","Play","01094")],configure_scene=two_players)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],3)
        self.assertEqual(s[-1]["players"][1]["hand"],[])

    def test_iron_fist_ally_is_distinct_from_danny(self):
        self.pack = "iron_fist"
        s = self.play([HERO,*self.hand("64014","01088","01089"),self.use("64014","Play")])
        self.assertIn("64014",s[-1]["controlled"])

    def test_daredevil_prepares_next_boost(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63005")','puzzle.CreateEncounterDiscardPile("63030")',
                       self.use("63005","Attack","01094"),self.use("63001a","Attack","01094")],
                       choose_other=self.choices(responses=("63005",)))
        self.assertEqual(s[-2]["villain_health"]-s[-1]["villain_health"],4)

    def test_allied_stone_heals(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.PutIntoPlay("63022")','puzzle.Damage("63022",2)',
                       'puzzle.PutIntoPlay("63032")','puzzle.Damage("63032",1)',
                       self.use("63022","Attack","63032")], choose_other=self.choices(responses=("63022",)))
        # Stone heals to 3 before paying 2 consequential damage.
        self.assertEqual(self.face(s[-1],"63022")["hp"],1)

    def test_crane_boost_tucked_after_activation(self):
        self.pack = "iron_fist"
        self.play([HERO,'puzzle.PutIntoPlay("64027")','puzzle.Boost("64028")'])
        davos = self.last_game.world.GetFirstPlayer().GetEngagedMinions()[0]
        self.assertEqual(davos.GetPlacedCardArea().GetSize(),1)

    def test_countered_aka(self):
        self.pack = "elektra"
        s = self.play([HERO,'puzzle.CreateEncounterDeck("63029")',self.use("63001a","Attack","01094")],
                      choose_other=self.choices(responses=("63001a",)))
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],2)
        self.assertNotIn("63029",s[-1]["encounters"])

    def test_linked_boosts(self):
        self.pack = "elektra"
        for cid,status in (("63036","stunned"),("63037","confused")):
            with self.subTest(card=cid):
                s = self.play([HERO,f'puzzle.Boost("{cid}")'])
                self.assertTrue(self.face(s[-1],"01094")[status])
        s = self.play([HERO,'puzzle.CreateEncounterDeck("63035")',self.use("63001a","Attack","01094")])
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],3)

    def test_moon_knight(self):
        self.pack = "elektra"
        def choose(prompt):
            for option in prompt.options:
                if self.card_id(option) == "63039":
                    return self.descriptor(option)
            return NotImplemented
        s = self.play([HERO,'puzzle.PutIntoPlay("63039")', *self.hand("01090"),'puzzle.Boost("63031")'],
                      choose_other=choose)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"],2)

    def test_thunder_dojo_uses_active_players_discard(self):
        self.pack = "iron_fist"
        s = self.play(['puzzle.PutIntoPlayFor(1,"64025")', 'puzzle.CreatePlayerDiscardPile("64003")',
                       self.use("64025")], configure_scene=self.two_players)
        self.assertTrue(self.face(s[-1],"64025")["exhausted"])

    def with_partner(self, scene):
        other = "iron_fist" if self.pack == "elektra" else "elektra"
        scene.players.append(SceneLoader.NewScene("rhino", None, [other], 6364).players[0])

    def test_lethal_obligation_precedes_iron_fist_recovery(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")', 'puzzle.Reveal("63028")',
                       'puzzle.Counter("64001a","chi",5)', 'puzzle.Damage("64001a",9)',
                       "END_TURN", "END_TURN"], configure_scene=self.with_partner,
                      choose_other=self.choices(responses=("63028",)))
        self.assertEqual(s[-1]["round"], 2)
        self.assertEqual(len(s[-1]["players"]), 1)
        self.assertEqual(s[-1]["face"], "63001a")
        self.assertEqual(self.last_game_output.count("Iron Fist eliminated"), 1)


    def test_team_up_reprints(self):
        def use_attached_action(prompt):
            action = next(o for o in prompt.options if self.card_id(o) == "63027")
            cards = Engine.game.world.object_manager.card_dict
            self.assertEqual([cards[i].face.paper.card_id for i in action["all_legal_targets"]], ["01094"])
            return self.descriptor(action)

        for pack, partner, event in (("elektra", "63005", "63027"), ("iron_fist", "64022", "64024")):
            with self.subTest(event=event):
                self.pack = pack
                commands = [HERO, *self.hand(event), f'puzzle.PutIntoPlay("{partner}")', self.use(event, "Play")]
                if pack == "elektra":
                    commands.append(use_attached_action)
                s = self.play(commands, configure_scene=self.with_partner)
                self.assertNotIn((event, "Play"), s[3]["actions"])
                self.assertEqual(s[4]["villain_health"] - s[-1]["villain_health"], 3 if pack == "elektra" else 2)
                if pack == "iron_fist":
                    self.assertTrue(any(f["tough"] for f in s[-1]["field"] if f["cid"] != partner))

    def test_payment_from_all_three_resources(self):
        self.pack = "elektra"
        for cid in ("63024", "63025", "63026"):
            with self.subTest(resource=cid):
                s = self.play([HERO, *self.hand("63007", cid), self.use("63007", "Play", "01094")])
                self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], 5)
                self.assertIn(cid, s[-1]["discard"])

    def test_night_nurse_treats_elektra(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")', 'puzzle.Damage("63001a",2)',
                       'puzzle.Stun("63001a")', 'puzzle.PutIntoPlay("64017")',
                       self.use("64017", "Action", "63001a")], configure_scene=self.with_partner)
        self.assertTrue(self.face(s[-2], "63001a")["stunned"])
        self.assertFalse(self.face(s[-1], "63001a")["stunned"])
        self.assertEqual(self.face(s[-1], "63001a")["hp"], 8)

    def test_defiance_stops_ninja_transfer(self):
        self.pack = "iron_fist"
        self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")', *self.hand("64015"), 'puzzle.Boost("63003")'],
                  configure_scene=self.with_partner, choose_other=self.choices(responses=("64015",)))
        danny, elektra = self.last_game.world.const_seat_order_players
        self.assertIn("64015", [c.paper.card_id for c in danny.discard_pile.Get()])
        self.assertEqual(elektra.GetIdentity().components.boostable.GetDeck().GetSize(), 0)

    def test_iron_fist_reveals_ninja(self):
        self.pack = "iron_fist"
        for first in ("When Revealed", "Surge"):
            with self.subTest(first=first):
                s = self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")', 'puzzle.CreateEncounterDeck("63032","63033")',
                               'puzzle.Reveal("63004")'], configure_scene=self.with_partner,
                              choose_other=self.choices(names=(first,)))
                elektra = self.last_game.world.const_seat_order_players[1]
                boosts = elektra.GetIdentity().components.boostable.GetDeck()
                self.assertEqual([f.paper.card_id for f in boosts.Get()], ["63004"])
                self.assertEqual(s[-1]["boost"], 0)
                # Revealed outside the villain phase, Surge queues a facedown card.
                self.assertEqual(s[-1]["encounters"], ["63033"])

    def test_hand_katana_placement_and_removal(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("63032")', 'puzzle.PutIntoPlay("63029")',
                       'puzzle.Reveal("63031")', *self.hand("63025"), self.use("63031")],
                      configure_scene=self.with_partner)
        self.assertEqual(self.face(s[-2], "63029")["atk"], 4)
        self.assertEqual(self.face(s[-1], "63029")["atk"], 2)
        self.assertNotIn("63031", [f["cid"] for f in s[-1]["field"]])

    def test_hand_and_crane_minions_return_to_deck(self):
        self.pack = "iron_fist"
        for cid in ("63029", "63032", "63033", "64028"):
            with self.subTest(minion=cid):
                s = self.play([f'puzzle.PutIntoPlay("{cid}")', f'puzzle.Damage("{cid}",4)'],
                              configure_scene=self.with_partner)
                self.assertIn(cid, s[-2]["minions"])
                self.assertNotIn(cid, s[-1]["minions"])
                deck = Worlds.GetAllVillains(self.last_game.world)[0].encounter_deck
                self.assertIn(cid, [card.paper.card_id for card in deck.Get()])

    def test_shadow_of_the_past_iron_fist(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.Reveal("01190")'], configure_scene=self.with_partner)
        self.assertIn("64029", s[-1]["side_schemes"])
        davos = self.last_game.world.GetFirstPlayer().GetEngagedMinions()[0]
        self.assertEqual(davos.paper.card_id, "64027")
        self.assertEqual(davos.GetPlacedCardArea().GetSize(), 3)


    def test_enemy_boosts_go_to_elektra_during_iron_fists_attack_window(self):
        self.pack = "iron_fist"
        s = self.play([HERO, 'puzzle.ChangeFormFor(1,"Hero")', 'puzzle.Boost("63003")',
                       'puzzle.Boost("63029")'], configure_scene=self.with_partner)
        elektra = self.last_game.world.const_seat_order_players[1]
        boosts = elektra.GetIdentity().components.boostable.GetDeck()
        self.assertEqual([f.paper.card_id for f in boosts.Get()], ["63003"])
        self.assertEqual(s[-1]["players"][1]["encounters"], ["63029"])
        self.assertEqual(s[-1]["encounters"], [])
        self.assertEqual(s[-1]["health"], 6)

    def test_ninja_defense_counts_toward_redirection_mastery(self):
        self.pack = "elektra"
        s = self.play([HERO, 'puzzle.PutIntoPlay("64018")', 'puzzle.CreateEncounterDeck("63032","63003")',
                       'puzzle.Boost("63031")'], configure_scene=self.with_partner,
                      choose_other=self.choices(names=("Defense",), responses=("64018",)))
        self.assertEqual(s[-1]["health"], 9)
        self.assertEqual(s[-2]["villain_health"] - s[-1]["villain_health"], 4)
        self.assertEqual(self.face(s[-1], "63001a")["defense"], 1)
