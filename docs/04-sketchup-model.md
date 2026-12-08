# 04 · SketchUp Model

There are three ways to get the model. All of them use the same Ruby builder
([`sketchup/build_hotel.rb`](../sketchup/build_hotel.rb)), and the builder reads
[`design/layout.json`](../design/layout.json).

## Option A: open the ready-made file

[`model/cocoversen_hotel.skp`](../model/cocoversen_hotel.skp) is already built.
Open it in SketchUp 2021 or newer (these versions share one file format) and pick a scene from the **Scenes** panel.

## Option B: build inside SketchUp

1. Open SketchUp with an empty template in metres.
2. Open **Extensions › Developer › Ruby Console**.
3. Run the two lines below. Change the path to wherever you cloned the repository.

   ```ruby
   load '<path to repo>/sketchup/build_hotel.rb'
   Cocoversen::HotelBuilder.build
   ```

4. The build runs as a single undoable operation and takes a few seconds. The
   console prints a summary when it finishes.
5. Save with **File › Save As…**

**`build` clears the active model first.** Run it in a new, empty file.

### Unattended build

[`sketchup/run_headless.rb`](../sketchup/run_headless.rb) builds the model,
exports a PNG of every scene to `renders/`, saves `model/cocoversen_hotel.skp`
and closes SketchUp:

```bat
"C:\Program Files\SketchUp\SketchUp 2027\SketchUp\SketchUp.exe" -RubyStartup "<path to repo>\sketchup\run_headless.rb"
```

This needs a signed-in, licensed SketchUp. If the Welcome window is waiting for
input, the script does not start. Progress is logged to `sketchup/out/build.log`.

## Option C: build without opening SketchUp

This is how the committed `.skp` was produced:

```bash
python tools/masterplan.py              # design/layout.json
ruby   sketchup/test/run_offline.rb     # runs the builder, checks it, records sketchup/out/scene.json
python tools/skp_writer.py              # model/cocoversen_hotel.skp via the SketchUp SDK
python tools/preview.py                 # renders/*.png preview images
```

- `run_offline.rb` runs the real builder against a recording stand-in for the
  SketchUp Ruby API ([`sketchup/test/fake_sketchup.rb`](../sketchup/test/fake_sketchup.rb)).
  The stand-in rejects the same bad faces that SketchUp rejects: duplicate,
  collinear or non-planar points. It also checks tags, scenes, component
  definitions and the 80 guest-room beds.
- `skp_writer.py` writes the recorded geometry through `SketchUpAPI.dll` from
  the local SketchUp install. It looks in `$SKETCHUP_SDK`, then the standard
  `C:\Program Files\SketchUp\SketchUp 20xx\SketchUp` folders; pass `--sdk` to
  point elsewhere. It then reopens the file and prints what it contains.
- Ruby 3.4 matches the Ruby bundled with SketchUp 2027.

## Model organisation

### Tags

| Tag | Contents |
| --- | --- |
| Site | Ground, boundary and garden walls, reserved plots |
| Level 0 - Ground floor | Every ground-floor level group |
| Level 1 - First floor | Every first-floor level group, including the rooftop pavilion |
| Structure | Plinths, floor slabs, columns, portal beam |
| External walls | External walls, railings, jaali screens |
| Internal walls | Partitions |
| Doors & windows | Every door, glazed door, window and shutter component |
| Roofs | Hip roofs, flat roofs, parapets |
| Furniture | Interior and outdoor furniture components |
| Landscape | Paving, lawns, hedges, trees, pergolas, chhatris |
| Water features | Reflecting pool, swimming pool, channels, fountain, pond |
| Lighting | Bollards and lantern posts |
| Circulation | Roads, parking, guest paths, fire tender loop, stairs, lifts, steps, ramps |
| Service areas | The back-of-house building, service road and yard, service tracks |

There is no second-floor tag because no building goes above G+1. A level group
carries its level tag, and the groups inside it carry their category tag. This
means you can hide, for example, *Level 1* and *Roofs* together.

### Group hierarchy

```
Buildings
 └─ <Building>                 e.g. "Guest court C3"
     ├─ Plinth                 [Structure]
     ├─ Level 0 - Ground floor [Level 0]
     │   ├─ External walls     [External walls]   one group per wall segment
     │   ├─ Internal walls     [Internal walls]
     │   ├─ Doors & windows    [Doors & windows]  component instances
     │   ├─ Stairs             [Circulation]
     │   └─ Furniture          [Furniture]        component instances
     ├─ Level 1 - First floor  [Level 1]          as above, plus slab, railings, jaali
     ├─ Columns                [Structure]
     ├─ Roofs                  [Roofs]
     └─ Lifts                  [Circulation]
Site & landscape
 └─ Ground, walls, roads, parking, paths, paving, lawns, hedges, water, trees, lights …
```

### Components

Repeated objects are component definitions, so editing one definition updates
every copy:

- **Furniture**: king bed, nightstand, wardrobe, desk, lounge chair, WC, vanity,
  shower, dining tables, banquet rounds, lounge sets, reception desk, bar,
  kitchen equipment, shelving, sun loungers, umbrellas and more.
- **Doors and windows**: one definition per kind and size, such as
  `Window 1.40x1.80`.
- **Structure**: columns, one definition per size and height.
- **Screens and pavilions**: jaali screens and chhatris. Gazebos, two-tier roofs and the clerestory bands are grouped geometry.
- **Landscape**: trees (neem, peepal, khejri, amaltas, palm, orchard), shrubs,
  bollards, lantern posts and cars.

### Scenes

| # | Scene | Notes |
| --- | --- | --- |
| 01 | Aerial master plan | Plan view, parallel projection |
| 02 | Main arrival | Eye level on the avenue, looking at the porte-cochère |
| 03 | Ground floor axonometric | Roofs and Level 1 hidden |
| 04 | First floor axonometric | Roofs hidden |
| 05 | Guestroom wing | Court C4 south face with balconies and jaali |
| 06 | Lobby and reception | Interior, toward reception and the water court |
| 07 | Restaurant | All-day dining interior |
| 08 | Swimming pool and landscape | Raised view over the pool terrace |
| 09 | Water court | Along the reflecting pool to the chhatri |
| 10 | Overall exterior perspective | Bird's-eye view from the south-east |
| 11 | Guest court garden | Inside the char bagh court of C3 |
| 12 | Guestroom interior | First-floor room in court C3, looking out to the balcony |
| 13 | Rooftop restaurant | Interior of the rooftop pavilion on the dining building |
| 14 | Event forecourt | Event hall pre-function behind its jaali screens |
| 15 | Lotus pond and gazebo | Boardwalk and gazebo over the pond east of the lobby |
| 16 | Aerial from the south-west | Oblique bird's-eye view framed like the reference image |

Shadows are set for 15 November, 10:30 IST, at 24.58° N, 73.71° E.

## Rendering

The images in [`renders/`](../renders) come from `tools/preview.py`, a small
software rasteriser with sun shadows, distance haze and anti-aliasing, used to
check and present the model. They are not photoreal renders. For final images, open the `.skp` and render the scenes with V-Ray,
Enscape, D5 or SketchUp's own export (**File › Export › 2D Graphic**).

## Changing the design

Edit [`tools/masterplan.py`](../tools/masterplan.py), not the `.skp`. Then
rerun the pipeline. The area statement, drawings, model and previews all
update from the same data.
