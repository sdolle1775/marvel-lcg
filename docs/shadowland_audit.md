# Shadowland rules and game audit

I compared collector numbers 1–78 (93 distinct faces) with the Workshop scans, the Shadowland insert and Rules Reference v1.8. The [scenario tests](../unit_test/test_shadowland.py) use the game engine and real decks. Controlled tests arrange particular cards, choices or hit points to reach specific effects. The six-game runs below use ordinary setup and the Elektra and Iron Fist starter decks.

## What happened in the six games

All six original matchups still ended in losses with the original automated decisions. The corrected standalone villain pool changed one seeded matchup. The table distinguishes that change from the result with the original opponent.

| Scenario | Seed | Original loss | Corrected rules, same decision policy | Corrected rules, scenario-aware decisions |
|---|---:|---|---|---|
| Shadows in the Night | 1 | Round 6, threat | Round 6, threat | Round 5, threat |
| Shadows in the Night, expert | 11 | Round 5, elimination | Round 4, elimination against Gorgon. Round 5 against the original Lady Bullseye | Round 3, elimination against Gorgon |
| Shadow Labyrinth | 3 | Round 3, elimination | Round 3, elimination | Round 11, last passage |
| Shadow Labyrinth, expert | 12 | Round 5, elimination | Round 5, elimination | Round 4, last passage |
| Heart of Shadow | 2 | Round 6, elimination | Round 6, elimination | Round 5, threat |
| Heart of Shadow, expert | 13 | Round 7, elimination | Round 7, elimination | Round 6, elimination |

The first policy has target preferences for Rhino. It never used the hero-position action and accepted every corruption offer. In the expert finale, Iron Fist chose a fifth counter on Overpowering to weaken Retainer's attack at 9 HP. That ends his game immediately under 72B. The alternate policy used position changes, prioritized attacks in the labyrinth and declined some corruption offers. It still used simple priorities for playing cards, blocking, targets and payment. These runs cannot estimate a human win rate or establish whether the scenarios are balanced.

The original logs show one affected boost count across the six games. In round 3 of seed 11, Elektra used Countless Numbers as a boost to thwart Shadowy Plot. It contributed two icons instead of one. Correcting it reduced her thwart. The test with the original opposing villain reproduced the round 5 loss.

## Findings by set

| Cards | Rules checked and corrections |
|---|---|
| 1–11 · Shadows in the Night | Separated campaign exclusions from standalone setup. Preserved the expert HP bonus across 1B, 2A and 2B, including a villain at 1 HP. Checked the A-to-B reset, position bonuses, prevention, threat lock, dynamic icons and the insert's already-stunned example. |
| 12–27 · Dark Protégé | Checked all six villains and their five linked cards each. Lady Bullseye and Krahllak's Blessing now target an ally without declaring it a defender. Shadowy Plot reveals before discarding the other two cards. Embraced by Darkness uses the actual scheme placement even when the scheme immediately clears. |
| 28–36 · Ninja Swarm | Checked reinforcement and Teamwork after defeat, the Dancing Shadows HP bonus and its threat restriction. Corrected Countless Numbers' boost value. |
| 37–45 · Shadow Labyrinth | Tied the loss to removal of the last passage counter from any source. Checked activation replacement, damage conversion through crisis, advancing at zero threat, the Chamber limit per player, and trap recycling. Whisper in the Dark uses its reveal window and stays set aside after the villain schemes in the Chamber. |
| 46–56 · Deadly Contraptions | Checked all seven Trip outcomes plus Avoid and Disarm cases. Respect blanked cards, use the actual source for indirect damage, check identity-specific classification and require both random discards before granting tough. |
| 57–71 · Heart of Shadow | Checked the attack reduction, Dark Invitation, both final villain stages, Dark Shroud and the identity spells. Mark of the Wicked and Pull of Power attach only if accepted. Submit or Suffer permits the attack option at zero corruption. |
| 72–78 · Black Flower | Use an immediate threshold check for Creeping Corruption. Checked the fifth counter during Invasive Thoughts, independent choices on Binding Ritual, and boost timing. |

The engine interprets an asterisk after a numeric boost as a player-count multiplier. Boost abilities already supply their own star. Removed those markers from the numeric fields, including six nonzero boosts on 26, 27, 36, 44, 45 and 73. Removed enemy stat markers that the engine would otherwise interpret as ally consequential damage or scaling. The tests check the 19 starred boost cards at one through four players and exercise attack and scheme boosts separately.

## Repeating the checks

Run `.venv\Scripts\python.exe -m unittest unit_test.test_shadowland` from the repository root. The reveal sweep grants extra health to isolate effects. Separate tests cover winning transitions for all three scenarios. No full automated run in this comparison reached a win. The tests do not exhaust every resource combination, cancellation, multiplayer timing choice or custom modular mix.
