# Winnipeg

A daily, unofficial map of [City of Winnipeg winter skating listings](https://legacy.winnipeg.ca/publicworks/parksOpenSpace/ThingsToDo/PleasureRinks.stm). Each deployment includes a standalone index.html with the data embedded and a machine-readable rinks.json. The street layer and Google Maps links require internet access.

## How it updates

The updater rebuilds the list from the current City page. Additions and removals need no approval. The timestamp records when the source was downloaded in Winnipeg time, not when staff inspected the ice. Status conflicts at St. Vital Duck Pond and unknown badge text receive Verify. The parser expects recognizable pond paragraphs and pleasure rink tables. Changes to the source format may require maintenance.

The locations.json file supplies coordinates for known name and address combinations. It does not control membership. New or changed listings use the City's Addresses dataset. An exact civic address with a unique point gets an approximate pin. A lookup failure, ambiguous match or nonstandard address leaves the listing searchable with a Google Maps text search link. The next run retries it. Municipal address points can be some distance from the ice. Optional precise coordinates can be added to locations.json as [name, address, latitude, longitude, note]. The static offline basemap stays fixed across refreshes.

## Sources and credits

Contains information licensed under the [Open Government Licence – Winnipeg](https://data.winnipeg.ca/). City datasets include [Addresses](https://data.winnipeg.ca/d/cam2-ii3u), [Park Asset Inventory](https://data.winnipeg.ca/d/dk7c-zxyd), [Parks and Open Space](https://data.winnipeg.ca/d/tx3d-pfxq) and [LRS Speed Limits](https://data.winnipeg.ca/d/j5wn-5wz7). The City does not endorse this map. The winter skating page is a separate source of listing facts. See the [City conditions of use](https://www.winnipeg.ca/connect/conditions-use).

The overview uses water features from [OpenFreeMap](https://openfreemap.org/) and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. Street tiles are from CARTO. Leaflet 1.9.4 and its BSD licence are embedded in the generated map. Keep map attribution visible.
