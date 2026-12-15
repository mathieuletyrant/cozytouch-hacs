# Device report: Atlantic Doris 2000W (model 1577) – set_schedule and setpoint writes fail, boost type cannot be chosen

Ririwin :

### What the device is

Atlantic Doris 2000W BLC BRI – connected electric towel rack with fan (1000 W frame + 1000 W fan heater), Wi-Fi, no bridge. Cozytouch modelId 1577, productId 53, firmware 1.3.4. It is the only device on the account. Related: #103 (Doris 1750W).

### What is missing or wrong

Good news first: 2026.10.1b1 recognises it as a towel rack and most entities read correctly – temperature, setpoint, prog mode, override duration, away mode, consumption. Two controls work well: the boost switch (104044) starts a 15 min boost on the device, and the house meter shows about 900 W more while it runs; the absence switch (152) puts the device in away mode at 7 °C within seconds.

Three problems:

1. cozytouch.set_schedule fails on this device.

```yaml
action: cozytouch.set_schedule
target:
  entity_id: climate.doris_2000w_blc_bri_chauffage
data:
  program: heating
  days: [weekdays]
  slots:
    - {time: "00:00", temperature: 16}
    - {time: "06:15", temperature: 20}
    - {time: "07:15", temperature: 16}
    - {time: "18:15", temperature: 20}
    - {time: "20:45", temperature: 16}
```

It raised "Cozytouch did not carry out the command" (write_not_completed) about 3 s after the call (2026-10-16 07:37:43Z → 07:37:46Z, first day written = Monday, capability 100320). Nothing visible changed on the device.

I then entered the same program in the Cozytouch app, which works. The attached diagnostics show what the app wrote to 100320:
`[[375,20,0],[435,16,0],[1095,20,0],[1245,16,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]]`
build_matrix would have written:
`[[0,16],[375,20],[435,16],[1095,20],[1245,16],[0,0],[0,0],[0,0],[0,0],[0,0]]`
Two differences: the app writes triplets (Atlantic describes 100320 as "the start time and the extended state of the schedule transition"), and it writes no 00:00 entry, while set_schedule requires one. My guess is the triplets, but I could not test it.

2. The boost type cannot be chosen. The device has two boosts: frame + fan (~2 kW) and frame only, "drying" (~1 kW). The switch starts whichever was used last. 103114 is only a read-only diagnostic sensor, yet Atlantic describes it as ROOM_FanActivationDuringBoost, "Defines if user wants a boost with fan", bool, writable: true – and 100004 / 100021 read 49 = temperature + boost_with_fan + boost_without_fan. A switch for 103114 would let automations choose drying (1 kW, e.g. on solar surplus) or fan (2 kW, quick warm-up).

3. Setpoint writes never reach the device while it follows its schedule. number.set_value 17 on target_temperature (40) at 08:06:07Z: write_not_completed at 08:06:14Z, after the execution polling gave up. Cozytouch then reported a device change at 08:06:52Z and capability 40 read 17.0 for a while (it is back to 16 in the attached diagnostics), but the device itself kept showing 16 °C "prog". climate.set_temperature 17 at 08:00:15Z failed the same way: 157 and 158 went through, 40 failed, and the override was gone at the next poll. On the same device, the boost switch (104044) and the absence (switch 152) apply within seconds.

### What the Cozytouch app offers for it

- ON/OFF toggle, MANUEL / PROG modes, current temperature with the setpoint ("Consigne") and +/- buttons, PROGRAMMER (weekly schedule: guided assistant with two temperatures, up to 6 changes a day).
- "ACTIVER UN BOOST" starts a boost straight away: the screen then shows "Boost" and "Arrêter le Boost". I was not offered a choice between frame + fan and frame only; per the user manual, a boost started from the app uses the last boost type.
- Absence toggle on the home screen, with an away temperature (7 °C).
- Consumption tab ("Conso").

### Screenshots of the Cozytouch app

<img width="1020" height="2048" alt="Image" src="https://github.com/user-attachments/assets/3d351d04-7541-4c9f-97c0-6f2a2223a7b6" />
<img width="1020" height="2048" alt="Image" src="https://github.com/user-attachments/assets/336f1f93-f4ca-4d03-8090-6bbee7df2815" />
<img width="1020" height="2048" alt="Image" src="https://github.com/user-attachments/assets/47eeb2d7-4c5d-4f23-84b7-0398955a15c4" />
<img width="1020" height="2048" alt="Image" src="https://github.com/user-attachments/assets/cf6b40dc-82bb-49b0-b253-af5520697a06" />
<img width="1505" height="4554" alt="Image" src="https://github.com/user-attachments/assets/49f0f1b5-9300-4a87-88a6-757a5af0a7a9" />
<img width="1020" height="2048" alt="Image" src="https://github.com/user-attachments/assets/b8ae780a-4afa-46b0-a4fa-9ad0eaebd300" />

### Diagnostics

[config_entry-cozytouch-01M51R7BVK8EK5DWSXEWVSJ3Q4.json](https://github.com/user-attachments/files/33534995/config_entry-cozytouch-01M51R7BVK8EK5DWSXEWVSJ3Q4.json)

### Versions

HA 2026.10.0, cozytouch 2026.10.1b1 (manifest says 2026.10.0)

---

InnoJuju :

Same family here: **Atlantic DORIS 1750W BLC BRI** (towel rack with fan), `modelId` **1576**, `productId` 53, `modelFamily` Towel_Dryer, firmware 1.3.3. Integration **2026.10.1b1**, HA 2026.10.2.

Reading works fine (room temperature, setpoint, modes, consumption), and boost on/off works. I hit the two write failures reported here, found their causes, and both are fixed on my side with two small local changes. Details below in case it helps.

### 1. Prog → override fails: execution poll gives up too early

From the diagnostics (`writeRefusals`):

    capabilityId 158, value "120", reason "execution not completed after 6 polls"

`account._await_execution()` polls the execution 6 times, 1 s apart (about 6 s). This device needs **10 to 15 s** to carry out a command (the Cozytouch app shows the same delay). So the override write is still running when the integration gives up, raises, and never sends the setpoint.

Local fix: `if nbRetry > 5:` → `if nbRetry > 20:` (about 21 s). After that, setting a temperature from prog mode (override, then setpoint) succeeds in **15.4 s**, with no refusal.

Suggestion: a longer default (20–30 s), or making the wait configurable.

### 2. Cancelling the override (back to prog) fails with HTTP 403

    capabilityId 159, value "0", reason "HTTP 403"

In `climate._write_preset()`, leaving override first writes `progOverrideTimeCapabilityId` (159, `override_remain_time`) = 0. Atlantic refuses that write on this model with a **403**: the remaining time looks read-only, computed by the device. The exception stops the method, so `progOverrideCapabilityId` (157, `override_setpoint_activation`) = 0 is **never sent**.

Local fix: drop the write to 159 and only write 157 = "0". Cancelling the override then works in 6.7 s. Afterwards the device reports 157 = 0, 159 = 0, 184 (`prog_mode`) = 1, and it is back in prog mode in the app.

Suggestion: write 157 first, or catch a refusal on 159 so that 157 is still written.

Override-related capabilities on this device, from the diagnostics:

| id  | name                         | value seen        |
|-----|------------------------------|-------------------|
| 157 | override_setpoint_activation | 1 / 0             |
| 158 | override_total_time          | 120               |
| 159 | override_remain_time         | 119 → 0 (403 on write) |
| 184 | prog_mode                    | 1                 |

### 3. Boost type (fan or towel-dryer boost) cannot be chosen

The device reports `103114 boost_with_fan` = 1, plus `103115 boost_duration` = 20, min 15 (362), max 60 (103116), step 5 (361), and `104044 boost_mode`. The integration exposes `boost_with_fan` only as a disabled read-only sensor. Exposing it as a switch (and the duration as a number) would probably allow choosing between the fan boost and the towel-dryer boost. I haven't tested writing 103114 yet.

I can test patches on this model if that helps. Thanks for the integration!

---

nicolas-codemate :

Another device for this report: *Sauter Marapi 2 1750W* (750 W towel rail + 1000 W fan heater), Wi-Fi, no bridge, Sauter Cozytouch app. Recognised as "MARAPI 2 1750W BLC" (catalogue modelId 2418), firmware 2.0.9. Integration *2026.10.1b1*, Home Assistant 2026.10.3.

Reading works (temperature, setpoint, modes, away mode, consumption), the setpoint is written in basic mode, and the boost switch (104044) starts a boost. As reported above, the boost it starts is whichever type was used last on the device.

### Writing 103114 works: tested on this device

I turned 103114 (boost_with_fan) into a switch locally. This is the only change, in capability_table.py:

```diff
     103114: Entity(
         name="boost_with_fan",
-        type=CapabilityType.BINARY,
-        category=CapabilityCategory.DIAG,
-        enabled_by_default=False,
+        type=CapabilityType.SWITCH,
+        enabled_by_default=True,
     ),
```

With the default "1" / "0" values of CozytouchSwitch, the device accepts the write. The value read back from the setup view follows it within one poll, and the boost then runs with the chosen type. Checked by ear, standing next to the device:

| 103114 written | then boost switch (104044) on | result |
|---|---|---|
| 0 | on | boost without fan (silent) |
| 1 | on | boost with fan (fan running) |
| 1, written while a boost without fan was running, then boost off/on | on | boost with fan |

A boost that is already running keeps its type when 103114 is changed, so the boost has to be restarted for the new type to apply.

One oddity: the boost end time (boost_end_time) read back was about 30 minutes in both cases, although the device reports 15 min for boost_with_fan_duration (103119) and 30 min for boost_duration / boost_without_fan_duration.

Exposing 103114 as a switch (with a clearer name, e.g. "Boost with fan") would let automations choose between the fan boost and the drying boost, as suggested above. I can test a branch on this model if that helps.

Unrelated, in case it is useful: at setup, Home Assistant logs "Platform cozytouch does not generate unique IDs" for absence_debut / absence_fin, on both the datetime and the sensor platforms (IDs <entry>_0 and <entry>_1). I have seen no visible effect.

Thanks for the integration!

---

LTwinLab :

I can confirm that two Atlantic Doris 1750 W units with fan, reference 8512340 (`modelId: 1572`, `productId: 53`), report both `103114` and `104044` in read-only diagnostics. In 1.4, Home Assistant exposes the generic boost switch (`104044`). In `2026.10.1b1`, `103114` is mapped to a read-only diagnostic binary sensor.

Would you accept a PR exposing `103114` as a writable switch on compatible towel dryers that report this capability? I'd label it "Use fan during boost" so it's clear that it selects the boost type. The intended sequence is to set `103114` first, then start the boost with `104044`. I've verified the capability is present on both units, but haven't tested writing it on model 1572 yet.

