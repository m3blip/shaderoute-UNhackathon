# Midtown LiDAR point clouds

Downloaded the 16 tiles intersecting the project bbox: west -73.995, south 40.744, east -73.965, north 40.769. These are full source tiles, so they extend beyond the bbox. The original building, tree, sun-position and heuristic sun-exposure CSVs remain unchanged alongside this folder.

- Source: [NOAA Digital Coast, 2017 NYC Topobathy LiDAR](https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/laz/geoid18/9306/index.html), City of New York acquisition.
- Selection: [New York State tile index](https://orthos.its.ny.gov/arcgis/rest/services/vector/las_indexes/MapServer/10), spatial intersection with the project bbox. The 16 tile IDs map uniquely to NOAA filenames dated May 4, 2017.
- Files: 16 `.copc.laz` compressed point clouds, 1,416,527,726 bytes in total (about 1.42 GB).
- Points: 212,777,493, all decoded successfully with laspy/lazrs; counts match LAS headers. Individual SHA-256 checksums and classification counts are in `manifest.json`.
- Native horizontal CRS: NAD83(2011) / UTM zone 18N (EPSG:6347), metres. Vertical: NAVD88 height (EPSG:5703), NOAA GEOID18 realization, metres. Retain this native CRS in the source files; do not assume WGS84 UTM (EPSG:32618) or feet.
- Coverage: the union of transformed point-cloud header bounds covers the requested bbox. This tests tile extent coverage, not uniform point density or absence of acquisition gaps. The state index polygons have small gaps and are retained unchanged for provenance.
- The capture is from 2017 and does not represent current construction or canopy. Raw point clouds are now available; DSM and time-specific shadow/sunlit layers still need to be derived. Noise and water classes must be handled during that processing.

## Files and regeneration

`download_urls.txt` lists the exact 16 source URLs. `tile_index.geojson` preserves the state selection in EPSG:4326, `metadata.xml` is the official NOAA metadata with whitespace normalized, and `manifest.json` records validation and hashes. The large point clouds are gitignored; provenance is kept in Git. A fresh checkout needs the downloads:

```bash
cd backend/app/data/sources/lidar
while IFS= read -r url; do
  name="${url##*/}"
  curl --fail --location --retry 2 "$url" -o "$name.part" && mv "$name.part" "$name"
done < download_urls.txt
```

The optional reader is in `backend/app/data/requirements-precompute.txt` and installed only in the isolated data environment. Backend runtime requirements are unchanged.
