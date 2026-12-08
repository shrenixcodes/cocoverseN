# 01 · Programme Analysis

Source: client area programme *80-Room Hill Heritage Luxury Hotel – Detailed Program*
(transcribed in [`design/programme.json`](../design/programme.json)).

## 1. Corrected programme totals

The subtotals printed at the bottom of the programme sheet do not match the line
items above them. Each printed subtotal leaves out the last one or two rows of its
group, which looks like a spreadsheet `SUM` range ending one or two rows early.
The circulation subtotal is printed as `0`.

| Group | Sum of line items (m²) | Printed subtotal (m²) | Rows missing from the printed sum |
| --- | ---: | ---: | --- |
| Guest rooms (80 × 45) | 3,600 | 3,600 | — |
| Lobby | 480 | 390 | Luggage 40, Public toilets 50 |
| Restaurants / F&B | 1,000 | 880 | Stores 70, Toilets 50 |
| Rooftop (enclosed) | 500 | 400 | Toilets 50, Indoor circulation 50 |
| Banquet / Events | 550 | 470 | Store 30, Toilets 50 |
| Back-of-house | 1,070 | 920 | Receiving 50, Loading/service 100 |
| Circulation & cores | 800 | 0 | Entire row |
| **Hotel enclosed total** | **8,000** | **6,660** | **1,340 m² unaccounted** |
| Outdoor rooftop terrace (separate) | 300 | 50 | Printed value is wrong |

**The design is based on the corrected figures: 8,000 m² enclosed plus a
300 m² open rooftop terrace.** The sum check is repeated automatically by
`tools/area_statement.py`.

## 2. Reading of the programme

| Component | Zone | Level | Key adjacencies |
| --- | --- | --- | --- |
| Guest rooms | Private | G and G+1 | Guest paths, views, housekeeping service route |
| Lobby group | Public | G | Arrival court, porte-cochère, water court, F&B and banquet links |
| Restaurants / F&B | Public | G | Water court, pool deck, F&B kitchen, rooftop above |
| Rooftop | Public | +1 (over F&B) | F&B kitchen and service lift below, views to the hills |
| Banquet / Events | Semi-public | G | Its own event forecourt, main kitchen, separate from the guest heart |
| Back-of-house | Service | G | Service gate, loading dock, main kitchen ↔ banquet and F&B kitchen |
| Circulation & cores | All | G and +1 | Guest stair/lift cores, service corridors, service lift |

Observations:

- **Two kitchens.** The programme lists a 180 m² *Kitchen* under F&B and a 180 m²
  *Main kitchen* under back-of-house. They are treated as a restaurant finishing
  kitchen (all-day dining, specialty, café, room service) and a production
  kitchen (banquet, bakery and cold kitchen support, staff dining). The rooftop
  kitchen (80 m²) sits directly above the F&B kitchen and shares the service lift.
- **The rooftop is the only programmed upper level outside the guest wings.** It
  is placed on the roof of the single-storey dining pavilion, so it reads as an
  open pavilion on a terrace and the whole hotel stays within G+1.
- **Guest rooms are a single type of 45 m² gross.** The note says the allowance
  covers room, bath, entry, seating and balcony. This gives a 5.0 m × 7.5 m room
  plus a 5.0 m × 1.5 m balcony or terrace.
- **800 m² of circulation is tight for a spread-out resort.** The low-rise plan
  uses open, roofed verandahs and garden walks for most guest movement. These are
  semi-open spaces, so they are listed separately from enclosed circulation in
  the area statement.

## 3. Missing information

These items are not in the brief. They are recorded here instead of being
silently invented.

| Topic | Status | Assumption used for this design |
| --- | --- | --- |
| Site location | Not given | Aravalli foothills, Rajasthan (hot semi-arid / composite climate, ≈ 24.6° N). The brief raises Rajasthan as a possible context and the programme is titled *Hill Heritage*. |
| Site area, shape, dimensions | Not given | Rectangular site of 260 m (E–W) × 200 m (N–S) = 5.2 ha |
| North point and orientation | Not given | Long site edge runs east–west. Project north = true north. |
| Access | Not given | Public road along the south boundary, with a separate service gate |
| Views | Not given | Main views to the north and north-west (hills) |
| Topography | Not given | Gentle fall to the north. All buildings sit on 600 mm stone plinths, and the model is built on a level datum. |
| Setbacks, FAR, ground coverage, height | Not given | ≥ 12 m setbacks on all sides, ground coverage ≤ 25 %, height ≤ 15 m |
| Parking norm | Not given | About 1 car per room, plus event and staff demand → 80 landscaped bays plus a service yard |

### Spaces a luxury resort normally needs but the programme does not list

The brief's narrative asks for **spa and wellness** and a **swimming pool**, but
neither appears in the area programme. Other items are also missing:

| Missing space | Treatment in this design |
| --- | --- |
| Spa and wellness (treatment rooms, fitness, changing) | A ≈ 2,000 m² landscaped plot is **reserved** east of the arrival court. It is shown as a reserve in plans and in the model, and is **not** counted as programme area. |
| Swimming pool, pool deck, plant room | Outdoor pool and deck designed and modelled. The plant room is assumed below the deck and not counted. |
| Front office / admin back office | Provided in the arrival pavilion (≈ 99 m²) and flagged as an **addition**. |
| Gatehouse / security | Small gateway pavilion at the main entrance, flagged as an **addition**. |
| Guest-floor housekeeping pantries | Included in each guest-court core as part of circulation and cores. |
| Room mix (suites, accessible rooms) | All 80 rooms are modelled at 45 m². Four ground-floor rooms, one per court, are designated accessible. Combining pairs of bays into suites is suggested as a follow-up. |
| MEP plant (transformer, DG, STP, WTP, fire pump and tank, chillers) | A utility yard is allocated beside the service yard. Sizing needs an MEP brief. |
| Staff accommodation, retail, kids' club | Not provided. Flagged for the client. |

These gaps should be confirmed with the client before the design is developed further.
