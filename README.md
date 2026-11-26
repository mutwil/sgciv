# sgciv — Singapore as a Strategy Game

**[Launch Live Map → https://mutwil.github.io/sgciv/](https://mutwil.github.io/sgciv/)**

Singapore's real geography, economy, public housing, transit, science, safety, and multi-faith society drawn like a 4X strategy-game map — inspired by Andrej Karpathy's [`usaciv`](https://github.com/karpathy/usaciv) and [`dkciv`](https://mutwil.github.io/dkciv/).

Zero invented numbers: every tile, lens, yield, and advisor chart is computed from live official public datasets with SHA-256 provenance tracked in `web/data/sources.json`.

## Highlights
- **High-resolution hex terrain** (`R = 0.35 km`, `128×111` Albers grid): `2,410` Singapore land hexes, `89` freshwater reservoir hexes, `11` waterways, `5` URA Planning Regions, `55` Master Plan 2019 Planning Areas, and `33` Towns/Hubs (`★ Marina Bay` capital).
- **30 Interactive Map Lenses**: Density, Age, Seniors 65+, English at Home, Ethnicity, Household Income, HDB Resale Price, Price/m², S$1M+ HDB Flats, Private Housing %, University Degrees, PMET %, OpenAlex Scientific Output, SPF Crime & Loanshark Rates, MRT/Bus & Car Commute, Commute Time, Homeownership, UNESCO NEA Hawker Centres, 6-Faith Religious Mosaic, Weather & Haze Events, Tree Canopy, Mangroves, and Built-Up Land.
- **11 Deep Advisors & Town View**: Economy (S$789.5B GDP), People (4.20M residents / 6.21M total), Prosperity & HDB (2,057 S$1M+ HDB deals), Knowledge (OpenAlex 527 SG institutions + S$15.0B A\*STAR R&D), Crime & Facts (SPF 1,740 major offences, S$132,668 Cat A COE, 12 Fascinating Singapore cards), Culture & Wonders (30 sites), Energy & Water (CCGT, Floating Solar, NEWater), Commerce (44.7M TEUs & 70.0M Changi pax), Land (City in Nature), Military (SAF), and Explorer.
- **Playful *Carta Marina* Neighbours**: Affectionate antique cartography strictly over Johor (Durian Dragon, 3-Hr Causeway Jam, Iskandar Monitor Lizard, Pasir Gudang Tiger), Batam/Bintan (Komodo Sea Dragon with coconut, Bintan Resort Ferry), and the Singapore Strait (Sea Serpent & Container Vessel).

## Public Data Sources
1. **SingStat Table Builder** — General Household Survey 2025 (`C020123–C020155`), GDP (`M015731`), Population (`M810001`), Fertility & Life Expectancy (`M810091`, `M810501`), Gini (`C030036`), Unemployment (`M182332`), SPF Crime (`M890931`, `M890941`), Changi (`M650601`), Port (`M650381`), COE (`M651121`), Vehicles (`M650391`), Solar & Electricity (`M891611`, `M890841`), Climate (`M890191`), National R&D Survey (`M081331`, `M081311`, `M085891`, `M085901`).
2. **data.gov.sg / URA / HDB / NEA / NParks** — Master Plan 2019 Planning Area polygons, trailing 12-month HDB Resale Register, 129 NEA Hawker Centres, 462 NParks Parks.
3. **OpenAlex & ROR v2** — 527 Singapore research institutions (NUS, NTU, A\*STAR, Duke-NUS, SGH, NUHS, SMU, SUTD, etc.).
4. **Copernicus GLO-30 DEM & NOAA ETOPO1** — 30m elevation (Bukit Timah) & Singapore Strait bathymetry.
5. **ESA WorldCover 2021 (10m Sentinel-2)** — Tropical forest canopy, mangroves, wetlands, and urban footprint.

## Rebuild Locally
```bash
python3 -m pipeline run
python3 -m pipeline check
python3 -m pipeline serve --port 8766
```
