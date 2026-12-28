"""Issue #152: different Wasp allies must be separate search choices."""
import contextlib
import copy
import io
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from engine import Engine
from engine.controller.manager import ControllerManager
from cards.database import CardsDB
from engine.lib import Json
from engine.log import Log, Notify
from game.deck.deck import Deck2
from game.scene.scene import Scene
from game.scene.replay.operation import CardEffectInt, CommandDescriptor, OperationDescriptor
from game.test.headless import HeadlessDeviceManager
from game.test.v18_timing_harness import initialize_database, run_scene_with_devices, validate_file
from game.world.world_render import WorldRender


FIXTURES = Path(__file__).parent / "fixtures"
WASPS = {8: "12002", 26: "13012"}


class TestDynamicDuoSameName(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database = contextlib.ExitStack()
        cls.addClassCleanup(database.close)
        # Repeated catalog initialization appends linked cards and changes IDs
        # in real saves. Keep the supplied replays isolated from other suites.
        for name in ("papers", "sets_cards", "linked_papers", "ability_cache",
                     "ability_link_cards", "full_link_cards"):
            database.enter_context(patch.object(CardsDB, name, {}))
        initialize_database()

    def run_scene(self, scene, choose=lambda prompt: None, *, undo_to=None):
        devices = HeadlessDeviceManager(choice_provider=choose)
        original_initialize_skip = ControllerManager.InitializeSkip

        def initialize_skip(manager, scene, state):
            original_initialize_skip(manager, scene, state)
            if undo_to is not None:
                manager.skip.SetSkipTo(undo_to)

        with (contextlib.redirect_stdout(io.StringIO()),
              patch("game.test.v18_timing_harness.initialize_database"),
              patch.object(ControllerManager, "InitializeSkip", new=initialize_skip),
              patch.object(WorldRender, "ErrorOccurred") as errors,
              patch.object(Log, "Warn") as warnings,
              patch.object(Notify, "Game") as notices):
            game = run_scene_with_devices(scene, devices, load_type="InTesting")
        errors.assert_not_called()
        warnings.assert_not_called()
        notices.assert_not_called()
        self.assertIsNotNone(devices.stopped_prompt)
        self.assertEqual(devices.stopped_prompt.event_name, "WhenPlayerInTurn")
        self.assertEqual(game.world.event_manager.timing_occurrences, [])
        return game

    def assert_same_history(self, actual, expected):
        def normalized(history):
            # Runtime effect/message IDs may change between games. The replay
            # converter resolves them using the remaining name and card ID.
            def without_runtime_id(value):
                return re.sub(r"^[em]\d+ ", "", value)
            return [(
                entry.step, without_runtime_id(entry.event),
                without_runtime_id(entry.effect.id), entry.effect.targets,
                [without_runtime_id(resource) for resource in entry.effect.resources],
                entry.crc,
            ) for entry in history]
        self.assertEqual(normalized(actual), normalized(expected))

    def test_original_saves_keep_all_recorded_choices_and_checksums(self):
        for name, selected in (("first", 26), ("later", 8)):
            with self.subTest(save=name):
                scene = validate_file(FIXTURES / f"issue_152_{name}.json")
                recorded = copy.deepcopy(scene.inputs)
                scene.UpdateVersion()
                game = self.run_scene(scene)
                self.assert_same_history(game.controller_manager.replay.history_inputs, recorded)
                player = game.world.const_players[0]
                cards = game.world.object_manager.card_dict
                self.assertIs(cards[selected].area, player.hand_cards)
                other = next(card for card in WASPS if card != selected)
                self.assertIs(cards[other].area, player.discard_pile)

    def test_either_wasp_can_be_selected_and_the_choice_survives_reload(self):
        for name in ("first", "later"):
            for selected in WASPS:
                with self.subTest(save=name, selected=WASPS[selected]):
                    scene = validate_file(FIXTURES / f"issue_152_{name}.json")
                    # Undo to just before the last Dynamic Duo, retaining the
                    # original history as the real controller does. Repeating
                    # that same action live must use the corrected search.
                    play = scene.inputs[-1].effect
                    scene.UpdateVersion()
                    boundary = len(scene.inputs) - 1
                    recorded = copy.deepcopy(scene.inputs[:boundary])
                    played = False
                    searches = []

                    def choose(prompt):
                        nonlocal played
                        if prompt.event_name == "WhenPlayerInTurn":
                            if played:
                                return None
                            option = next(o for o in prompt.options
                                          if o["id"] == CardEffectInt(play.id))
                            played = True
                            return CommandDescriptor(
                                HeadlessDeviceManager._DescriptorId(option),
                                play.targets, play.resources,
                            )
                        self.assertEqual(prompt.event_name, "WhenPlayerChooseAbility")
                        self.assertEqual(len(prompt.options), 1)
                        option = prompt.options[0]
                        self.assertTrue(option["is_search"])
                        self.assertEqual(option["target_num_range"], [1, 1])
                        self.assertEqual(set(option["all_legal_targets"]), set(WASPS))
                        cards = Engine.game.world.object_manager.card_dict
                        self.assertEqual({cid: cards[cid].face.paper.card_id
                                          for cid in option["all_legal_targets"]}, WASPS)
                        searches.append(option)
                        return CommandDescriptor(
                            HeadlessDeviceManager._DescriptorId(option), [str(selected)], [],
                        )

                    shuffles = []
                    original_shuffle = Deck2.Shuffle

                    def shuffle(deck, effect, *args, **kwargs):
                        if (effect.this.paper.card_id == "62022" and
                                Engine.game.controller_manager.replay.current_step_id > boundary):
                            player = effect.GetInitiator()
                            shuffles.append((deck, list(player.hand_cards.Get())))
                        return original_shuffle(deck, effect, *args, **kwargs)

                    with patch.object(Deck2, "Shuffle", new=shuffle):
                        game = self.run_scene(scene, choose, undo_to=boundary)
                    self.assertEqual(len(searches), 1)
                    self.assertEqual(len(shuffles), 1)
                    player = game.world.const_players[0]
                    cards = game.world.object_manager.card_dict
                    self.assertIs(shuffles[0][0], player.player_deck)
                    self.assertIn(cards[selected].face, shuffles[0][1])
                    self.assertIn("Swarm Tactics", [f.name for f in shuffles[0][1]])
                    self.assertIs(cards[selected].area, player.hand_cards)
                    other = next(card for card in WASPS if card != selected)
                    self.assertIs(cards[other].area, player.discard_pile)
                    history = copy.deepcopy(game.controller_manager.replay.history_inputs)
                    self.assert_same_history(history[:boundary], recorded)
                    self.assertEqual(len(history), boundary + 2)  # Play, then select Wasp.

                    scene.PrepareSave(game, playtime=None)
                    saved = Json.SaveString(scene, ignore_check_sum=False)
                    restored = Json.LoadsAs(saved, Scene)
                    restored.UpdateVersion()
                    self.assertEqual(restored.GetMetadataInt("legacy_same_name_search_end_step"),
                                     boundary)
                    reloaded = self.run_scene(restored)
                    self.assert_same_history(reloaded.controller_manager.replay.history_inputs, history)
                    self.assertIs(reloaded.world.object_manager.card_dict[selected].area,
                                  reloaded.world.const_players[0].hand_cards)

    def test_migration_preserves_only_the_original_history_boundary(self):
        scene = Scene(inputs=[OperationDescriptor() for _ in range(3)])
        scene.MigrateSameNameSearch()
        self.assertTrue(scene.UseLegacySameNameSearch(0))
        self.assertTrue(scene.UseLegacySameNameSearch(3))  # Last action is still resolving.
        self.assertFalse(scene.UseLegacySameNameSearch(4))
        scene.inputs.append(OperationDescriptor())
        scene.MigrateSameNameSearch()
        self.assertFalse(scene.UseLegacySameNameSearch(4))
        scene.EndLegacySameNameSearch(1)
        self.assertTrue(scene.UseLegacySameNameSearch(1))
        self.assertFalse(scene.UseLegacySameNameSearch(2))

        fresh = Scene()
        fresh.MigrateSameNameSearch()
        fresh.inputs.append(OperationDescriptor())
        fresh.MigrateSameNameSearch()
        self.assertEqual(fresh.GetMetadataInt("legacy_same_name_search_end_step"), 0)
        self.assertFalse(fresh.UseLegacySameNameSearch(0))
        self.assertFalse(fresh.UseLegacySameNameSearch(1))


if __name__ == "__main__":
    unittest.main()
