# Elektra and Iron Fist

The source build uses the two normal starters in `deck/starter`. Elektra has
15 signature and 25 Aggression/Basic cards, plus a separate six-card Ninja
deck. Iron Fist has 15 signature and 25 Protection/Basic cards. Each has an
obligation and five nemesis cards. Linked treacheries enter setup through
Double-Cross. Card identifiers, stats and rules were checked against the
local MarvelCDB pack snapshots and the supplied scans.

| Pack | Distinct faces | Hall of Heroes | Vax's Table | Existing library |
| --- | ---: | ---: | ---: | ---: |
| Elektra | 40 | 31 | 6 | 3 |
| Iron Fist | 34 | 30 | 4 | 0 |

The count includes both identity sides. Repeated copies share one image.
The [Elektra](https://hallofheroeslcg.com/elektra/) and
[Iron Fist](https://hallofheroeslcg.com/iron-fist/) files are the previews
and screenshots retained in the workspace image audit. Resolution varies.
Energy, Genius and Strength use the library's 01088–01090 artwork.

[Marvel Champions – Vax's Table](https://steamcommunity.com/sharedfiles/filedetails/?id=3857827780)
supplied the remaining faces through its local Workshop JSON. No Workshop
scripts were run. The obligation and nemesis entries are 63028–63033 and
64026–64029. Eight are WebP files despite the PNG extension in the URL.
The two Steam side schemes are PNG. The deck menu uses the transparent
hero pack images from Fantasy Flight Games for [Elektra](https://www.fantasyflightgames.com/product/elektra/)
and [Iron Fist](https://www.fantasyflightgames.com/product/iron-fist/).
See `pack-textures.json` for the original WebP URLs and hashes.

## Artwork installation and verification

The source catalog `artwork-2026-12-26-ef1` extends the existing archive
catalog. It adds 71 individually pinned image entries and three aliases.
No new GitHub artwork release has been published. The library can install
these faces independently of an application release. Each `face-<id>`
entry in `data/artwork-manifest.json` records its source URL, byte size
and SHA-256. The corresponding card entry records the installed bytes,
dimensions, type and SHA-256. The client checks both hashes. To match the
game's landscape orientation, 63030 and 64029 rotate 180 degrees and
63034 rotates 90 degrees counterclockwise. All other images retain the
source bytes.

The previous catalog's Workshop recipe covers the inherited ZIPs. When
building another catalog, retain these single-image entries, aliases,
card dependencies and provenance until superseded by reviewed replacements.
The older ZIP-only recipe alone cannot regenerate these additions.

Run `.venv\Scripts\python.exe -m unittest unit_test.test_elektra_iron_fist`
from the repository root to check registration, launch dependencies, image
validation and headless gameplay. The suite exercises both starters solo
and together against Rhino. It does not exhaust every encounter and
multiplayer interaction.
