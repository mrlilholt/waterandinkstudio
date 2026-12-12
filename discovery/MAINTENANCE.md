# Discovery maintenance

Owner: Codex for implementation and verification; Addison for inventory decisions, artistic corrections, permissions and account access. Budget: no additional operating costs.

The existing Drive `artwork_catalog.csv` (identity stored only in the authenticated owner runtime) is the editable authority. The JSON representation and public index are generated projections. Never edit their artwork records independently. Preserve the CSV's original columns and historical rows. Source aliases and removed sources remain recorded privately and never create additional artwork records. Permanent artwork IDs can differ from current Drive photo IDs.

For each source upload, metadata correction or sale, the existing upload runtime downloads the latest CSV, merges by Drive ID with revision protection, preserves manual overrides and sticky sold state, then runs:

```
python3 tools/catalog.py /path/to/artwork_catalog.csv --output discovery --machine-output /private/path/artwork_catalog.generated.json
python3 tools/generate_pages.py --index discovery/index.json --root .
python3 tools/generate_concepts.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -p 'test_*.py'
```

Upload the generated machine representation to Marketing HQ and update the existing website repository through its current publishing path. Verify the public `sourceDigest` matches the canonical CSV hash and the new artwork appears exactly once. Do not put the complete catalog, processing state or customer records into the public repository. Publish only optimized derivatives, preserving raw photographs unchanged.

`tools/upload_discovery.py` is an adapter library, not a scheduler or an authenticated Drive client. The existing runtime must supply its current authenticated stage callbacks and atomically persist returned state. Callback receipts require verified readback, not just a successful request. No adapter grants permission to purchase. Unknown inventory stays `needs_review`; sold is sticky. Successful old mockup/book/social receipts remain authoritative and must never be replayed on a metadata backfill.

Visual analysis requires the existing runtime's original-image viewing capability. No paid model API is configured. If unattended vision is unavailable, keep tagging pending and retry in the next existing capable session, preserving safe existing operations. Do not silently substitute filename guesses for visual analysis. This limitation means full unattended end-to-end operation is not yet verified.

Daily artwork is deterministic by date in America/New_York, sorted by permanent ID. It falls back safely when the reviewed pool is empty. The date changes on the next page load; no scheduler is needed. Check timezone and nonempty pool each release and monthly.

Audio defaults silent and absent. Only enable `audio.json` after receiving the artist-owned source, hashing/preserving it and reviewing derivative rights, levels and loop seams. No autoplay. Wallpaper downloads remain held pending selected derivatives and personal-use terms. Collector photographs need recorded explicit consent and a removal path. Factual journal/material pages require artist review for additions about personal experience or owned equipment.

Weekly, use the existing Growth Lab to review aggregate controlled-topic search events, no-match ratio, related clicks, filters and artwork views. No raw query text is sent by these events. Conversion data requires existing verified sales attribution; a click is not a sale. Check unavailable analytics as missing, not zero. Monthly, check links, source hash consistency, inventory holds, access, restored backups and stale permissions. No duplicate automation.

On failure, retain the last good public index, log stage-specific retries in the existing state namespace and alert only meaningful exceptions. Inventory conflicts need urgent review; nonurgent tags join the single review packet. Roll back code with a forward Git revert and normal Git CD. Never restore old availability over a newer sale. Existing private source/code snapshots have round-trip/hash evidence.

Generated bilingual detail pages use stable ID-derived paths. Preserve the existing ten curated pages. Regenerate details after metadata or availability changes; stale generator-owned pages become a safe review stub. Drive file creation dates describe archive additions, never artwork creation years. Platform references remain in the private machine representation.

The existing agent may use `tools/discovery_runtime.py` to reserve stages before provider effects and persist verified readback receipts. It creates no scheduler or service. An uncertain in-progress stage requires provider inspection before retry; all 19 stages and a duplicate-free rerun are required for completion. The smaller adapter records `discovery_complete` separately and cannot declare the full pipeline complete. Existing activation gates remain in force. Bulk Drive description updates must wait for the content-hash guard because description writes change Drive modified time.

Ippuku and the generated vocabulary page share `discovery/concepts.json`, with reviewed definitions, source links and separate looking prompts. It is editorial content, not another artwork catalog. Daily concepts use the same date/timezone rule. An empty reviewed artwork pool never promotes an unreviewed record; the static Quiet Gardener fallback remains available without JavaScript or when catalog loading fails. Check these fallbacks each release.

Public photo preparation is part of the existing search-index stage: `python3 tools/prepare_photo.py --source /private/original.jpg --record /private/canonical-record.json --root .`. It verifies the original hash and publication policy, uses a stable permanent-ID filename, fits the full composition within900px without upscaling, preserves RGB color profile and removes EXIF. Nonstandard color/transparency sources require reviewed conversion, never silent alteration. HEIC/TIFF support depends on existing local decoders; a missing decoder queues a retry, not another paid service. Recheck original hash and public EXIF before publishing.

For approved editorial review copies only, `python3 tools/jpeg_privacy.py /private/source.jpg /private/location-free-copy.jpg` removes EXIF/XMP,IPTC and comments without JPEG re-encoding, verifies identical decoded pixels and refuses nonstandard orientation or overwriting another file. This does not authorize any upload, original modification, rights agreement or full-resolution release. Retain private source hashes and the derivative receipt.

All15 requested Japanese concepts have controlled Japanese/romanized spellings in the synonym dictionary. Normalization is not artwork attribution: an unsupported concept must produce labeled related/curated discovery rather than assigning philosophy to every painting. Only the three separately sourced contextual glossary entries are in the daily word pool.

When a filename conflicts with an artist-confirmed correction, preserve the raw name and use a verified non-null manual override. Runtime initialization accepts that explicit validated override; a null dimension hold never qualifies as approval. Remove only the affected legacy hold after artist evidence is recorded. Safe metadata previews may keep dimensions/medium unknown with no purchase or inferred physical orientation.

Public IDs are stable one-way SHA256-derived aliases of private canonical artwork IDs. Public JSON/links exclude Drive file/folder IDs and private catalog links. The private machine representation includes publicId for owner analytics reconciliation. Earlier raw-ID gallery links resolve locally through a one-way hash, with no source map published. Existing named painting URLs and private canonical/platform identities remain unchanged. Never commit private catalog addresses or source IDs into example fixtures.

Approved wallpapers and collector photographs use `tools/generate_approved_assets.py --ledger /private/content-approval-ledger.json --catalog /private/artwork_catalog.generated.json --root .`. Addison owns image selection, personal-use terms and permission decisions; the existing content/upload maintainer regenerates after each approval or withdrawal. The ledger and evidence stay outside the public repository. The generator requires private approval evidence, exact derivative hashes and recorded photographer/collector website consent. Pending images must never enter the public folder. Empty manifests preserve the static page. No assets are currently released.

For withdrawal, remove the manifest entry and public image file, regenerate, test and publish through normal Git CD. Verify the current website no longer displays or serves it. Prior immutable deploys, repository history and third-party copies can retain content; do not promise complete Internet removal. Escalate a request concerning those copies to the owner. Review permission records monthly in the existing maintenance task, with no new scheduler.


## Artist identity and recovered archive photographs

Edit `discovery/artist.json` for artist attribution, then run `python3 tools/generate_identity.py`. Public display attribution is Addison Lilholt | Kinoko Mori | 森キノコ. Structured Person data retains the legal name and separate alternate names. Preserve historical book credits and signatures within artwork images. Regenerate pages after catalog changes; do not hand-edit generated descriptions.

Archive working titles remain labeled in cards and details. Book captions are reference evidence, not verification of physical dimensions, chemical medium, inventory or artwork creation dates. Recovered photographs carry a source note. Unknown inventory never produces checkout. Aliases support discovery without duplicating a work.

Historical recovery is a metadata/gallery operation. Before adding recovered files to a watched folder, record their actual uploaded Drive IDs and content hashes in the existing owner's historical-ignore ledger; preserve every existing provider receipt. No mockup, book or social stage may replay simply because an old artwork photograph was recovered. Never upload a staged catalog containing `pending-upload:` source IDs or publish its public index as the authoritative release.

For a CMYK book extract, the Python `prepare` API accepts `color_review` only when it binds the exact source SHA256, target `sRGB`, source-document ICC profile path and its SHA256. The profile must come from that preserved source document's OutputIntent. Keep PDF, embedded image, profile and conversion receipts privately. The default command line refuses CMYK without this review. RGB historical photographs can replace lower-resolution book extracts only after composition matching and actual image review; preserve both sources and their hashes. Public copies show the full composition, fit within 900px, remove EXIF and retain the appropriate color profile.

Future editorial drafts use `python3 tools/editorial_templates.py signature` (or `bio`, `press`, `book-credit`). For a caption use `caption --artwork wi-…` with a current public artwork ID. These templates read central attribution each run, preserve working-title/source notes, and make no stock/medium/intent claims. They output drafts only; normal review and publishing permissions still apply. Historical book credits remain unchanged.

Generate private Etsy review drafts with `python3 tools/generate_editorial_drafts.py --catalog /private/artwork_catalog.generated.json --output /private/ETSY_METADATA_DRAFTS.json`. The tool rejects output inside the public repository, uses current public eligibility and exact central attribution, limits tags to13 entries of20 characters, and never calls Etsy or creates listing fees. Unknown medium, dimensions and stock remain unknown. Update the existing shared draft file in place after revision/readback checks.

Public navigation comes from discovery/navigation.json. Run python3 tools/generate_site_chrome.py after editing its links. It updates each public HTML page and excludes private/noindex/setup/technical pages; individual artwork pages remain accessible through Works. Catalog page generation also calls it, so future detail pages retain the full menu.

The hero uses a curated list of opaque public IDs in discovery/hero-selection.json. generate_site_chrome.py resolves only currently eligible original photographs from discovery/index.json into hero.json and bakes the first photo as a no-JavaScript/network-failure fallback. Removed/ineligible selections are omitted; no mockup, logo, external image or original-resolution file is accepted. Preserve the reviewed artwork's full composition. The browser loads one next photo at a time, changes only after decoding succeeds, supports pause/next, stops its timer in hidden tabs and disables autoplay for reduced motion. Review selections with the existing monthly maintenance; no extra scheduler, account or paid service.
