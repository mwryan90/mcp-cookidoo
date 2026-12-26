# Where the cooking settings come from

`cooking_guide.py` tells the model which settings to use and `cooking_checks.py` refuses or
questions unsafe ones. This page says what they rest on. Researched on 24 December 2026.

When sources disagree, the order is: manual and safety notice of the device, Vorwerk's charts,
what Cookidoo's recipes do, then other tested recipes. The stricter value wins where the machine or
the cook could be harmed, and the shorter time where food can be spoiled.

## Measured in Cookidoo's recipes

The settings of 643 recipes of the Australian and New Zealand catalogue (about 2,300 settings, 160
searches from soup to sorbet) were counted by job. Only the counts were kept. Some results:

| Job | Recipes | What they use |
| --- | --- | --- |
| Chop onion | 193 | 3 to 5 s at speed 5 (half of them); 80% take 7 s or less |
| Grate hard cheese | 63 | 10 s at speed 9 or 10; 80% between 7 and 15 s |
| Garlic or ginger alone | 54 | 3 to 5 s at speed 7 |
| Soften onions | 103 | 3 min, 120°C, speed 1; 5 min with more vegetables |
| Warm yeast in liquid | 47 | 2 min, 37°C, speed 1 |
| Mix cake batter | 105 | 10 to 20 s at speed 4 or 5 |
| Dough mode | 104 | 2 to 3 min for bread, up to 10 min for rich dough |
| Whip with the butterfly whisk | 92 | speed 3 or 4, never more |
| Heating, all jobs | 1,100 settings | speed 4 or less, with one exception |

Softening time follows the weight: in a closer look at 34 recipes, 100 to 240 g of vegetables mostly
took 3 to 5 min and 320 to 450 g of onion or leek 10 to 12 min. In a home test on a TM7, 235 g of
onion, carrot, celery, ginger and garlic was at 95°C after 5 min at 120°C and turned out well after
10 min, so the guide allows 8 to 10 min for firm vegetables.

The checks were run over the same recipes to find false alarms. Three are refused, each for a
setting the current manual or recall rules out (a casserole at 110°C, a soup at speed 3 on the TM7,
a soup with the measuring cup in at 100°C), and one because its amount could not be read. Warnings
about liquid above 100°C (5%) and about steaming water (6%) are more common, as older recipes are
less strict. This shows that good recipes pass, not that every unsafe one is caught.

## Limits

| Rule | Source |
| --- | --- |
| Bowl 2.2 l; browning at most 100 ml oil; butterfly whisk at most speed 4 (TM7 also 100°C, 2 h); on the TM7 soups, casseroles and jams at most 100°C and speed 2 (blending is separate), simmering basket at most 100°C; no oil heated on its own; 500 g water for 30 min of steaming | [TM7 manual](https://assets.vorwerk.com/content/dam/general/zendesk-guide/manuals/tm7_2025-04/user%20manual_TM7_11012_V1.0_GB.pdf), [TM6 manual](https://www.vorwerk.com/gb/en/c/dam-home/service/instruction-manuals/TM6_digital_manual_MGB-en-GB_prefill_20190207.pdf), [TM5 manual](https://www.vorwerk.com/gb/en/c/dam-home/service/instruction-manuals/Thermomix-tm5-user-manual.pdf) |
| No TM6 measuring cup in the lid at 95°C and hotter, also on a TM5 | [Product Safety New Zealand](https://www.productsafety.govt.nz/recalls/thermomix-tm6-measuring-cup/), [Thermomix New Zealand](https://thermomix.co.nz/pages/thermomix-safety-instructions) |
| Hard cheese 150 g in pieces of 1 x 1.5 cm (stricter than Vorwerk's chart), dates 200 g, hard and frozen pieces no bigger than an ice cube | [Thermomix New Zealand](https://thermomix.co.nz/pages/thermomix-model-support) |
| 1 kg of dough | [Cookidoo, dough mode](https://cookidoo.co.uk/foundation/en-GB/pages/tm-modes-explained-dough). Some Cookidoo breads weigh up to 1.3 kg, so the check starts there |
| Browning 100 to 250 g meat, 4 to 8 min | [Cookidoo, high temperature](https://cookidoo.co.uk/foundation/en-GB/pages/tm-modes-explained-high-temperature) |
| Hot soup in blend mode, 1 min to speed 8 | [Cookidoo, blend mode](https://cookidoo.co.uk/foundation/en-GB/pages/tm-modes-explained-blend) |
| 250 g more water for each further 15 min of steaming | [Cookidoo, steaming](https://cookidoo.co.uk/foundation/en-GB/pages/tm-modes-explained-steaming) |
| Dried kidney beans soaked 5 h and boiled briskly 10 min | [MPI, natural toxins](https://www.mpi.govt.nz/food-safety-home/safe-eat/natural-toxins-in-vegetables-and-beans/) |

## Settings by amount

- Chopping, milling, mincing and steaming: Vorwerk's
  [chopping and steaming charts](https://mythermomixadventures.com/wp-content/uploads/2025/05/Thermomix-chopping-steaming-settings.pdf)
  (International Help Center, 2021). They predate the TM7 and give no separate values for it.
- Risotto, rice, pasta, polenta, custard, dough, emulsions and meat: recipes compared across
  Thermomix Australia, Vorwerk France and Spain, Cookomix, Skinnymixers, ThermoFun, Tenina,
  Thermobliss, Alyce Alexandra, Ricette Bimby and Rezeptwelt, next to the counts above.

## Not settled

- We found no published chopping times measured on the TM7, or a hot-liquid limit below 2.2 l.
- Sources differ widely on frozen fruit, espresso grind, rice per water and rich dough. The guide
  gives the cautious end and tells the model to look up similar recipes.
- The settings were compared, not cooked. Corrections from the kitchen are welcome.
