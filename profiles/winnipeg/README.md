# Winnipeg

A daily, unofficial map of [City of Winnipeg winter skating listings](https://legacy.winnipeg.ca/publicworks/parksOpenSpace/ThingsToDo/PleasureRinks.stm). Each deployment includes a standalone index.html with the data embedded and a machine-readable rinks.json. Standard and Satellite work offline. Google Maps links require internet access.

## How it updates

The updater rebuilds the list from the current City page. Additions and removals need no approval. The timestamp records when the source was downloaded in Winnipeg time, not when staff inspected the ice. The City’s blanket pleasure rink closure and named skating pond maintenance notices override badges. Status conflicts at St. Vital Duck Pond and unknown badge text receive Verify. The parser expects recognizable pond paragraphs and pleasure rink tables. Changes to the source format may require maintenance.

The locations.json file supplies coordinates for known name and address combinations. It does not control membership. New or changed listings use the City's Addresses dataset. An exact civic address with a unique point gets an approximate pin. A lookup failure, ambiguous match or nonstandard address leaves the listing searchable with a Google Maps text search link. The next run retries it. Municipal address points can be some distance from the ice. Optional precise coordinates can be added to locations.json as [name, address, latitude, longitude, note]. The static offline basemap stays fixed across refreshes.

## Sources and credits

Contains information licensed under the [Open Government Licence – Winnipeg](https://data.winnipeg.ca/). City datasets include [Addresses](https://data.winnipeg.ca/d/cam2-ii3u), [Park Asset Inventory](https://data.winnipeg.ca/d/dk7c-zxyd), [Parks and Open Space](https://data.winnipeg.ca/d/tx3d-pfxq) and [LRS Speed Limits](https://data.winnipeg.ca/d/j5wn-5wz7). The City does not endorse this map. The winter skating page is a separate source of listing facts. See the [City conditions of use](https://www.winnipeg.ca/connect/conditions-use).

The Standard map uses water features from [OpenFreeMap](https://openfreemap.org/) and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. Leaflet 1.9.4 and its BSD licence are embedded in the generated map. Keep map attribution visible.

## Satellite

Contains modified Copernicus Sentinel data 2026. The satellite layer uses [Sentinel-2B Level-2A true colour imagery](https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/14/U/PA/2026/9/S2B_14UPA_20260921_0_L2A/TCI.tif) acquired September 21, 2026, distributed via the Copernicus Sentinel-2 cloud-optimized GeoTIFF collection on AWS. The source resolution is approximately 10 metres per pixel. Zooming in enlarges that image. The photo cannot establish current ice conditions.

The following GDAL commands reproduce the crop from the linked TCI.tif. Update the date, bounds and credits in config.json if replacing it.

    gdalwarp -t_srs EPSG:3857 -te_srs EPSG:4326 -te -97.56 49.6 -96.72 50.15 -ts 4800 0 -r bilinear TCI.tif satellite.tif
    gdal_translate -of WEBP -co QUALITY=77 satellite.tif satellite.webp

## Indoor public skating and The Forks

The [City public skating schedule](https://www.winnipeg.ca/recreation-leisure/recreation-programs/free-programs/skating) and venue links in indoor.json supply the 2026–27 schedules. These are curated public sessions, not building hours, league bookings, stick-and-puck or members-only skates. Some community arenas have no published times. They remain visible with Verify. The indoor markers use civic addresses and may represent a building or complex rather than the ice entrance.

Most schedules need seasonal updates in indoor.json. Weekly windows use local 24-hour times and English three-letter weekdays. Special dates replace weekly hours. Skip dates cancel them. The start and end dates bound the period for which the schedule can be used. Outside that period the map shows Verify. The browser checks the current time every 15 seconds and when the tab becomes visible. JSON status is the build-time value. Session details contain start and end timestamps in milliseconds and a local display label.

The daily build also reads [Keith Bodley public skate dates](https://kirkfieldwestwood.com/ice/), [Dakota public skating](https://dakotacc.com/drop-in/public-skating/) and [The Forks conditions](https://www.theforks.com/events/skating-trail-and-park-conditions). The two approximate Forks pins use separate rink indicators. Neither represents the river trail. If a page cannot be read, the affected listings show Verify. Late cancellations, capacity limits, closures and added sessions may differ from the map. Check with the venue before travelling.

## Community outdoor ice

The Community filter groups additional outdoor facilities by site. Each community.json entry has one pin, even when there are multiple ice surfaces. The pins use the City’s [park assets](https://data.winnipeg.ca/d/dk7c-zxyd) and [recreation complex directory](https://data.winnipeg.ca/d/bmi4-vvs2). These centres manage ice locally and their public skating times can vary. The McBey outdoor site is marked Closed based on the centre’s unsafe ice warning. Review the centre’s page and clear the closed flag and warning in community.json when it reopens. Verify means the map has no confirmed current opening report. Indoor arena schedules do not determine outdoor availability.

## Calendar regions

East, West, South, Central and North are approximate geographic groups for finding nearby indoor public skates. They are not official municipal boundaries. The region field in indoor.json is assigned by arena location and shared by all its sessions. The calendar uses the same dated slots as the indoor map and formats start and end times in Winnipeg time at build time.


## Free skate banner

Only dated sessions with an explicit `free` flag qualify. The City’s free skating program (including St. Vital Centennial and Transcona East End), Corydon, Seven Oaks, Dakota (registration required), and Keith Bodley publish free sessions. Richmond Kings’ Saturday 1–2 pm family skate was reported by a community member. December 26 through March 13 is an estimated window. Confirm holidays with South Winnipeg. Use `bannerNote` for restrictions that need to appear before a visitor opens the listing.

[St. Norbert](https://www.stnorbertcc.ca/) advertises free Sunday skating without a season range. [Glenwood](https://www.glenwoodcommunitycentre.com/publicskating) offers free drop-ins on dates listed in its events calendar. Neither has a verified date range in this profile. [University of Manitoba Recreation Services](https://umanitoba.ca/community/sport-recreation/recreation-services/group-fitness-and-casual-rec-use) lists leisure skating, but free general admission is unconfirmed.
