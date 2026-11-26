"""ESA WorldCover 2021 v200 (10m Sentinel-2 satellite land cover) over Singapore, Johor & Batam/Bintan.

A single 3°×3° tile (N00E102: 102°E..105°E, 0°N..3°N) covers 100% of Singapore plus
Malaysian Johor (north) and Indonesian Batam/Bintan (south). We extract a high-resolution
cropped window (~45–60 m pixel pitch) over 103.48°E..104.22°E, 1.04°N..1.60°N so both
Singapore land cover AND razor-sharp foreign coastlines sample instantaneously.
"""

from __future__ import annotations

import numpy as np
import tifffile

from ..core.source import Source, SourceInfo

BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
TILE_CODE = "N00E102"
TILE_LON0, TILE_LAT0 = 102.0, 0.0
FILE = f"ESA_WorldCover_10m_2021_v200_{TILE_CODE}_Map.tif"

# Crop window covering Singapore + Johor Bahru + Batam/Bintan with generous margin
CROP_LON = (103.45, 104.25)
CROP_LAT = (1.02, 1.62)


class WorldCover(Source):
    info = SourceInfo(
        id="worldcover",
        title="ESA WorldCover 2021 v200 (10m Sentinel-2 land cover)",
        publisher="European Space Agency (ESA) / VITO",
        homepage="https://esa-worldcover.org/",
        license="CC BY 4.0",
        description="Global 10 m satellite land cover classification (tropical rainforest, mangrove, grassland, "
        "urban built-up, permanent water & reservoirs) over Singapore, southern Johor and Batam/Bintan.",
        used_for=[
            "Hex land cover (rainforest, mangrove, urban, grassland, reservoirs)",
            "Razor-sharp Johor & Batam/Bintan foreign land masks",
            "Land advisor & green canopy lenses",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        self.download(f"{BASE}/{FILE}", FILE, force=force, expect_binary=True)

    def process(self) -> dict:
        p = self.raw_dir / FILE
        with tifffile.TiffFile(p) as tif:
            # Find overview closest to ~4500..9000 px wide (full 36000 is 10m; 4500 is ~74m; 9000 is ~37m!)
            chosen = tif.pages[0]
            for page in tif.pages:
                if 4000 <= page.shape[1] <= 10000:
                    chosen = page
            arr = chosen.asarray()
            h, w = arr.shape[:2]
            # Tile spans [102..105] E, [0..3] N (row 0 = 3°N, row h-1 = 0°N)
            x0 = max(0, int((CROP_LON[0] - TILE_LON0) / 3.0 * w))
            x1 = min(w, int(np.ceil((CROP_LON[1] - TILE_LON0) / 3.0 * w)))
            y0 = max(0, int((TILE_LAT0 + 3.0 - CROP_LAT[1]) / 3.0 * h))
            y1 = min(h, int(np.ceil((TILE_LAT0 + 3.0 - CROP_LAT[0]) / 3.0 * h)))
            crop = arr[y0:y1, x0:x1].astype(np.uint8)
            # Exact geographic bounds of the cropped pixel grid
            lon_min = TILE_LON0 + 3.0 * (x0 / w)
            lon_max = TILE_LON0 + 3.0 * (x1 / w)
            lat_max = TILE_LAT0 + 3.0 - 3.0 * (y0 / h)
            lat_min = TILE_LAT0 + 3.0 - 3.0 * (y1 / h)
            print(f"    {TILE_CODE}: overview {h}×{w} → cropped {crop.shape[0]}×{crop.shape[1]} (~{333000/w:.0f}m/px)")

        npz_path = self.raw_dir.parent.parent / "interim" / "_worldcover_sg.npz"
        npz_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(npz_path, crop=crop)
        return {
            "vintage": "ESA WorldCover 2021 v200 (cropped high-res Sentinel-2 window)",
            "_files": [FILE],
            "npz": str(npz_path),
            "shape": [int(crop.shape[0]), int(crop.shape[1])],
            "lon_min": round(lon_min, 6),
            "lon_max": round(lon_max, 6),
            "lat_min": round(lat_min, 6),
            "lat_max": round(lat_max, 6),
        }
