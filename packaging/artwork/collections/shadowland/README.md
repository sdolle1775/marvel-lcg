# Shadowland

The source build registers pack 65 with three standard and expert scenarios,
three modular encounter sets and the scenario-only Dark Protégé cards.
Open the scenario selector and choose **65. Shadowland**.

| Set | Printed numbers | Distinct faces |
| --- | --- | ---: |
| Shadows in the Night | 1–11 | 15 |
| Dark Protégé | 12–27 | 22 |
| Ninja Swarm | 28–36 | 9 |
| Shadow Labyrinth | 37–45 | 11 |
| Deadly Contraptions | 46–56 | 11 |
| Heart of Shadow | 57–71 | 17 |
| Black Flower | 72–78 | 8 |

## Artwork

The installed [Vax’s Table Workshop mod](https://steamcommunity.com/sharedfiles/filedetails/?id=3857827780)
provided all 93 distinct faces and the Shadowland insert. The printed numbers
at the foot of the cards determine their IDs. Repeated copies use the same
face. Only the selected Dark Protégé’s five linked encounters enter play
through setup. The seven Trap! treacheries and Whisper in the Dark form
the eight-card trap deck.

The single-image entries in `data/artwork-manifest.json` pin each Workshop
URL, source hash, installed hash, size and rotation. Retain these entries
when regenerating the catalog. The 68 upright faces keep their original
WebP bytes. The other 25 faces are main and side schemes. They use a
180-degree rotation and lossless PNG encoding to match the client.
The menu uses the transparent [Shadowland Scenario Pack](https://www.fantasyflightgames.com/product/shadowland/)
image from Fantasy Flight Games. See `pack-textures.json` for the original
WebP URL and hash. The insert SHA-256 is
`1ae5004916a065d0bf8c3141b4d4f9ef143781301c08b5e06363001001389b2c`.

## Campaign play

Use the same heroes in all three scenarios. Play Shadows in the Night,
Shadow Labyrinth and Heart of Shadow in that order. Select Shadowland in
the campaign selector for each game. As with the other boxes, enter the
results in the campaign log between games.

* Record the first villain so the labyrinth excludes that villain.
* Campaign play also excludes Daredevil and Elektra when chosen as heroes.
  Standalone play draws from all six villains.
* For each surviving player, count previous wins in which Creeping
  Corruption ended on its Overpowering side.
* After each of the first two wins, each surviving player may record
  one support or upgrade they controlled with a printed cost of 0–2.
  Enter its card ID or exact title under the corresponding reward.
  During setup the game offers eligible copies still in that player's deck
  in exchange for one corruption each.
* For expert play enter the previous remaining hit points. Enter zero for
  a defeated player who rejoins by taking a facedown encounter card.

Run `.venv\Scripts\python.exe -m unittest unit_test.test_shadowland` for
the catalog, setup, encounter and transition tests. The encounter sweep
uses additional health to isolate reveals and defeats. It is a smoke test
and does not exercise every target, payment, cancellation or timing branch.

See the [rules audit and seeded game results](../../../../docs/shadowland_audit.md)
for the corrections and the observed causes of the six losses.
