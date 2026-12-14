# ScamNet Android app

Checks every real SMS that arrives on your phone and warns you if it looks like a scam.

## What it does

- **Automatic SMS protection:** every incoming SMS is sent to the ScamNet backend, scored and shown live on the web dashboard. Risky messages trigger a warning notification with **Call 1930** and **I've been scammed** buttons.
- **Works offline:** if the server can't be reached, a smaller set of rules runs on the phone so warnings still appear.
- **Scan my last 10 SMS:** checks messages already in your inbox.
- **Check a message:** paste a WhatsApp message or link to check it.
- **I've been scammed:** one-tap 1930 call and a link to the Golden Hour Rescue page on the web app.
- **Privacy:** OTP-like codes and long numbers are masked before anything is saved.

No extra libraries; it only uses Android's built-in APIs (minimum Android 7.0).

## Build and install

1. Install [Android Studio](https://developer.android.com/studio).
2. **File → Open** and choose this `android` folder. Wait for Gradle sync to finish (first time downloads Gradle 8.7 and the Android plugin).
3. On your phone: **Settings → About phone →** tap **Build number** 7 times, then turn on **Developer options → USB debugging**.
4. Connect the phone by USB and press **Run ▶**. The app installs and opens.
5. Allow **SMS** and **Notifications** when asked.

## Connect to the backend

1. On your laptop, start the backend so other devices can reach it:
   ```bash
   cd backend
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. Find your laptop's Wi-Fi IP address: `ipconfig` (Windows) or `ifconfig` / `ip a` (Mac/Linux), e.g. `192.168.1.5`.
3. Put the phone on the **same Wi-Fi** (or connect the laptop to the phone's hotspot).
4. In the app, enter `http://192.168.1.5:8000` and tap **Save and test**. It should say *Connected*.
5. Open `http://localhost:8000` on the laptop → **Live phone feed**. Send your phone a test SMS from another phone, and it appears within a few seconds.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Server not reachable" | Same Wi-Fi? Backend started with `--host 0.0.0.0`? Allow Python through the Windows firewall (private networks). |
| SMS permission is greyed out | Settings → Apps → ScamNet → ⋮ → **Allow restricted settings**, then grant SMS. Installing from Android Studio usually avoids this. |
| No warning notification | Allow notifications for ScamNet; only MEDIUM and HIGH risk messages trigger one. |
| Gradle sync fails | In Android Studio use **File → Settings → Build → Gradle → Gradle JDK: 17 (jbr-17)** and sync again. |

## Files

| File | Purpose |
|---|---|
| `SmsReceiver.kt` | Receives every new SMS and checks it in the background |
| `ScamNetApi.kt` | Calls the backend (`/api/events`), stores the server address |
| `OfflineRules.kt` | On-device fallback rules |
| `Notifier.kt` | Warning notification with Call 1930 / I've been scammed |
| `History.kt` | Last 30 checks, codes masked |
| `MainActivity.kt` | The app screen |

> The Play Store restricts SMS permissions, so this build is for sideloading and demos. A Play Store version would use notification access instead.
