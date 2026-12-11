#!/usr/bin/env bash
# Live replay of the 2026-12-07 campaign. NEEDS INTERNET. NOT RUN BY run_offline.sh.
#
# These are the same requests, in the same order, as evidence/requests.csv
# seq 1-39. During the campaign they were typed one at a time; this file was
# assembled afterwards from the ledger and has NOT itself been executed end
# to end. A replay appends to evidence/requests.csv and counts against the
# same 120 request / 20 file / 60 MiB budget, so start a new campaign with an
# empty ledger:   mv evidence/requests.csv evidence/requests.2026-12-07.csv
#
# The catalog file name (aca-federal-upper-limits-11242026.csv) and listing
# JSON name change every month. Resolve the current ones from request 1 and
# request 4 before sending requests 8, 9 and 34; do not guess them.
set -u
cd "$(dirname "${BASH_SOURCE[0]}")/.."
F="python3 -I scripts/ful_fetch.py"; A="python3 -I scripts/ful_api.py"
DS=ce4cf49b-a21b-5a53-bbc3-509414940847
Y=( 'conditions[0][property]=year' 'conditions[0][value]=2026' 'conditions[0][operator]==' )
ym() { printf '%s\n' "${Y[@]}" 'conditions[1][property]=month' "conditions[1][value]=$1" 'conditions[1][operator]=='; }
S=( 'sorts[0][property]=ndc' 'sorts[0][order]=asc' )

$F get "https://data.medicaid.gov/api/1/metastore/schemas/dataset/items/$DS?show-reference-ids" --save scratch/meta/dataset_item_refids.json
$F get "https://data.medicaid.gov/api/1/metastore/schemas/data-dictionary/items/2e1dbc07-71ac-4672-87ba-9f81acee1865" --save scratch/meta/data_dictionary.json
$F get "https://data.medicaid.gov/api/1/search?fulltext=federal%20upper%20limits&page-size=20" --save scratch/meta/search_ful.json
$F get "https://www.medicaid.gov/medicaid/prescription-drugs/pharmacy-pricing" --save scratch/pages/pharmacy_pricing.html --cap 3000000
$F get "https://data.medicaid.gov/about/api" --save scratch/pages/about_api.html --cap 3000000
$F get "https://www.medicaid.gov/medicaid/prescription-drugs/federal-upper-limit" --save scratch/pages/federal_upper_limit.html --cap 3000000
$F get "https://data.medicaid.gov/api/1" --save scratch/meta/openapi_api1.json --cap 3000000
$F get "https://www.medicaid.gov/sites/default/files/2026-11/federal-upper-limit-11242026_0.json" --save scratch/meta/ful_listing_table.json --cap 3000000
$F head "https://download.medicaid.gov/data/aca-federal-upper-limits-11242026.csv"
$A scratch/api/a01_basic_limit5.json "basic" limit=5
for m in 3 4 5 6 7 8 10 11; do mapfile -t C < <(ym $m); $A scratch/api/a02_count_2026_$(printf %02d $m).json "count" results=false schema=false count=true "${C[@]}"; sleep 1; done
mapfile -t C4 < <(ym 4)
$A scratch/api/a03_page1.json "page 1" limit=25 offset=0 schema=false rowIds=true "${C4[@]}" "${S[@]}"
$A scratch/api/a03_page2.json "page 2" limit=25 offset=25 schema=false rowIds=true "${C4[@]}" "${S[@]}"
$A scratch/api/a03_page_terminal.json "terminal" limit=25 offset=19720 schema=false rowIds=true "${C4[@]}" "${S[@]}"
$A scratch/api/a03_page_beyond.json "beyond" limit=25 offset=19728 schema=false rowIds=true "${C4[@]}" "${S[@]}"
$A scratch/api/a03_page1_repeat.json "repeat" limit=25 offset=0 schema=false rowIds=true "${C4[@]}" "${S[@]}"
$A scratch/api/a04_filter_ndc_2026.json "ndc filter" schema=false rowIds=true "${Y[@]}" 'conditions[1][property]=ndc' 'conditions[1][value]=00002-3227-30' 'conditions[1][operator]=='
$A scratch/api/a05_nomatch.json "no match" schema=false "${Y[@]}" 'conditions[1][property]=ndc' 'conditions[1][value]=00000-0000-00' 'conditions[1][operator]=='
$A scratch/api/a06_invalid_property.json "invalid column" schema=false limit=5 'conditions[0][property]=not_a_column' 'conditions[0][value]=1' 'conditions[0][operator]=='
$A scratch/api/a07_invalid_limit.json "invalid limit" schema=false limit=0 "${Y[@]}"
$A scratch/api/a08_nohyphen_ndc.json "unhyphenated ndc" schema=false "${Y[@]}" 'conditions[1][property]=ndc' 'conditions[1][value]=00002322730' 'conditions[1][operator]=='
for m in 3 4 5 6 7; do mapfile -t C < <(ym $m); $A scratch/raw/ful_api_download_2026_$(printf %02d $m).csv "month export" --download --file --cap 12582912 format=csv "${C[@]}" "${S[@]}"; sleep 2; done
$F get "https://download.medicaid.gov/data/aca-federal-upper-limits-11242026.csv" --save scratch/raw/catalog_distribution_probe.csv --cap 1048576
$F get "https://data.medicaid.gov/api/1/metastore/schemas/dataset/items/d07eb137-19f1-58ae-a55e-a10e5970c68e" --save scratch/meta/dataset_item_d07eb137.json
$F get "https://www.usa.gov/government-works" --save scratch/pages/usa_gov_government_works.html --cap 2000000
$A scratch/raw/ful_api_download_2026_04.csv "repeat export" --download --file --cap 12582912 format=csv "${C4[@]}" "${S[@]}"
$F get "https://www.usa.gov/government-copyright" --save scratch/pages/usa_gov_government_copyright.html --cap 2000000
$F get "https://www.medicaid.gov/medicaid-chip-program-information/by-topics/prescription-drugs/true-up/xxxxxdraft-true-up-methodology.pdf" --save scratch/pages/ful_methodology_guide.pdf --cap 5242880
$F budget
