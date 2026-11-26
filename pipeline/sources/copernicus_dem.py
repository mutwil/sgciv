"""Copernicus GLO-30 30m DEM (land elevation) + NOAA ETOPO1 (Singapore Strait bathymetry).

Combines real 30-metre radar elevation (capturing Bukit Timah 164m, Mount Faber 105m,
Kent Ridge, Pulau Ubin & Johor hills) with NOAA ETOPO1 ocean bathymetry across the
Singapore Strait and Johor Strait. Decodes Copernicus float32 Predictor=3 COG tiles
directly in pure numpy + zlib with zero external GIS/imagecodecs dependencies.
"""

from __future__ import annotations

import csv
import zlib

import numpy as np
import tifffile

from ..core.source import Source, SourceInfo

COP_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
COP_TILES = [
    ("Copernicus_DSM_COG_10_N01_00_E103_00_DEM", 103.0, 1.0),
    ("Copernicus_DSM_COG_10_N01_00_E104_00_DEM", 104.0, 1.0),
]
ETOPO_LAT, ETOPO_LON = (1.0, 1.7), (103.4, 104.3)
ETOPO_URL = (
    "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.csv"
    f"?altitude%5B({ETOPO_LAT[0]}):1:({ETOPO_LAT[1]})%5D%5B({ETOPO_LON[0]}):1:({ETOPO_LON[1]})%5D"
)
ETOPO_FILE = "etopo_sg_strait.csv"

CROP_LON = (103.45, 104.25)
CROP_LAT = (1.02, 1.62)


def _read_copernicus_cog(path) -> np.ndarray:
    """Decode a Copernicus GLO-30 float32 Deflate + FloatingPoint Predictor=3 GeoTIFF in pure numpy."""
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        if page.predictor != 3:
            return page.asarray().astype(np.float32)
        h, w = page.shape[:2]
        tw = page.tilewidth or w
        tl = page.tilelength or page.rowsperstrip or h
        out = np.zeros((h, w), dtype=np.float32)
        nx = (w + tw - 1) // tw
        fh = tif.filehandle
        is_le = tif.byteorder == "<"
        for idx, (off, cnt) in enumerate(zip(page.dataoffsets, page.databytecounts)):
            if cnt == 0:
                continue
            fh.seek(off)
            raw = zlib.decompress(fh.read(cnt))
            # Determine tile position (row-major tile index)
            ty = (idx // nx) * tl
            tx = (idx % nx) * tw
            # TIFF tiles always store full tilewidth × tilelength (strips may be shorter on last strip)
            rows_in_tile = tl if page.is_tiled else min(tl, h - ty)
            cols_in_tile = tw if page.is_tiled else w
            buf = np.frombuffer(raw, dtype=np.uint8).reshape(rows_in_tile, cols_in_tile * 4)
            # TIFF Technical Note 3: horizontal differencing across the 4*cols byte stream per row
            dec = np.cumsum(buf, axis=1, dtype=np.uint8)
            # Byte-unshuffle: 4 planar byte streams [MSB .. LSB] -> interleaved float32
            planes = dec.reshape(rows_in_tile, 4, cols_in_tile)
            if is_le:
                # Reorder MSB..LSB into little-endian LSB..MSB
                inter = np.transpose(planes[:, ::-1, :], (0, 2, 1)).copy()
                tile = inter.view("<f4").reshape(rows_in_tile, cols_in_tile)
            else:
                inter = np.transpose(planes, (0, 2, 1)).copy()
                tile = inter.view(">f4").reshape(rows_in_tile, cols_in_tile)
            rh = min(rows_in_tile, h - ty)
            rw = min(cols_in_tile, w - tx)
            out[ty : ty + rh, tx : tx + rw] = tile[:rh, :rw]
        return out


class CopernicusDem(Source):
    info = SourceInfo(
        id="copernicus_dem",
        title="Copernicus GLO-30 30m DEM & NOAA ETOPO1 Bathymetry",
        publisher="European Space Agency (Copernicus) & NOAA NCEI",
        homepage="https://registry.opendata.aws/copernicus-dem/",
        license="Copernicus Open Access / Public Domain",
        description="30 m satellite elevation model over Singapore, Johor & Batam/Bintan combined with "
        "1-arcminute NOAA ETOPO1 bathymetry for the Singapore and Johor Straits.",
        used_for=["Hex land elevation (Bukit Timah 164m, ridges & coastal reclaimed lowlands)", "Sea depth & hill-shading"],
    )

    def fetch(self, force: bool = False) -> None:
        for name, _, _ in COP_TILES:
            url = f"{COP_BASE}/{name}/{name}.tif"
            self.download(url, f"{name}.tif", force=force, expect_binary=True)
        self.download(ETOPO_URL, ETOPO_FILE, force=force)

    def process(self) -> dict:
        out_w = 1440  # ~60m spacing over 0.80° lon
        out_h = 1080  # ~60m spacing over 0.60° lat
        dem = np.zeros((out_h, out_w), dtype=np.float32)

        lons = np.linspace(CROP_LON[0], CROP_LON[1], out_w)
        lats = np.linspace(CROP_LAT[1], CROP_LAT[0], out_h)  # north to south

        used = [ETOPO_FILE]
        for name, lo0, la0 in COP_TILES:
            fn = f"{name}.tif"
            used.append(fn)
            arr = _read_copernicus_cog(self.raw_dir / fn)
            th, tw = arr.shape[:2]
            x_mask = (lons >= lo0) & (lons < lo0 + 1.0)
            y_mask = (lats >= la0) & (lats <= la0 + 1.0)
            if not np.any(x_mask) or not np.any(y_mask):
                continue
            xi = np.clip(((lons[x_mask] - lo0) * tw).astype(np.int32), 0, tw - 1)
            yi = np.clip(((la0 + 1.0 - lats[y_mask]) * th).astype(np.int32), 0, th - 1)
            dem[np.ix_(np.where(y_mask)[0], np.where(x_mask)[0])] = arr[np.ix_(yi, xi)]

        npz_path = self.raw_dir.parent.parent / "interim" / "_dem_sg.npz"
        npz_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(npz_path, dem=dem)

        lat, lon, alt = [], [], []
        with open(self.raw_dir / ETOPO_FILE, newline="", encoding="utf-8") as f:
            rows = csv.reader(f)
            next(rows), next(rows)
            for la, lo, al in rows:
                if al == "NaN":
                    continue
                lat.append(round(float(la), 4))
                lon.append(round(float(lo), 4))
                alt.append(int(round(float(al))))

        # Sanity check Bukit Timah Hill (~103.776°E, 1.355°N)
        bt_x = int((103.776 - CROP_LON[0]) / (CROP_LON[1] - CROP_LON[0]) * out_w)
        bt_y = int((CROP_LAT[1] - 1.355) / (CROP_LAT[1] - CROP_LAT[0]) * out_h)
        bt_peak = float(dem[max(0, bt_y - 5) : bt_y + 6, max(0, bt_x - 5) : bt_x + 6].max())
        print(f"    Copernicus DEM {out_h}×{out_w} (max={float(dem.max()):.1f}m, Bukit Timah={bt_peak:.1f}m) · {len(alt):,} ETOPO1 pts")
        return {
            "vintage": "Copernicus GLO-30 (30m) & NOAA ETOPO1 (1 arc-minute)",
            "_files": used,
            "npz": str(npz_path),
            "shape": [out_h, out_w],
            "lon_min": CROP_LON[0],
            "lon_max": CROP_LON[1],
            "lat_min": CROP_LAT[0],
            "lat_max": CROP_LAT[1],
            "etopo_lat": lat,
            "etopo_lon": lon,
            "etopo_alt": alt,
        }
