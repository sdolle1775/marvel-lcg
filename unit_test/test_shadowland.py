"""Shadowland catalog, scenario transitions, modules and campaign setup."""
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from engine import Engine
from engine.file.artwork import ArtworkManifest
from engine.file.artwork_selection import required_images
from engine.log import Log, Notify
from game.game import Game
from game.card.factory import CardFactory
from game.card.face import Hero
from game.scene import SceneLoader
from game.effect.rule import GameRule
from game.test.headless import HeadlessDeviceManager
from game.test.v18_timing_harness import initialize_database, run_scene_with_devices
from game.world.world_render import WorldRender
from game.operate.faces import Faces
from game.operate.rand import Rand
from cards.pack.shadowland import LINKS, find, number
from cards.pack.shadowland.flower import corrupt, upgrade
from cards.pack.shadowland.labyrinth import passage, trap
from cards.pack.shadowland.night import change_hero, move, together

ROOT = Path(__file__).resolve().parents[1]
HEROES = ["elektra", "iron_fist"]


class Shadowland(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize_database()

    def scene(self, name, campaign=None):
        scene = SceneLoader.NewScene(name, None, HEROES, 3)
        if campaign is not None:
            scene.rules.append("mode_campaign")
            scene.campaign.campaign_id = "shadowland"
            scene.campaign.campaign_log = campaign
        return scene

    @contextlib.contextmanager
    def game(self, name, campaign=None, *, choice=None):
        scene = self.scene(name, campaign)
        # Stop the normal headless engine after setup, retaining real messages,
        # choices, deck movement and timing windows for the scripted actions.
        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(patch.object(Game, "GameLoop"))
            errors = [stack.enter_context(patch.object(obj, method)) for obj, method in
                      [(WorldRender, "ErrorOccurred"), (Log, "Warn"), (Notify, "Game"), (Engine, "SaveCrash")]]
            w = run_scene_with_devices(scene, HeadlessDeviceManager(choice_provider=choice)).world
            main = w.area_schemes_main.Get()[0]
            yield w, GameRule(main), w.const_players[0], w.scenario.area_villain.Get()[0], main
            for error in errors:
                error.assert_not_called()

    def test_artwork_and_deck_membership(self):
        rows = json.loads((ROOT / "data/cards.json").read_text(encoding="utf8"))["shadowland"]
        art = ArtworkManifest.load(ROOT / "data/artwork-manifest.json")
        ids = {row["card_id"] for row in rows}
        self.assertEqual(len(ids), 93)
        self.assertEqual({int(i[:5]) for i in ids}, set(range(65001, 65079)))
        self.assertTrue(ids <= art.cards.keys())
        for row in rows:
            i = row["card_id"]
            self.assertTrue((ROOT / "cards/pack/shadowland" / (i + ".py")).exists())
            source = art.packs[art.cards[i]["pack_id"]]
            self.assertEqual(source.get("rotate", 0), 180 if row["type"].endswith("Scheme") else 0)
        all_images = set()
        for name in ("shadows_in_the_night", "shadow_labyrinth", "heart_of_shadow"):
            for suffix in ("", "_expert"):
                images = required_images(self.scene(name + suffix), art.data)
                self.assertTrue("65028" in images and "65036" in images)
                all_images.update(images)
            self.assertIn("65072b", required_images(self.scene(name, {}), art.data))
        self.assertLessEqual(ids, all_images)
        self.assertIn("65020", required_images(self.scene("heart_of_shadow", {}), art.data))

    def test_positions_links_and_both_villain_sides(self):
        for suffix, bonus in (("", 0), ("_expert", 6)):
            with self.subTest(suffix=suffix), self.game("shadows_in_the_night" + suffix) as (w, e, p, v, s):
                linked = sorted(number(x) for x in w.scenario.encounter_deck.Get()
                                if number(x) in range(18, 28))
                self.assertEqual(linked, list(LINKS[number(v)]))
                self.assertEqual(v.health, 30 + bonus)
                initial = v.attack
                move(e)
                self.assertEqual(v.attack, initial - 1)
                move(e)
                self.assertEqual(v.attack, initial - 1)
                move(e, True)
                self.assertEqual(v.attack, initial)
                v.TakeDamage(p.GetIdentity(), v.health + 4, e)
                flipped = v.card.face
                self.assertFalse(w.is_game_over)
                self.assertTrue(flipped.IsTough())
                self.assertTrue(flipped.paper.card_id.endswith("b"))
                self.assertEqual(flipped.health, 36 + bonus)
                self.assertNotEqual(find(e, 3).name, find(e, 4).name)
                s.Advance("2A", e)
                self.assertEqual(flipped.health, 36 + bonus)
                flipped.DiscardEachStatus(e)
                flipped.TakeDamage(p.GetIdentity(), flipped.health, e)
                self.assertEqual(w.game_over.reason, "Players Won")

    def test_labyrinth_and_whisper(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            deck = w.trap_deck
            self.assertTrue(v.is_infinite_health)
            self.assertEqual(v.GetCounters("passage"), 20)
            self.assertEqual(sorted(number(x) for x in deck.Get()), [40, *range(50, 57)])
            whisper = next(x for x in deck.Get() if number(x) == 40)
            Faces.MoveAllToDeck([whisper], deck, "Top", e)
            trap(e, p)
            minion, = p.GetEngagedMinions()
            self.assertTrue(minion.IsGuard() and minion.HasTrait("ELITE"))
            self.assertEqual(minion.health, 6)
            self.assertEqual(whisper.bind_face, minion)
            v.TakeDamage(p.GetIdentity(), 10, e)
            self.assertEqual(s.threat, 40)
            v.TakeDamage(p.GetIdentity(), 40, e)
            self.assertEqual(number(w.area_schemes_main.Get()[0]), 39)
            self.assertEqual(w.scenario.area_villain.Get()[0].name, minion.name)
            self.assertFalse(p.GetEngagedMinions())
            chosen = w.scenario.area_villain.Get()[0]
            chosen.TakeDamage(p.GetIdentity(), chosen.health, e)
            self.assertEqual(w.game_over.reason, "Players Won")

    def test_last_passage_loses(self):
        with self.game("shadow_labyrinth_expert") as (w, e, p, v, s):
            self.assertEqual(v.GetCounters("passage"), 14)
            Faces.RemoveCountersOn([v], 13, "passage", e)
            passage(e, p)
            self.assertEqual(w.game_over.reason, "Players Lost")

    def test_dark_invitation_and_corruption(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            self.assertIsNot(upgrade(p), upgrade(w.const_players[1]))
            corrupt(e, p, 5)
            self.assertTrue(upgrade(p).HasTrait("OVERPOWERING"))
            self.assertEqual(upgrade(p).GetCounters("corruption"), 0)
            s.PlaceThreatOnSchemes([s], s.target_threat, e)
            self.assertFalse(s.is_completed)
            self.assertEqual(s.threat, 0)
            v.TakeDamage(p.GetIdentity(), v.health, e)
            self.assertEqual(number(w.area_schemes_main.Get()[0]), 61)
            self.assertEqual(number(w.scenario.area_villain.Get()[0]), 58)
            corrupt(e, p, 5)
            self.assertTrue(p.is_eliminated)

    def test_campaign_log_and_modular_corruption(self):
        log = {"First villain": "Daredevil", "Player 1 Overpowering victories": "1"}
        with self.game("shadow_labyrinth", log) as (w, e, p, v, s):
            self.assertEqual(s.threat, 56)
            self.assertNotIn(w.shadowland_protege, (13, 14))
            self.assertEqual(upgrade(p).GetCounters("corruption"), 1)
        with self.game("heart_of_shadow", log) as (w, e, p, v, s):
            self.assertEqual(sum(number(x) in (20, 21, 22, 23) for x in w.scenario.encounter_deck.Get()), 2)


    def test_encounters_reveal_and_leave_play(self):
        from game.card.face import Attachment, EncounterSideScheme, Minion

        for scenario, numbers in (
            ("shadows_in_the_night", range(5, 12)),
            ("shadows_in_the_night", range(18, 28)),
            ("shadows_in_the_night", range(28, 37)),
            ("shadow_labyrinth", range(40, 46)),
            ("shadow_labyrinth", range(46, 57)),
            ("heart_of_shadow", range(62, 72)),
            ("heart_of_shadow", range(73, 79)),
        ):
            with self.subTest(first=numbers.start), self.game(scenario) as (w, e, p, v, s):
                # Isolate the encounter scripts from ordinary player elimination.
                p.GetIdentity().GainHealthAndMaxHealth(200, e)
                for n in numbers:
                    self.assertFalse(w.is_game_over, n)
                    face = CardFactory.GenerateCard(f"65{n:03}", w.scenario.encounter_deck, w).face
                    face.Reveal(p, e)
                    if n == 26:
                        self.assertTrue(p.IsHero())
                    identity = p.GetIdentity()
                    cause = GameRule(identity)
                    if face.IsInPlay() and isinstance(face, Minion):
                        face.DiscardEachStatus(e)
                        face.TakeDamage(identity, face.health, cause)
                    if face.IsInPlay() and isinstance(face, EncounterSideScheme):
                        face.RemoveThreatInternal(identity, face.threat, cause)
                    if face.IsInPlay() and isinstance(face, Attachment) and n == 19:
                        v.TakeDamage(identity, 3, cause)

    def test_traps_recycle_without_acceleration(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            deck = w.trap_deck
            before = w.scenario.encounter_deck.shuffle_with_discard_count
            # Only Blinding Powder remains on top. It goes to the new discard
            # pile after the previous seven discards have been shuffled in.
            Faces.DiscardAll([x for x in deck.Get() if number(x) != 50], e)
            self.assertEqual(deck.bind_discard_pile.GetSize(), 7)
            trap(e, p)
            self.assertEqual(deck.GetSize(), 7)
            self.assertEqual([number(x) for x in deck.bind_discard_pile.Get()], [50])
            self.assertEqual(w.scenario.encounter_deck.shuffle_with_discard_count, before)


    def test_direct_activations_each_consume_one_passage(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            with patch("cards.pack.shadowland.labyrinth.trap") as reveal:
                v.DoActivate(p, e)
                v.DoSchemes(p, e)
                v.DoAttackYou(p, e)
                self.assertEqual(reveal.call_count, 3)
                self.assertEqual(v.GetCounters("passage"), 17)
                self.assertEqual(s.threat, 50)

    def test_ninja_reinforcement_excludes_defeated_minion(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            deck = w.scenario.encounter_deck
            ninja = next(x for x in deck.Get() if number(x) == 32)
            incoming = next(x for x in deck.Get() if number(x) == 34)
            ninja.PutIntoPlay(p, e)
            Faces.MoveAllToDeck([incoming], deck, "Top", e)
            with patch.object(incoming, "DoActivate") as activate:
                ninja.TakeDamage(p.GetIdentity(), ninja.health, GameRule(p.GetIdentity()))
                self.assertTrue(incoming.IsInPlay())
                self.assertFalse(ninja.IsInPlay())
                activate.assert_not_called()

    def encounter(self, w, n):
        return CardFactory.GenerateCard(f"65{n:03}", w.scenario.encounter_deck, w).face

    def test_last_passage_from_any_effect(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            Faces.RemoveCountersOn([v], 20, "passage", e)
            self.assertEqual(w.game_over.reason, "Players Lost")

    def test_whisper_in_chamber_and_mixed_trap_discard(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            card = self.encounter(w, 36)
            Faces.MoveAllToDeck([card], w.trap_deck, "Top", e)
            trap(e, p)
            self.assertIn(card, w.scenario.encounter_deck.bind_discard_pile.Get())
            v.TakeDamage(p.GetIdentity(), 50, e)
            villain = w.scenario.area_villain.Get()[0]
            whisper = next(x for x in w.trap_deck.Get() if number(x) == 40)
            Faces.MoveAllToDeck([whisper], w.trap_deck, "Top", e)
            with patch.object(villain, "DoSchemes") as scheme:
                trap(e, p)
                scheme.assert_called_once()
            self.assertIn(whisper, w.aside_deck.Get())
            self.assertNotIn(whisper, w.trap_deck.bind_discard_pile.Get())

    def test_position_costs_and_faq(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            def change():
                action = GameRule(find(e, 4))
                with patch.object(action, "GetInitiator", return_value=p), \
                     patch.object(p, "AskChooseOneText", side_effect=lambda choices: choices[0]):
                    change_hero(action, None)

            initial = v.attack
            start = s.threat
            Faces.GiveStatus([p.GetIdentity()], "Stunned", e)
            change()
            self.assertEqual(s.threat, start + 3)
            self.assertTrue(together(e))
            p.GetIdentity().DiscardEachStatus(e)
            change()
            self.assertFalse(together(e))
            self.assertEqual(v.attack, initial - 1)
            s.RemoveThreatFromSchemes([s], 2, e)
            self.assertEqual(s.threat, start + 6)
            Faces.GiveStatus([p.GetIdentity()], "Tough", e)
            # Atop the Tenshu says "deal", so prevention does not undo
            # the three damage dealt for the first player's action.
            hp = p.GetIdentity().health
            change()
            self.assertEqual(p.GetIdentity().health, hp)
            self.assertFalse(p.GetIdentity().IsTough())
            self.assertTrue(together(e))
            self.assertEqual(v.attack, initial)

    def test_expert_low_health_survives_lockdown(self):
        with self.game("shadows_in_the_night_expert") as (w, e, p, v, s):
            v.SetHealth(1, e)
            s.Advance("2A", e)
            self.assertFalse(w.is_game_over)
            self.assertIs(v.card.face, v)
            self.assertEqual((v.health, v.max_health), (1, 36))

    def test_ally_target_is_not_a_defender(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            ally = CardFactory.GenerateCard("63005", p.player_deck, w).face
            ally.PutIntoPlay(p, e)
            ally.ExhaustInternal(e)
            attacker = self.encounter(w, 22)
            attacker.PutIntoPlay(p, e)
            hp = ally.health
            result = attacker.DoAttackYou(p, e)
            attack, = result.would_atk_messages
            self.assertEqual(list(attack.attacked_targets), [ally])
            self.assertIsNone(attack.GetDefender())
            self.assertLess(ally.health, hp)

    def test_spell_choice_and_basic_powers(self):
        for n in (64, 65):
            with self.subTest(n=n), self.game("heart_of_shadow") as (w, e, p, v, s):
                p.GetIdentity().ChangeToForm(Hero, e)
                hero = p.GetIdentity()
                key = "attack" if n == 64 else "thwart"
                before = getattr(hero, key)
                spell = self.encounter(w, n)
                with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[0]):
                    spell.Reveal(p, e)
                self.assertEqual(spell.bind_face, hero)
                self.assertEqual(getattr(hero, key), before + 2)
                if n == 64:
                    hero.BasicAttack([v], GameRule(hero))
                else:
                    hero.BasicThwart([s], GameRule(hero))
                self.assertEqual(upgrade(p).GetCounters("corruption"), 1)
                declined = self.encounter(w, n)
                hp = hero.health
                with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[-1]), \
                     patch.object(declined, "AttachTo2") as attach:
                    declined.Reveal(p, e)
                    attach.assert_not_called()
                self.assertEqual(hero.health, hp - 4)
                self.assertEqual(upgrade(p).GetCounters("corruption"), 0)
                self.assertTrue(hero.IsStunned() if n == 64 else hero.IsConfused())
                self.assertIn(declined, w.scenario.encounter_deck.bind_discard_pile.Get())

    def test_position_icons_and_attack_reduction(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            scheme = self.encounter(w, 8)
            scheme.Reveal(p, e)
            self.assertEqual((scheme.hazard, scheme.acceleration_icon), (0, 1))
            move(e)
            self.assertEqual((scheme.hazard, scheme.acceleration_icon), (1, 0))
            ally = CardFactory.GenerateCard("64022", p.player_deck, w).face
            ally.PutIntoPlay(p, e)
            hp = v.health
            ally.BasicAttack([v], GameRule(ally))
            self.assertEqual(hp - v.health, ally.attack - 1)
            v.TakeDamage(ally, 2, GameRule(ally))
            self.assertEqual(hp - v.health, ally.attack + 1)

    def test_blessing_reduces_once_and_attacks_the_source(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            ally = CardFactory.GenerateCard("64022", p.player_deck, w).face
            ally.PutIntoPlay(p, e)
            ally.ExhaustInternal(e)
            blessing = self.encounter(w, 19)
            blessing.Reveal(p, e)
            hp = v.health
            with patch.object(v, "DoAttackYou", wraps=v.DoAttackYou) as attack:
                v.TakeDamage(ally, 5, GameRule(ally))
                attack.assert_called_once()
            self.assertFalse(ally.IsTough())
            self.assertFalse(blessing.IsInPlay())
            self.assertEqual(hp - v.health, 2)

    def test_shadowy_plot_does_not_recycle_unrevealed_ninjas(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            scheme = self.encounter(w, 25)
            scheme.Reveal(p, e)
            deck = w.scenario.encounter_deck
            selected = self.encounter(w, 36)
            rest = [self.encounter(w, n) for n in (31, 32)]
            for card in [*rest, selected]:
                Faces.MoveAllToDeck([card], deck, "Top", e)
            with patch.object(p, "AskChooseFace", return_value=selected):
                scheme.RemoveThreatInternal(p.GetIdentity(), scheme.threat, GameRule(p.GetIdentity()))
            self.assertTrue(all(x in deck.bind_discard_pile.Get() for x in rest))

    def test_chamber_traps_limit_is_per_player(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            v.TakeDamage(p.GetIdentity(), 50, e)
            chamber = w.area_schemes_main.Get()[0]
            with patch("cards.pack.shadowland.labyrinth.trap") as reveal:
                for player in w.const_players:
                    player.GetIdentity().ChangeToForm(Hero, e)
                    hero = player.GetIdentity()
                    for _ in range(2):
                        hero.BasicThwart([chamber], GameRule(hero))
                self.assertEqual([call.args[1] for call in reveal.call_args_list], list(w.const_players))

    def test_dark_shroud_and_submit_at_zero(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            p.GetIdentity().ChangeToForm(Hero, e)
            hero = p.GetIdentity()
            with patch.object(v, "DoAttackYou") as attack, \
                 patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[-1]):
                self.encounter(w, 71).Reveal(p, e)
                attack.assert_called_once()
            self.assertEqual(upgrade(p).GetCounters("corruption"), 0)
            shroud = self.encounter(w, 62)
            shroud.Reveal(p, e)
            mark = self.encounter(w, 64)
            with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[0]):
                mark.Reveal(p, e)
                hp = v.health
                hero.BasicAttack([v], GameRule(hero))
            self.assertFalse(shroud.IsInPlay())
            self.assertEqual(v.health, hp)
            self.assertEqual(upgrade(p).GetCounters("corruption"), 2)

    def test_corridors_ignore_damage_from_crisis_check(self):
        with self.game("shadow_labyrinth") as (w, e, p, v, s):
            self.encounter(w, 48).Reveal(p, e)
            v.TakeDamage(p.GetIdentity(), 5, GameRule(p.GetIdentity()))
            self.assertEqual(s.threat, 45)

    def test_dancing_shadows_health_and_threat_lock(self):
        with self.game("shadows_in_the_night") as (w, e, p, v, s):
            ninja = self.encounter(w, 32)
            ninja.PutIntoPlay(p, e)
            hp = ninja.health
            scheme = self.encounter(w, 35)
            scheme.Reveal(p, e)
            self.assertEqual(ninja.health, hp + 1)
            start = scheme.threat
            scheme.RemoveThreatFromSchemes([scheme], 1, e)
            self.assertEqual(scheme.threat, start)
            Faces.DiscardAll([ninja], e)
            scheme.RemoveThreatFromSchemes([scheme], 1, e)
            self.assertEqual(scheme.threat, start - 1)

    def test_corruption_threshold_applies_during_invasive_thoughts(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            corrupt(e, p, 4)
            hp, start = p.GetIdentity().health, s.threat
            self.encounter(w, 78).Reveal(p, e)
            self.assertTrue(upgrade(p).HasTrait("OVERPOWERING"))
            self.assertEqual((p.GetIdentity().health, s.threat), (hp, start + 1))

    def test_elders_and_binding_ritual_choose_independently(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            elders = self.encounter(w, 69)
            ritual = self.encounter(w, 75)
            other = w.const_players[1]
            with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[-1]), \
                 patch.object(other, "AskChooseOneText", side_effect=lambda opts: opts[0]):
                elders.Reveal(p, e)
                ritual.Reveal(p, e)
            self.assertTrue(elders.IsGuard() and elders.IsPatrol())
            self.assertEqual(upgrade(p).GetCounters("corruption"), 0)
            self.assertEqual(upgrade(other).GetCounters("corruption"), 1)
            Faces.RemoveCountersOn([elders], 1, "corruption", e)
            self.assertFalse(elders.IsGuard() or elders.IsPatrol())

    def test_attack_reduction_ends_with_attack_and_krahllak_can_be_beaten(self):
        for suffix in ("", "_expert"):
            with self.subTest(suffix=suffix), self.game("heart_of_shadow" + suffix) as (w, e, p, v, s):
                attack = v.attack
                top = self.encounter(w, 71)
                Faces.MoveAllToDeck([top], w.scenario.encounter_deck, "Top", e)
                hp = p.GetIdentity().health
                with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[0]):
                    v.DoAttackYou(p, e)
                self.assertEqual(v.attack, attack)
                self.assertEqual(hp - p.GetIdentity().health, attack - 3)
                self.assertEqual(upgrade(p).GetCounters("corruption"), 2)
                for _ in range(2):
                    current = w.scenario.area_villain.Get()[0]
                    current.DiscardEachStatus(e)
                    current.TakeDamage(p.GetIdentity(), current.health, GameRule(p.GetIdentity()))
                self.assertTrue(w.game_over.players_won)

    def test_each_standalone_protege(self):
        random_choice = Rand.RandomChoice
        for n in LINKS:
            def select(pool, effect):
                if list(pool) == list(LINKS):
                    return n
                return random_choice(pool, effect)

            with self.subTest(n=n), patch.object(Rand, "RandomChoice", side_effect=select), \
                 self.game("shadows_in_the_night") as (w, e, p, v, s):
                self.assertEqual(number(v), n)
                self.assertEqual(sorted(number(x) for x in w.scenario.encounter_deck.Get()
                                        if number(x) in range(18, 28)), list(LINKS[n]))
                top = self.encounter(w, 25)  # no boost icons or ability
                Faces.MoveAllToDeck([top], w.scenario.encounter_deck, "Top", e)
                hero = p.GetIdentity()
                hp = hero.health
                if n == 12:
                    minion = self.encounter(w, 32)
                    minion.PutIntoPlay(p, e)
                    v.DoAttackYou(p, e)
                    self.assertTrue(minion.IsTough())
                elif n == 13:
                    hero.ChangeToForm(Hero, e)
                    hero = p.GetIdentity()
                    size = p.hand_cards.GetSize()
                    for _ in range(2):
                        hero.BasicAttack([v], GameRule(hero))
                    self.assertEqual(p.hand_cards.GetSize(), size - 1)
                elif n == 14:
                    odd = next(x for x in p.player_deck.Get() if x.has_printed_cost and x.printed_cost.val % 2)
                    Faces.MoveAllToDeck([odd], p.player_deck, "Top", e)
                    v.DoAttackYou(p, e)
                    self.assertIn(odd, p.discard_pile.Get())
                    self.assertEqual(hp - hero.health, v.attack + 1)
                elif n == 15:
                    with patch.object(p, "AskChooseOneText", return_value="Stun your identity"):
                        v.DoAttackYou(p, e)
                    self.assertTrue(hero.IsStunned())
                elif n == 16:
                    before = s.threat
                    v.DoAttackYou(p, e)
                    self.assertEqual(hp - hero.health, v.attack + 1)
                    self.assertEqual(s.threat, before)
                elif n == 17:
                    for _ in range(2):
                        Faces.MoveAllToDeck([self.encounter(w, 25)], w.scenario.encounter_deck, "Top", e)
                    v.DoAttackYou(p, e)
                    self.assertEqual(hp - hero.health, 2 * v.attack + 1)
                    v.DoAttackYou(p, e)
                    self.assertEqual(hp - hero.health, 3 * v.attack + 1)

    def test_trip_effects_and_contraptions(self):
        def pick_trip(prompt):
            for option in prompt.options:
                if option["name"] == "Trip":
                    return HeadlessDeviceManager._DefaultChoice(replace(prompt, options=(option,)))
            return HeadlessDeviceManager._DefaultChoice(prompt)

        with self.game("shadow_labyrinth", choice=pick_trip) as (w, e, p, v, s):
            hero = p.GetIdentity()
            hero.GainHealthAndMaxHealth(30, e)
            self.encounter(w, 48).Reveal(p, e)
            self.encounter(w, 49).Reveal(p, e)
            hp, deck = hero.health, p.player_deck.GetSize()
            self.encounter(w, 50).Reveal(p, e)
            self.assertTrue(hero.IsConfused())
            self.assertEqual(hp - hero.health, 4)
            self.assertEqual(deck - p.player_deck.GetSize(), 3)
            self.encounter(w, 51).Reveal(p, e)
            self.assertTrue(hero.IsStunned())
            self.encounter(w, 52).Reveal(p, e)
            self.assertEqual(deck - p.player_deck.GetSize(), 12)
            size = p.hand_cards.GetSize()
            self.encounter(w, 53).Reveal(p, e)
            self.assertEqual(p.hand_cards.GetSize(), size - 1)
            self.assertEqual(deck - p.player_deck.GetSize(), 23)
            self.encounter(w, 54).Reveal(p, e)
            self.assertTrue(hero.IsExhaust())
            self.assertEqual(hp - hero.health, 20)
            for n, revealed in ((55, 32), (56, 35)):
                target = self.encounter(w, revealed)
                Faces.MoveAllToDeck([target], w.scenario.encounter_deck, "Top", e)
                self.encounter(w, n).Reveal(p, e)
                self.assertTrue(target.IsInPlay())

    def test_embraced_by_darkness_uses_placement_before_invitation_clears_threat(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            s.PlaceThreatOnSchemes([s], s.target_threat - s.threat - 1, e)
            card = self.encounter(w, 27)
            deck = w.scenario.encounter_deck
            # Krahllak I schemes for 2 plus Black Tarantula's 3 boost icons.
            Faces.MoveAllToDeck([self.encounter(w, 5)], deck, "Top", e)
            before = deck.GetSize()
            card.Reveal(p, e)
            self.assertEqual(s.threat, 0)
            self.assertEqual(upgrade(p).GetCounters("corruption"), 2)
            self.assertEqual(before - deck.GetSize(), 2)  # revealed card and boost only
            Faces.MoveAllToDeck([self.encounter(w, 25)], deck, "Top", e)
            before = deck.GetSize()
            self.encounter(w, 27).Reveal(p, e)
            self.assertEqual(s.threat, 2)
            self.assertEqual(before - deck.GetSize(), 4)  # boost and three discards

    def test_disarm_and_avoid_options(self):
        choices = []

        def disarm(prompt):
            names = [o["name"] for o in prompt.options]
            if "Trip" in names:
                choices.append(names)
                if "Disarm" in names:
                    option = prompt.options[names.index("Disarm")]
                    return HeadlessDeviceManager._DefaultChoice(replace(prompt, options=(option,)))
            return HeadlessDeviceManager._DefaultChoice(prompt)

        with self.game("shadow_labyrinth", choice=disarm) as (w, e, p, v, s):
            for cid in ("63008", "63009"):
                Faces.AddToHand([CardFactory.GenerateCard(cid, p.player_deck, w).face], p, e)
            self.encounter(w, 47).Reveal(p, e)
            before = p.hand_cards.GetSize()
            self.encounter(w, 50).Reveal(p, e)
            self.assertNotIn("Avoid", choices[-1])
            self.assertEqual(p.hand_cards.GetSize(), before - 2)
            self.assertTrue(p.GetIdentity().IsTough())
            Faces.DiscardAll(p.GetEngagedMinions(), e)
            Faces.AddToHand([CardFactory.GenerateCard("63009", p.player_deck, w).face], p, e)
            self.encounter(w, 51).Reveal(p, e)
            self.assertEqual(s.threat, 48)
            self.assertFalse(p.GetIdentity().IsStunned())
            support = CardFactory.GenerateCard("63010", p.player_deck, w).face
            support.PutIntoPlay(p, e)
            Faces.AddToHand([CardFactory.GenerateCard("63009", p.player_deck, w).face], p, e)
            self.encounter(w, 56).Reveal(p, e)
            self.assertIn("Avoid", choices[-1])
            self.assertFalse(support.IsInPlay())
            self.assertEqual(s.threat, 45)

    def test_attack_and_scheme_boosts(self):
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            deck = w.scenario.encounter_deck
            hero = p.GetIdentity()
            hero.GainHealthAndMaxHealth(30, e)
            with patch.object(p, "AskChooseOneText", side_effect=lambda opts: opts[-1]):
                for n, bonus in ((44, 3), (74, 3)):
                    hp = hero.health
                    Faces.MoveAllToDeck([self.encounter(w, n)], deck, "Top", e)
                    end = v.DoAttackYou(p, e)
                    self.assertEqual(hp - hero.health, v.attack + bonus)
                    self.assertEqual(bool(end.would_atk_messages[0].property.overkill), n == 44)
                for n, bonus in ((43, 3), (44, 1)):
                    s.RemoveThreatInternal(hero, s.threat, GameRule(hero))
                    before = s.threat
                    Faces.MoveAllToDeck([self.encounter(w, n)], deck, "Top", e)
                    v.DoSchemes(p, e)
                    self.assertEqual(s.threat - before, v.scheme + bonus)


    def test_boost_stars_do_not_multiply_icons_per_player(self):
        stars = {6: 0, 10: 0, 26: 1, 27: 1, 28: 0, 29: 0, 35: 0, 36: 1,
                 41: 0, 43: 0, 44: 1, 45: 2, 48: 0, 49: 0, 71: 0, 73: 1,
                 74: 0, 76: 0, 78: 0}
        # The boost ability supplies the star. An asterisk in the value
        # itself tells the engine to multiply that number by player count.
        with self.game("heart_of_shadow") as (w, e, p, v, s):
            for players in range(1, 5):
                with patch.object(w, "GetPlayerNumIcon", return_value=players):
                    for n, icons in stars.items():
                        with self.subTest(n=n, players=players):
                            card = self.encounter(w, n)
                            self.assertEqual((card.printed_boost, card.boost_star), (icons, 1))
                            if hasattr(card, "printed_attack_consequential_damage"):
                                self.assertEqual(card.printed_attack_consequential_damage, 0)
