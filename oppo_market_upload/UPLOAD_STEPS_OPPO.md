# How to upload Monsoon Mile to OPPO App Market

Website: <https://developers.oppomobile.com>. Help email: `devservice@oppo.com`.
Numbers like [113] are OPPO help pages: `https://developers.oppomobile.com/wiki/doc/index#id=113`.
**Unconfirmed** means no official page was found that says so. Button names on the site may differ a little.
Checked on 26 December 2026.

---

## WARNING: BACK UP YOUR SIGNING KEY FIRST

Two files prove that you own this game:

- `release-keystore.jks` (the key)
- `keystore.properties` (its passwords)

Both live in the `android/` folder of the project.

**Do this before you upload anything:**

1. Copy the key and its passwords to **two safe places**, for example a password manager and an encrypted USB drive kept elsewhere.
2. Open both copies once to check that they work.
3. **Never share them.** Do not email them, post them, put them on GitHub or send them to a store. OPPO needs only the APK.

If you lose the key, players cannot update the game directly to a new version. Nobody can make the same key again. If somebody steals it, they can sign fake versions of your game.

---

## Part A: Before you start

1. **Ask OPPO two questions by email.** Do this first, because the answers can stop the whole upload. Send to `devservice@oppo.com`:

   > I am an individual developer from [your country]. Can I publish a game on App Market with an individual account?
   > My game is not on any other store. Is your signed "Letter of Commitment (Independent R&D)" enough as copyright proof, and does an individual need a seal on it?

   Why: OPPO's help pages disagree. Pages [98] and [56] show individual accounts, and [56] lists games for them. But FAQ [22] says App Market is "only opened to enterprise developers currently". The current answer is **unconfirmed**.

2. **Get the final APK** and note its size and SHA-256 (see final summary). Install it on a real phone and check that it starts, plays, pauses and closes.

3. **Prepare these files:**

   | File | Rule |
   |---|---|
   | APK | Signed release file. The maximum size is **unconfirmed**; the upload page will tell you |
   | Icon | 512 x 512 PNG, under 1 MB, same picture as the installed icon |
   | Screenshots | 3 to 5, portrait, exactly 1080 x 1920, JPG or PNG, no more than 1 MB each, all different, from the real game |
   | Text | `store_listing.md` |
   | Privacy page | `privacy-policy.html` |
   | Copyright proof | See Part E |

   Do not show another store's name or another phone brand in the icon, screenshots or text.

4. **Register the game with Google's Android developer verification.** This is separate from OPPO, and it matters even if you never use Google Play.
   - Since 30 September 2026, phones in **Brazil, Indonesia, Singapore and Thailand** check this for apps from OPPO App Market. An unregistered app cannot be installed there in the normal way. Google plans to expand this worldwide in 2027.
   - Open the [Android Developer Console](https://android.google.com/developerconsole), create a **Full distribution** account (US$25) and verify your identity.
   - Register the package name `com.vanshstudio.monsoonmile` with your key's SHA-256 **certificate fingerprint**. This is not the APK file's SHA-256. To see it, run the command below and type the password when asked:

     ```
     keytool -list -v -keystore release-keystore.jks
     ```

   - Google may ask you to upload an APK containing a small text it gives you, signed with your key. This proves ownership.
   - The free "limited" account is not suitable for a public store: it covers only up to 50 devices.
   - Details: [Google's guide](https://developer.android.com/developer-verification/guides) and [FAQ](https://developer.android.com/developer-verification/guides/faq).

## Part B: Developer account and identity check

5. Open <https://developers.oppomobile.com> and click **Register**.
6. Choose your country and enter your email or phone number. **Choose the country carefully**: page [98] says it cannot be changed after registration.
7. Enter the verification code, choose a strong password and read the agreements.
8. Choose the developer type:
   - **Individual**: enter your legal name, address and contact details exactly as on your ID. OPPO's documents mention an ID card, driving licence or passport as proof [22]. Its privacy notice also lists a bank card [145]. The exact list for your country is **unconfirmed**.
   - **Enterprise**: company name, business registration number or D-U-N-S number, and a picture of the registration certificate, under 1 MB [4].
9. Submit. The account check usually takes **1 to 3 working days** [98].

Only type your ID details on the real OPPO site. Check the address bar first.

## Part C: Create the game and upload the APK

10. Sign in and open **Management Center**.
11. Go to **Game management > Game > Add**. Choose Game, not App [113].
12. If asked, enter the name `Monsoon Mile` and the package name `com.vanshstudio.monsoonmile`, with no extra spaces.
13. The game now waits in a "pre-published" list. Click **Publish** to open the form.
14. Click **Upload** and choose the APK. No OBB file is needed.
15. Check that the site shows the right name, package name and version 1.0.0. **The name and package name cannot be changed later** [15].
16. If the site says the name already exists, it will ask for a subtitle. If it says the package name exists, stop and email OPPO.
17. Choose the category. See `store_listing.md`.
18. Choose the countries. Tick only places where you may legally publish. If you choose Indonesia, OPPO also expects Indonesian text [20]; the listing here is in English only. Mainland China has separate rules, and this package is not prepared for it.

## Part D: Text, icon, screenshots and privacy link

19. Click **Fill in the information** and choose English.
20. Copy the Short Intro, Full Description and Version Description from `store_listing.md`.
21. Upload the icon and 3 to 5 portrait screenshots. Landscape pictures are optional.
22. Click **Save**.
23. **Put the privacy page online yourself.** OPPO does not host it for you.
    1. Open `privacy-policy.html` in a text editor.
    2. Replace `[DEVELOPER MUST FILL IN: public support contact]` with a support contact made for the game. Do not use your personal email.
    3. Upload the file to any website you control that uses `https://`.
    4. Open the link on your phone without signing in, to check that everyone can read it.
24. Paste the link if the form has a privacy policy field. **Unconfirmed:** OPPO's guides do not mention this field. Keep the page online anyway, because OPPO may ask for a privacy policy [38]. The game also shows its policy inside the app, as rule IX.2 requires [16].

## Part E: Copyright proof

25. Upload **one** of these:
    - **Software copyright document** (registration certificate) from your country's copyright office. This is the clearest proof. The name on it should match your developer account.
    - **OPPO's Letter of Commitment (Independent R&D)**. Copy the template from [18], fill it in truthfully, sign and date it, and scan it. The template is written for a company and says it is "valid upon being sealed". Whether an individual may only sign it is **unconfirmed**, so use OPPO's answer from step 1.

    OPPO also accepts a Google Play Console screenshot, but only for an app already published there. This does not apply here.

26. **Tell the truth about what is original.** The story, city, vehicles and music were made for this game. The people use MakeHuman CC0 assets, and the game uses the open-source Godot Engine and open-licence fonts. You may use all of these commercially, but you did not create them. The in-game Credits list them.
    The letter is a legal promise that you own the content or have permission to use it. Read all of it before you sign. Never make or edit a fake certificate: OPPO can freeze the app for it [116].

## Part F: Content rating and submit

27. Choose **12+**. The reasons are in `store_listing.md`.
28. If there is a test or remarks field, paste the **Review Notes** from `store_listing.md`.
29. Check everything once more, then click **Submit**.

## Part G: Review time

30. Review normally takes **1 to 2 working days** [113]. Weekends and holidays can make it longer.
31. Check the result in **Game management > Game list > Monsoon Mile > view more**.
32. If there is no answer after **3 working days**, email `devservice@oppo.com` with the game name, package name and submission date.

## Part H: If the game is rejected

33. Do not panic and do not send the same version again unchanged. Open **view more**, read the exact reason and save a screenshot.
34. Fix what it says:

    | Reason | What to do |
    |---|---|
    | Copyright | Send a clearer or stronger document, or ask OPPO which one it accepts |
    | Icon or screenshots | Check the size, file size, duplicates and brand names |
    | Crash or black screen | Ask for the phone model, Android version and a video. Fix it and build a new APK |
    | "Template" or "similar app" | Explain that this is your own game and offer proof, such as project files and dated work pictures |
    | Privacy | Explain that the game is offline, collects nothing and shows its policy at first start |
    | Age rating | Choose the rating the reviewer asks for |

35. If you need a new APK, keep the **same package name and the same signing key**. Raise the version code (1 becomes 2) and use a new version name such as 1.0.1. The rule for reusing a code after a first rejection is **unconfirmed**; a higher code is the safe choice.
36. Submit again. If you think the decision is wrong, email `devservice@oppo.com` politely with the screenshot and your explanation.
37. If one country rejects the game and another accepts it, fix the problem and use **Version Upgrade** for the rejected country [21].

## After it is published

- Every update needs a higher version code and the same signing key.
- To change the app name, category, countries or language, use **Version Upgrade** with a new APK [20]. The store pictures, text and rating can be changed with **Update Information**. Note that [15] says the name is fixed after upload, so do not plan to change it.
- Check once more that both backups of `release-keystore.jks` and its passwords still open.
