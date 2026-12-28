# Campaign implementation audit

## Coverage

I ran each listed scenario with Spider-Man and Captain Marvel (seed 103) in standard campaign mode, expert campaign mode with sample log entries, and standalone standard mode. All 147 starts reached the first player turn. The interchangeable Fear No Evil scenarios used Bullseye. The standalone check flagged Magneto in Master Mold. The Sentinel Factory 1A explicitly requires that ally, so the setup is correct.

I also instantiated the following 235 card faces with one and four players and checked that printed boost abilities were registered. The ranges include campaign-only cards, their linked faces and some adjacent scenario cards. The face count includes both sides of double-sided cards. It does not count repeated deck copies.

| Campaign | Scenarios | Card numbers | Faces |
| --- | ---: | --- | ---: |
| The Rise of Red Skull | 5 | 04155–04166 | 16 |
| Galaxy’s Most Wanted | 5 | 16150–16187 | 43 |
| The Mad Titan’s Shadow | 5 | 21180–21193 | 20 |
| Sinister Motives | 5 | 27174–27191 | 27 |
| Mutant Genesis | 5 | 32166–32195 | 35 |
| NeXt Evolution | 5 | 40190–40204 | 21 |
| Age of Apocalypse | 5 | 45166–45186 | 38 |
| Agents of S.H.I.E.L.D. | 5 | 50178–50193 | 21 |
| Fear No Evil | 6 | 60205–60210 | 12 |
| Shadowland | 3 | 65072 | 2 |

## Changes affecting play

- Campaign setup caps saved hit points at the current maximum. Campaign list fields accept spaces and trailing delimiters.
- Spent Red Skull tech and Mutant Genesis role upgrades now mark the correct player or card copy. This includes resource abilities and role upgrades that share another copy’s script. Red Skull records newly taken expert obligations for each player.
- Mutant Genesis role attacks and thwarts respect Guard and Patrol. Swagger and Brazen Defense count as defenses. Brazen Defense responds when the enemy attacks.
- Contingency Plan assigns the available damage before resolving its attack. Jormungand uses the starting player count for Loki’s health bonus.
- Agents of S.H.I.E.L.D. uses one executive board and one set of evidence. Earned evidence resolves after mulligans. The accusation uses the officer implicated by the three selected clues and counts the officer when applying penalties. See the [campaign guide, pages 5–6 and 18–19](https://images-cdn.fantasyflightgames.com/filer_public/79/12/7912adc3-2461-4ea2-8606-4715880b8d1d/mc50_rulebook-web.pdf#page=19).

## Carryover and limits

A live victory saves changes recorded by campaign scripts if the saved log still matches the one used at launch. This includes the upgrades and obligations above, Galaxy’s Most Wanted units spent on healing, and S.H.I.E.L.D. evidence, secrets, flipped officers, scenario results and expert health. Other campaign log entries still need manual input. Tests used temporary settings files. Replays, losses, exits, undo and puzzles do not write victory results.

The setup sweep stops at turn one. Targeted gameplay tests exercise the changed effects. The victory checks simulated wins to test the transition between scenarios. These checks do not establish full campaign win rates or exhaustive timing coverage.

Run the focused gameplay and persistence checks from the repository root with `.venv\Scripts\python.exe -m unittest unit_test.test_campaign_card_gameplay unit_test.test_campaign_settings_persistence unit_test.test_agents_of_shield_campaign`.
