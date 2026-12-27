# Provenance

`taxa.csv.gz` and `occurrences.csv.gz`: answers, unchanged, from the Paleobiology Database's data service, version 1.2. The two addresses are in `scripts/build.py`. Retrieved 27 December 2026 with User-Agent `DataHub (+https://datahub.io)`, 30 seconds apart as its robots.txt asks. The scheduled job replaces them.

Licence, from the header of each file: "Creative Commons CC0". The build stops if that line goes missing.

Changes made: accepted species in Dinosauria kept; birds and their nearest relatives (Avialae) left out; footprints and eggs left out by the database's own marks and by their names; year split from the namer; group worked out from the database's tree; period worked out from the age range; countries added from the list of finds; counts by decade and country.
