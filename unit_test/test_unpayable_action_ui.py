"""Issues #141/#153: block unpayable actions while allowing ignored costs."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import call, patch

from engine import Engine
from engine.lib import Ver
from engine.log import Log, Notify
from cards.database import CardsDB
from game.scene import SceneLoader
from game.scene.replay.operation import CommandDescriptor
from game.test.headless import HeadlessDeviceManager
from game.test.v18_timing_harness import initialize_database, run_scene_with_devices, validate_file
from game.world.world_render import WorldRender


ROOT = Path(__file__).resolve().parents[1]


class TestUnpayableActionUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which('node')
        compiler = shutil.which('tsc.cmd') or shutil.which('tsc')
        if not cls.node or not compiler:
            raise unittest.SkipTest('Node and TypeScript are required for the client regression')
        cls.output = tempfile.TemporaryDirectory(prefix='marvel-unpayable-action-')
        cls.addClassCleanup(cls.output.cleanup)
        compiled = subprocess.run([compiler, '-p', str(ROOT / 'public/js/tsconfig.json'),
                                   '--outDir', cls.output.name], cwd=ROOT,
                                  capture_output=True, text=True, timeout=60)
        if compiled.returncode:
            raise AssertionError(compiled.stdout + compiled.stderr)
        database = contextlib.ExitStack()
        cls.addClassCleanup(database.close)
        # Repeated database initialization appends linked reward cards. Replay
        # the original save against a fresh catalog, independent of test order.
        for name in ('papers', 'sets_cards', 'linked_papers', 'ability_cache',
                     'ability_link_cards', 'full_link_cards'):
            database.enter_context(patch.object(CardsDB, name, {}))
        initialize_database()

    def run_client(self, fixture=None):
        command = [self.node, str(ROOT / 'unit_test/unpayable_action_ui.cjs'),
                   str(Path(self.output.name) / 'marvel')]
        if fixture:
            path = Path(self.output.name) / 'prompt.json'
            path.write_text(json.dumps(fixture), encoding='utf-8')
            command.append(str(path))
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_reported_save_replays_and_cannot_submit_the_unpayable_action(self):
        scene = validate_file(ROOT / 'unit_test/fixtures/issue_141.json')
        devices = HeadlessDeviceManager(stop_when=lambda prompt: True)
        with (contextlib.redirect_stdout(io.StringIO()),
              patch('game.test.v18_timing_harness.initialize_database'),
              patch.object(WorldRender, 'ErrorOccurred') as errors,
              patch.object(Log, 'Warn') as warnings, patch.object(Notify, 'Game') as notices):
            game = run_scene_with_devices(scene, devices, load_type='InTesting')
        errors.assert_not_called()
        expected_warnings = [call('VERSION', f'Version {scene.version} is lower than last version {Ver.version}')] \
            if Ver(scene.version) < Ver.version else []
        self.assertEqual(warnings.call_args_list, expected_warnings)
        notices.assert_not_called()
        # Re-recorded with Bodega's printed "is attacked" trigger. The same
        # player decisions still reach the reported unpaid-action position.
        self.assertEqual(game.controller_manager.replay.current_step_id, 51)
        self.assertEqual([entry.crc for entry in game.controller_manager.replay.history_inputs],
                         [entry.crc for entry in scene.inputs])
        player = game.world.GetFirstPlayer()
        self.assertTrue(player.GetIdentity().IsExhaust())
        self.assertCountEqual([face.paper.card_id for face in player.hand_cards.Get()],
                             ['13022', '40064', '44053', '05023', '44026', '19022'])
        prompt = devices.stopped_prompt
        option = next(option for option in prompt.options if
                      game.world.object_manager.card_dict[option['bind_id']].face.paper.card_id == '44030')
        self.assertEqual(option['target_payment'], {'0': {'cost': 'R', 'payment': [], 'rule': []}})
        fixture = dict(
            ask=dict(options_json=json.dumps(prompt.options), ability_type=prompt.ability_type,
                     event_name=prompt.event_name, show_cancel=prompt.show_cancel),
            cards=[dict(id=card.object_id, card_id=card.face.paper.card_id, control_player=0,
                        effects=[option['id'] for option in prompt.options if option['bind_id'] == card.object_id],
                        resources=[]) for card in game.world.object_manager.card_dict.values()],
            blocked_card=option['bind_id'],
        )
        self.assertEqual(self.run_client(fixture), {'ok': True})

    def test_payment_submission_and_availability_matrix(self):
        self.assertEqual(self.run_client(), {'ok': True})

    def test_wolverine_claws_plays_attack_with_no_resource_cards_through_client(self):
        for timing in ('v18_timing', 'no_v18_timing'):
            with self.subTest(timing=timing):
                scene = SceneLoader.NewScene('rhino', None, ['wolverine'], 153)
                scene.rules = ['v16_all', timing]
                setup = iter([
                    'puzzle.ClearHand()',
                    'puzzle.ChangeFormFor(0, "Hero")',
                    'puzzle.Tough("Rhino")',
                    'puzzle.CreateHandCards("35008")',
                ])
                activated = False
                played = []

                def choose(prompt):
                    nonlocal activated
                    world = Engine.game.world
                    player = world.GetFirstPlayer()
                    cards = world.object_manager.card_dict
                    if prompt.event_name == 'WhenPlayerInTurn':
                        command = next(setup, None)
                        if command:
                            Engine.game.controller_manager.console.SetCommand(command, world)
                            return CommandDescriptor()
                        if activated:
                            return None
                        activated = True
                        claws = next(o for o in prompt.options
                                     if cards[o['bind_id']].face.paper.card_id == '35002')
                        event = player.hand_cards.Get()[0]
                        self.assertEqual(event.paper.card_id, '35008')
                        self.assertEqual(player.hand_cards.GetSize(), 1)
                        return CommandDescriptor(HeadlessDeviceManager._DescriptorId(claws),
                                                 [str(event.card.object_id)], [])
                    if prompt.event_name == 'WhenPlayerLikeInTurn':
                        option = next(o for o in prompt.options if o['name'] == 'Play')
                        self.assertEqual(list(option['target_payment'].values()),
                                         [{'cost': '*', 'payment': [], 'rule': []}])
                        fixture = dict(
                            ask=dict(options_json=json.dumps(prompt.options),
                                     ability_type=prompt.ability_type, event_name=prompt.event_name,
                                     show_cancel=prompt.show_cancel),
                            cards=[dict(id=card.object_id, card_id=card.face.paper.card_id,
                                        control_player=0, resources=[],
                                        effects=[o['id'] for o in prompt.options
                                                 if o['bind_id'] == card.object_id])
                                   for card in cards.values()],
                            playable_card=option['bind_id'],
                        )
                        result = self.run_client(fixture)
                        self.assertTrue(result['ok'])
                        played.append(result['command'])
                        return CommandDescriptor(**result['command'])
                    return (CommandDescriptor() if prompt.show_cancel
                            else HeadlessDeviceManager._DefaultChoice(prompt))

                devices = HeadlessDeviceManager(choice_provider=choose)
                with (contextlib.redirect_stdout(io.StringIO()),
                      patch('game.test.v18_timing_harness.initialize_database'),
                      patch.object(WorldRender, 'ErrorOccurred') as errors,
                      patch.object(Log, 'Warn') as warnings,
                      patch.object(Notify, 'Game') as notices):
                    game = run_scene_with_devices(scene, devices)
                errors.assert_not_called()
                warnings.assert_not_called()
                notices.assert_not_called()
                self.assertEqual(len(played), 1)
                self.assertEqual(devices.stopped_prompt.event_name, 'WhenPlayerInTurn')
                player = game.world.GetFirstPlayer()
                hero = player.GetHero()
                villain = game.world.GetScenario().area_villain.Get()[0]
                self.assertEqual(hero.health, hero.max_health - 2)
                self.assertEqual(villain.health, villain.max_health - 4)
                self.assertFalse(villain.IsTough())
                self.assertIn('35008', [face.paper.card_id for face in player.discard_pile.Get()])
                claws = next(card.face for card in game.world.object_manager.card_dict.values()
                             if card.face.paper.card_id == '35002')
                self.assertTrue(claws.IsExhaust())


if __name__ == '__main__':
    unittest.main()
