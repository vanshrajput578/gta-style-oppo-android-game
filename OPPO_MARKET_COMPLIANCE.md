# OPPO App Market compliance — Monsoon Mile

Checked on 2026-12-26 against OPPO's own pages on `developers.oppomobile.com` (wiki document ids in brackets) and `developer.android.com`.
"Unconfirmed" means no official page stating it was found; those items are not guessed at.

## 1. What OPPO requires, and what this game does

| Topic | Official rule | Source | This game |
|---|---|---|---|
| Package format | APK (or APK + OBB); up to 5 APKs per version | [113], [149] | One signed `.apk`, no OBB, no AAB |
| APK size limit | **Unconfirmed**: no number is published in the wiki | – | Kept small enough that no OBB is needed; the upload form is the final word |
| App name | Under 20 bytes; no `#*&`; no "OPPO", "official" or phone brands; not a generic term; same as the installed name | [15], [16 II.1] | `Monsoon Mile` (12 bytes) |
| Package name | Must not contain "OPPO"; `.nearme.gamecenter` is **only** for jointly operated games | [16 II.5] | `com.vanshstudio.monsoonmile` |
| Icon | 512×512 PNG, under 1 MB, same as the launcher icon, one icon on the home screen | [3], [16 II.2] | Launcher icon and store icon come from one render |
| Screenshots | 3–5, **1080×1920 portrait**, JPG/PNG, max 1 MB each, no duplicates, no store or phone branding | [3], [113], [16 II.4] | 5 portrait shots captured from the running game; landscape set is extra |
| Landscape screenshots | Optional; 3–5 or none | [149] | Provided |
| One-line intro | Max 100 bytes | [3] | Checked by script |
| Full description | 50–10,000 bytes | [3] | Checked by script |
| Version description | 30–10,000 bytes | [3] | Checked by script |
| Copyright proof | "Software copyright certification documents", or a Play Console screenshot | [113 step 8], [12] | See section 3: **you must supply this** |
| Content rating | 3+/7+/12+/16+/18+ | [17] | 12+ recommended: mild, infrequent, bloodless violence, no realistic weapons |
| Review time | 1–2 working days, appeal after 3 | [113] | – |

## 2. Common rejection reasons and how they are handled

| Rule | Text (short) | Handling |
|---|---|---|
| V.1.7 | Not "designed simply by packaging a web page" | **Native engine (Godot 4.8, Vulkan)**, no WebView shell |
| III.1.3–1.5 | Must start, not crash; no black, flickering or clipped screens | Lifecycle handling and automated smoke tests |
| III.2.1–2.2 | Normal exit and working Back button | Back pauses, then asks before exit |
| III.2.3 | Pause when in background | Gameplay and audio stop in `onPause` |
| III.1.6 | Must be usable without a network | Fully offline, no INTERNET permission |
| V.1.3 | Content must be complete, not a demo | Full story, side jobs and free roam |
| V.1.5 | No need to visit other sites for content | Privacy policy is readable inside the app |
| IX.2 | In-app data disclosure with an affirmative action | First-run privacy screen with an Accept button; no data is collected |
| VIII, V.2 | Payments and ads | None |
| Cutouts [85] | Keep controls out of cutout areas | HUD uses the real safe-area insets |
| Foldables [126] | Layout must work in both orientations | Landscape and portrait are both playable |

## 3. Things only you can do

1. **Copyright proof.** OPPO's form asks for a software copyright document or a Google Play screenshot. As this game is not on Google Play, use a copyright registration, or OPPO's own "Letter of Commitment (Independent R&D)" template [18]. OPPO publishes the template but does not promise it is enough in every country, so ask `devservice@oppo.com` if the form refuses it.
2. **Developer account.** Individual accounts exist [98]; enterprise accounts need a business licence [3].
3. **Mainland China.** Publishing a game there needs extra local approvals. This package targets the overseas site (India, Indonesia and others).

## 4. Android platform decisions

| Topic | Finding | Decision |
|---|---|---|
| SDK levels | API 37 is the current stable platform (37.0–37.2). OPPO publishes no minimum target | `compileSdk 37`, `targetSdk 36`, `minSdk 26` |
| Build tools | AGP 9.5.3 supports up to API 37 and needs Gradle 9.6.0 | Same |
| Edge-to-edge | Opt-out is disabled for apps targeting 36 on Android 16+ | Immersive, safe-area aware HUD |
| Predictive Back | On by default at target 36; `onBackPressed` and `KEYCODE_BACK` are not dispatched | Uses `OnBackInvokedCallback`, legacy path below API 33 |
| Orientation | Ignored on ≥600dp screens from target 36, games exempt | Both orientations supported anyway |
| 16 KB pages | Needed for apps with native `.so` files | Verified on the final APK (`arm64-v8a`) |
| Background audio | Android 17 restricts it | Audio stops in background |

Sources: developer.android.com `about/versions/16/behavior-changes-16`, `about/versions/17/behavior-changes-17`, `guide/practices/page-sizes`, `build/releases/agp-9-5-0-release-notes`.

## 5. Asset ownership

- City, vehicles, props, vegetation, textures, logo, story, music and sound effects: made for this game by the scripts in `blender/` and `game/`.
- Human base mesh, clothes, hair and skins: MakeHuman system assets, released as **CC0**. Legal for commercial use, but not "original work". Listed in `CREDITS.md` so a copyright answer to OPPO stays truthful.
- Engine: Godot 4.8 (MIT). Fonts: SIL Open Font License. Notices are shown in the in-game Credits screen.

## 6. Architecture

```
blender/  Python scripts run by Blender 5.3.1 → textures, city, cars, people, plants
game/     Godot 4.8 project (GDScript, custom shaders), mobile Vulkan renderer
android/  Gradle project: Kotlin activity + Godot engine library + exported game data
```

| Layer | Design |
|---|---|
| World | "Varsha Bay", an original monsoon port city: old market, glass quarter, seafront, docks, hillside, lighthouse |
| Simulation | Fixed-step physics with interpolation, so 60, 90 and 120 Hz screens behave the same |
| Vehicles | Raycast suspension on rigid bodies; hatch, coupe, SUV, taxi, police, rickshaw, bus, truck |
| Citizens | Persistent people with a name, job, home, workplace and daily timetable |
| Law | Original "Heat" system with witnesses and search areas |
| Story | 10 missions plus repeatable jobs |
| Save | Local file only |

### Graphics keywords from the reference photos

| Keyword | Implementation |
|---|---|
| Procedural noise, noise displacement | Tileable noise textures and displaced rock and terrain |
| Procedural modeling, instancing | Script-built city; MultiMesh plants and props |
| Fractal branching, wind simulation | Recursive trees; vertex wind |
| Normal mapping, roughness map, PBR, weathering | Texture arrays with normal, roughness and AO; rust, stains, moss |
| Ambient occlusion, global illumination | Sky visibility and bounce light baked in Blender |
| Soft directional shadows | Cascaded filtered sun shadows |
| Subsurface scattering, Fresnel rim light | Leaf, cloth and skin back-light; rim term |
| Planar reflection, water refraction, caustics | Mirrored camera for sea and wet roads; depth-tinted water; caustics on the seabed |
| Volumetric fog and light | Analytic height fog with sun scattering; light shafts and lamp cones |
| Emissive bloom, ACES filmic tone mapping, color grading, depth of field | Post-processing chain |
