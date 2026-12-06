# Preset "none" does not leave prog mode on heaters exposing both activity and prog; write_not_completed raised for commands that complete

jcbertrand :

**Environment**
- Integration version: 2026.11.6 (HACS)
- Home Assistant: 2026.11.3
- Bridge: CozyBox (Sauter)
- Heaters: Sauter Malao Auto, Ipala (expose activity + prog + prog override capabilities), Asama/Alutu towel heaters

**Issue 1 – preset "none" cannot leave prog/override**

Steps:
1. Heater in preset "prog" (or "override").
2. Call climate.set_preset_mode with preset_mode: none.

Expected: the heater leaves programming and goes back to manual.
Actual: nothing changes, the heater stays in "prog".

Workaround found: calling preset_mode: basic does switch the heater to manual, and the entity then reports preset "none" (never "basic").

Cause, as far as I can read the code (climate.py):
- In _write_preset, PRESET_NONE only resets activity/eco/boost; it never writes progCapabilityId = 0. Only PRESET_BASIC does.
- When PRESET_NONE is in preset_modes, the update logic never reports PRESET_BASIC (prog = 0 is shown as "none"), so "basic" is listed but can never be displayed.

Suggestion: when the device has a prog capability, make PRESET_NONE also write progCapabilityId = 0 (and progOverride = 0), and drop PRESET_BASIC from preset_modes when PRESET_NONE is present.

**Issue 2 – write_not_completed raised for commands that do complete**

Many calls raise "Cozytouch did not carry out the command", yet the change is applied a few seconds later (seen for set_temperature, activity, prog, basic, hvac off). Over a test of 27 commands on 3 heaters, about half of the 19 errors were on commands that were actually applied.

_await_execution gives up after about 6 polls (≈6 s). The cloud often completes later. 

Suggestion: wait longer, or treat "not completed in time" as pending (warning + refresh) rather than an error.

Side effect: in _write_preset, an exception on the first capability write aborts the following writes, so a multi-capability preset change can be left half-applied.

Thanks for the integration!

---

mathieuletyrant :

Hello @jcbertrand 

Can you please send me the diagnostic file? I will prepare a beta version with the fixes. 

---

mathieuletyrant :

<img width="613" height="675" alt="Screenshot 2026-12-02 at 14 34 26" src="https://github.com/user-attachments/assets/e96a3676-6c62-4adb-b3ae-931ef488f914" />

Can you install this version and tell me if it's works for you? 🙏 

---

jcbertrand :

Here is the diagnostic file. I'll install the beta and report back after testing the preset changes (prog → none, activity → none) and the "did not carry out the command" errors.

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json](https://github.com/user-attachments/files/35748551/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json)

---

mathieuletyrant :

Thanks! The dump confirms the preset bug, fixed in the beta. If "did not carry out the command" still shows up, please send a new diagnostics file right after, without restarting HA.

---

jcbertrand :

Tested 2026.12.0b237 on the "0 Chambre" heater (ROOM_3, deviceId 28488922). New diagnostics attached, taken right after the tests without restarting.

Preset none → activity, activity → none, none → prog, prog → none: the change is applied, but "did not carry out the command" is still shown, and the entity only updates after refreshing the page.
prog → activity: error shown, nothing changes.
prog → override and none → override: no error, nothing changes.

All 12 entries in writeRefusals are the same: capability 159 (override_remain_time_z1), value "0", HTTP 403. It looks like the preset write also resets the remaining override time, which the cloud treats as read-only; the 403 then raises the error although the other writes went through. Writing 157 (override_setpoint_activation) to 0 alone may be enough to end an override.

Also, this room still reports 157 = 1 (override active) while preset is none, which may be why override/activity from prog does nothing.

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json](https://github.com/user-attachments/files/35751929/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json)

---

mathieuletyrant :

Sorry for the back and forth, I don't have this hardware at home, so your tests are the only way to check. New beta `2026.12.1b237`: the error came from the override's remaining time, which the cloud refuses to write. It's no longer written, and `activity` now leaves the program too. Override from prog: does it work in the Sauter app without changing the setpoint?

---

jcbertrand :

Tested 2026.12.1b237 on "0 Chambre" (ROOM_3). Everything works now, no error message:

none → activity: ✅
activity → none: ✅
none → prog: ✅
prog → none: ✅
prog → activity: ✅
activity → prog: ✅
prog → override: looks applied, no error, but goes back to prog a bit later.

About override in the Cozytouch (Sauter) app: in PROG mode, changing the temperature starts an override. If you do nothing else, the remaining time stays at 00:00 and the override soon disappears. Tapping the 00:00 timer lets you choose a duration from 0 to 24 h; the override then stays displayed with a countdown and a "stop override" option.

So an override needs both a setpoint and a duration. Selecting the "override" preset from Home Assistant sets neither, which is probably why it falls back to prog. Maybe the override preset should only be shown while an override is running, and a duration could be exposed as a number entity (or service field), like the app does.

Screenshots from the Cozytouch app: first, override started by changing the temperature only (remaining time 00:00, it disappears shortly after); second, after choosing a 3 h duration on the timer (countdown shown, "stop override" available).

Thanks a lot for the quick fixes!

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json](https://github.com/user-attachments/files/35755935/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json)
<img width="1280" height="2772" alt="Screenshot_2026-12-02-18-15-34-657_fr sauter cozytouch" src="https://github.com/user-attachments/assets/467eb08f-7bb8-4175-9661-a910ec2b73dc" />
<img width="1280" height="2772" alt="Screenshot_2026-12-02-17-54-40-537_fr sauter cozytouch" src="https://github.com/user-attachments/assets/2f8c7503-8251-4293-b8c1-fcc987bb73df" />

---

mathieuletyrant :

Great, thanks for testing! For the override: each room already has an "Override Total Time Z1" select (1–24 h). Pick a duration there, then change the temperature while in prog: that's what the app does, and it should hold. Can you confirm?

---

mathieuletyrant :

Also, available on Discord (I just created it) if you want to talk: https://discord.gg/DyVCfaaT9w

---

jcbertrand :

Thanks! Test results on one room (Atlantic/Sauter "Room", via CozyBox):

From HA (radiator in prog, "Override Total Time Z1" set to 02:00, then setpoint changed to 18.5 °C):

HA and the app both show 18.5 °C, but no override is started: "Override Active" off, "Override Remaining Time Z1" 0 min, no override shown in the app.
The schedule is unchanged (current slot: Absence 16 °C).

From the Cozytouch app (same radiator, still in prog, pressed +):

"Override Active" on, "Override Remaining Time Z1" 360 min, the state shows "Dérogation".

The attached diagnostics (taken during the app override, device ROOM_4) show what the app writes, in this order, within ~15 s:

cap 157 override_setpoint_activation = 1
cap 40 target_temperature = 18.5
cap 158 override_total_time_z1 = 360 (the app's own duration, replacing my 120)

Then cap 159 counts down (356 at download time). From HA only cap 40 was written, so I guess the integration should also write 157 = 1 (and 158) when the setpoint is changed while in prog. Happy to test a new beta.

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json](https://github.com/user-attachments/files/35769665/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.json)

---

mathieuletyrant :

Thanks, very useful! Did you change the setpoint on the thermostat card or on the "Target temperature" number entity? The number only writes 40; the thermostat card should write 158 and 157 too. Could you try once from the thermostat card?

---

jcbertrand :

I used the "Target temperature" number last time, sorry. Tested again from the thermostat card (room "1 Salle de bain", device ROOM_5, in prog, "Override Total Time Z1" = 02:00):

21:47: 17 → 19 °C. The setpoint is applied (HA and app), but no override: "Override Active" stays off, remaining time 0 min.
21:50: 19 → 21.5 °C. "Override Active" turns on at 21:50:27, then back off at 21:50:42. Remaining time stays at 0 min, and the app shows PROG with the new setpoint but no override (no hand icon, no timer). The schedule temperatures are unchanged.

From the attached diagnostics (taken right after):

cap 157 last modified at 21:50:33, value 0 (so it was set, then reset a few seconds later);
cap 158 last modified on Nov 10, so either it isn't written or it is written with the same value (120);
for comparison, the app wrote 157 = 1, then 40, then 158 within ~15 s, and its override stuck.

Side note: at 21:54:33 there is a write refusal for cap 40 (19.0, "execution ended in state 4"), but the value was applied at 21:54:50. Same kind of false negative as before, just after leaving prog mode.

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD (1).json](https://github.com/user-attachments/files/35836785/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.1.json)

---

mathieuletyrant :

Thanks, the dump showed it: we wrote the duration before the override, the app writes it after. New beta `2026.12.2b237` uses the app's order, from both the thermostat card and the "Target temperature" number. Could you try once more?

---

jcbertrand :

Thanks! Tested 2026.12.2b237 on ROOM_5 ("1 Salle de bain", in prog), setpoint changed from the thermostat card. The new "writes" log in the attached diagnostics shows:

18:25:24 cap 157 = 1 → not landed, "network error: TimeoutError"
(157 last modified 18:26:09, value 0, so the override seems to have been cancelled)
18:26:53 cap 40 = 22.0 → landed, ~90 s later
cap 158 was never written

Result: 22 °C applied in PROG, but no override (remaining time 0, no hand/timer in the app). So the order is now right, but after the 157 timeout the sequence goes on too late and skips 158. Maybe retry 157 on timeout, and keep the three writes close together as the app does (~15 s)?

[config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD (1).json](https://github.com/user-attachments/files/35884130/config_entry-cozytouch-01M76GYP52NT3F905WGX2MZ5YD.1.json)

---

mathieuletyrant :

Just released 2026.12.3b237.

I went through the official app's code and aligned the integration with how it does things. When you change the setpoint while the room is on its programme:

1. it turns the override on (157),
2. writes the new setpoint,
3. writes the override duration (158).

Each step is tried twice before giving up, and a write now gets up to 2 minutes to be confirmed, same as the app (it was 15 s before, which is likely why your 157 timed out).

Could you give it a try and tell me if the override holds this time? Thanks!

---

mathieuletyrant :

@jcbertrand did you try the last release ?

---

jcbertrand :

Thanks, 2026.12.3b237 works! Tested on room 28488919 (PROG), Dec 5 and 6.

Overrides started from HA (setpoint change while in PROG):
- 157 = 1, 40, then 158: each write is Done in 2–3 s, no more timeouts.
- 4 out of 5 held (Dec 5 02:22, Dec 6 13:35, 13:44, 13:49), without touching the duration. Today none ended on its own; I stopped each one from the app.
- Only the very first try (Dec 5 01:35) failed: 157 went back to 0 ~5 s after the last write. The official app showed the same behaviour that evening (the override dropped after a few seconds, it took me 3–4 tries), so it looks like an occasional box/cloud glitch rather than the integration.

Also working:
- Setpoint change during an active override: only 40 is written, the setpoint is applied and the countdown restarts (03:00).
- Duration change during an override: only 158 is written, the app shows the new duration.
- Overrides started from the app are read correctly (override in progress, preset).
- Leaving PROG from HA: 100506 = 0, 184 = 0, 157 = 0, then 40. All Done.

Minor: the remaining-time sensor (159) lags behind the app's countdown, and after the override ends it keeps its last value (e.g. 176 min) instead of going to 0.

Debug log attached.

[home-assistant_cozytouch_2026-12-06T13-00-26.118Z.log](https://github.com/user-attachments/files/35938778/home-assistant_cozytouch_2026-12-06T13-00-26.118Z.log)
[home-assistant_cozytouch_2026-12-05T01-29-11.221Z.log](https://github.com/user-attachments/files/35938779/home-assistant_cozytouch_2026-12-05T01-29-11.221Z.log)
