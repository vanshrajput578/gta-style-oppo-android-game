# Store listing: Monsoon Mile

Copy only the text inside each grey box. Byte lengths are UTF-8, measured with `wc -c`, without a trailing line break.
All boxes use plain ASCII text, so 1 character = 1 byte.

| Field | OPPO limit | Measured |
|---|---|---|
| App Name | less than 20 bytes | 12 bytes |
| Short Intro (one-sentence introduction) | at most 100 bytes | 95 bytes |
| Full Description (about the software) | 50 to 10,000 bytes | 2,218 bytes |
| Version Description | 30 to 10,000 bytes | 285 bytes |

Limits: OPPO wiki documents [3](https://developers.oppomobile.com/wiki/doc/index#id=3) and [15](https://developers.oppomobile.com/wiki/doc/index#id=15).

## App Name

```text
Monsoon Mile
```

## Short Intro

```text
Drive, walk and help a rainy port city. An offline story game with 10 missions and 5 side jobs.
```

## Full Description

```text
The rain is late. The water is not.

Kabir Rane comes home to Varsha Bay after six years away. His sister Tara runs a small garage in Lantern Market. The street keeps flooding, notices to vacate are arriving, and somebody seems to know the answers before the questions are asked. Find out who is behind the water.

Monsoon Mile is an original open-world city drama set in a fictional port city. Play the story, take a shift, or simply drive through the rain.

STORY
- 10 story missions, from the bus station to the tide gate
- Drive an ambulance on a stormy night, follow a car without being noticed, win a race and bring a neighbourhood to safety by bus
- If a mission fails, you can try it again

FIVE SIDE JOBS WITH HIGH SCORES
- Taxi shift: pick up passengers and beat the clock
- Courier run: collect parcels and deliver them across the city
- Rescue shift: bring patients to City Hospital
- Bus shift: carry passengers across the city in a full-size bus
- Marine Arc Sprint: a street race against three rivals
Your best score for each job is saved on your device.

A CITY TO EXPLORE
- A market, glass towers, a seafront, docks and a lighthouse
- Travel by car or on foot
- Day turns to night, and the weather moves between clear, cloudy, rain and storm
- Talk to neighbours, each with a name and a job
- Find 20 paper lanterns hidden around the city
- Buy, repair, repaint and upgrade cars with money earned in the game

ACTIONS HAVE WITNESSES
Dangerous driving or trouble in the street can be reported to the police. Break their line of sight and leave the search area to get away.

YOUR WAY TO PLAY
- Portrait and landscape
- Settings for graphics, frame rate limit, button size, look speed, sound, music and vibration
- Progress is saved on your device

FULLY OFFLINE
No internet connection, account or login is needed. There are no ads and no purchases. All money in the game is play money that cannot be bought or cashed out. The game does not collect personal data. Its only permission is vibration, which you can switch off in Settings.

For players aged 12 and over. The game contains mild, bloodless action, and the player can take other vehicles. Varsha Bay, its people and its companies are fictional.
```

## Version Description

Version 1.0.0 (version code 1)

```text
First release of Monsoon Mile.
- 10 story missions set in the fictional city of Varsha Bay
- 5 side jobs with high scores: taxi, courier, rescue, bus and street race
- Free roam by car and on foot, with day, night and changing weather
- Fully offline: no login, no ads and no purchases
```

## Category and Age Rating

| Field | Choice |
|---|---|
| Type | Game |
| Category | Action or Adventure. If neither is offered, use Simulation. **Unconfirmed:** OPPO does not publish its list of game categories, so pick the closest name in the form. Do not pick a children's or casual category. |
| Content rating | **12+** |
| Language | English (OPPO's default language) |

Why 12+: OPPO's [rating guide](https://developers.oppomobile.com/wiki/doc/index#id=17) allows mild or infrequent violence without detail at 12+.
The game has short fist fights, a stun pistol, police chases, and people who fall over when struck by a vehicle. It shows no blood or injuries.
It has no sexual content, gambling or purchases.
The final decision belongs to OPPO. If the reviewer asks for 16+ because of the vehicle collisions or car theft, accept it, and check that the age stated in the game and privacy policy still makes sense.

## Keywords

OPPO's published form guide does not list a keywords field (**unconfirmed**). Use these only if the form shows one.

```text
open world, city, story, driving, offline, taxi, bus, ambulance, courier, racing, rain, adventure
```

## Review Notes

Paste into the test description or remarks field, if shown. (OPPO's API has an optional `test_desc` field; its name on the web form is **unconfirmed**.)

```text
GENERAL
- The game is fully offline. It has no login, so no test account is needed.
- No ads, no purchases, no web content, no extra download and no data collection.
- The only permission is VIBRATE. The game does not request INTERNET.
- Requires a 64-bit (arm64-v8a) device with Android 8.0 or later. Works in portrait and landscape.

FIRST START
1. Wait for loading to finish. A privacy screen appears. Tap "Accept and play".
2. Tap "Play". The first mission, "First Rain", starts at once.

CONTROLS
- On foot: left stick to move, drag on the right side to look around. Buttons on the right: strike, jump, run and get into a vehicle.
- In a vehicle: steer on the left. Accelerate, brake, handbrake, get out, horn and radio are on the right.
- When a text button appears near the bottom of the screen, tap it to use, talk or start.
- The pause button is at the top right. Tap the small round map to open the city map.

HOW TO REACH EACH FEATURE
- Story: finish "First Rain" (get into the red hatchback, drive to Rane Motors, get out and meet Tara). Then follow the amber "Next" marker, stop beside it and tap "Start". Missions unlock in order.
- Free roam at once: tap Pause, "Give up mission", then "Back to the city".
- Map and route: open the city map and tap a road to set a waypoint. Job locations are the coloured circles.
- Side jobs: no mission may be active. Stop inside the coloured marker and tap the text button.
  Bus shift: Bus Station
  Taxi shift: Clock Tower
  Courier run: The Bay Ledger
  Rescue shift: City Hospital
  Street race (Marine Arc Sprint): Palm pump
- End a job: tap Pause, then "End shift". The result screen shows the score.
- High scores: main menu or pause menu.
- Garage (repair, repaint, upgrade, change car): Rane Motors, while no mission is active.
- Talk to people: walk close to someone outside a mission and tap "Talk to".
- Day, night and weather change by themselves during free roam. One game day lasts 24 real minutes.
- Police response: in free roam, drive dangerously or strike someone near witnesses.
- Privacy policy and credits: main menu. The policy is also in Settings.

EXIT
- The Back button pauses the game. To leave, choose "Save and quit to menu", press Back in the main menu and tap "Quit game".
- The game pauses, saves and turns off sound when it goes to the background.

CONTENT
- Mild action only: fist fights, a stun pistol, vehicle collisions, and taking other people's vehicles (which the police respond to). No blood or injuries are shown.
- The city, people and companies are fictional.
```

## File details

| Item | Value |
|---|---|
| Package name | `com.vanshstudio.monsoonmile` |
| Version | 1.0.0 (code 1) |
| Android | 8.0 (API 26) or later, arm64-v8a |
| Permission | `android.permission.VIBRATE` only |
| APK size | See final summary |
| APK SHA-256 | See final summary |
