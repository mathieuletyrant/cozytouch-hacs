# Atlantic calypso split 270l v3 no more temperature or v40 readout

54yroldHOTMOM :

Hi there, i used your integration very succesfully for my split unit from installation date end of march this year. but all of a sudden as of 12 oclock this afternoon, it cant read the bottom, middle, top and condensor temp anymore. nor the v40 storage. 

i tried deleting and re-adding the integration, even turned the boiler off and on but now it imports less entities. no more temperature sensors.

could this be a temporary issue or maybe atlantic changed something with an update?

I was really glad i found this integration since the official overkiz integration doesnt work. i hope it can be restored to full capability. 

hope to hear from you. 

thanks





---

mattpeufpeuf :

Same for the Calypso 200L. Last recorded temperature update was at 12:00.
HAOS 26.5.1

---

Argon007 :

+1 . It stopped working at 11.58AM CEST time for me.

---

bruno065 :

+1 on waterpump thermor Aéromax VS R290

---

wolle160 :

+1, same issue here on a different device.

**Device:** Austria Email Evo 3 (shown as "Unknown product (1652)" in the integration)
**Integration:** cozytouch 1.4.0
**Stopped working:** today around 12:00 CEST – exactly matching the other reports.

**Sensors that became unavailable:**
- V40 Water Available
- V40 Water Capacity
- Tank Bottom Temperature
- Tank Middle Temperature
- Tank Capacity
- Power consumption (now permanently "unknown")

**Sensors still working fine:**
- Hot Water Available (still reports %)
- DHW Pump, Domestic Hot Water, Boost Mode
- Cumulative energy counter (kWh)
- Away Mode, Off-Peak Hours

**What I tried (didn't help):**
- Full Home Assistant restart
- Reload of the cozytouch integration
- Removed the integration completely, restarted HA, re-added it from scratch → result is actually worse: 38 entities instead of 44, the missing 6 are exactly the ones above.

Integration shows "Cozytouch: Verbunden" / connected, so authentication is fine. The Atlantic Cozytouch mobile app never showed these values to begin with – they were always exclusive to this integration – so it really looks like Atlantic changed something on the backend side around noon CEST today.

Happy to provide logs or a JSON dump if it helps debugging.

---

jeroen85 :

Same issue on my V5 240L version
Got some issues in the HA logs

```
This error originated from a custom integration.

Logger: custom_components.cozytouch.hub
Source: helpers/update_coordinator.py:473
integration: Cozytouch (documentation, issues)
First occurred: 12:28:31 (2 occurrences)
Last logged: 12:38:46

Error requesting Cozytouch_26285881 data: 503, message='Attempt to decode JSON with unexpected mimetype: text/html', url='https://apis.groupe-atlantic.com/users/token'
Error requesting Cozytouch_26285881 data: 504, message='Attempt to decode JSON with unexpected mimetype: text/html', url='https://apis.groupe-atlantic.com/users/token'
```

```
This error originated from a custom integration.

Logger: custom_components.cozytouch.hub
Source: helpers/update_coordinator.py:203
integration: Cozytouch (documentation, issues)
First occurred: May 11, 2026 at 12:04:15 (10 occurrences)
Last logged: 12:43:31

Unexpected error updating listener 140550617155456 for Cozytouch_26285881
Traceback (most recent call last):
  File "/usr/src/homeassistant/homeassistant/helpers/update_coordinator.py", line 203, in async_update_listeners
    update_callback()
    ~~~~~~~~~~~~~~~^^
  File "/config/custom_components/cozytouch/sensor.py", line 395, in _handle_coordinator_update
    self._attr_name,
    ^^^^^^^^^^^^^^^
AttributeError: 'CozytouchSelect' object has no attribute '__attr_name'. Did you mean: '_attr_name'?
```

---

jujucool447 :

Hello,
Same for me on Atlantic Linéo 120L.
Hope to hear from you.
Thanks

---

ymacau :

Même problème sur Calypso split

---

Helmuthhome :

Same issue here, Calypso Split, 270 liters, no temperature readings. Worked for over a year, flawless. A solution woud be nice

---

Pezazas :

Also same issue with **Atlantic Explorer V5 270L**, no temperate readings since 12-05-2026 11:58:19. 

---

ariebakker1970 :

Does this HACS integration also work for the Explorer V5? I’m currently using [gduteil/cozytouch](https://github.com/gduteil/cozytouch?utm_source=chatgpt.com)
, but I’m still missing some options. Does anyone here have experience with it?  Or is there no difference between the two?

---

alex-brazh :

+1, same regression on ST CUBE WIFI WM 100L W 2400W (modelId 1983).

I dug through the API a bit, here's what I can confirm:

### Exact dropped capabilityIds

By comparing a `Cozytouch.json` dump from 2026-02-10 against a live call today:

```
Cloud Feb 10 :  56 capabilities
Cloud now    :  47 capabilities
Dropped      :  [234, 258, 264, 265, 267, 268, 278, 281, 288]
Added        :  []
```

Mapping the dropped IDs back to integration names:

| capId | name | type |
|------:|------|------|
| 258 | tank_capacity | volume |
| 264 | condenser_temperature | temperature |
| 265 | tank_middle_temperature | temperature |
| 267 | tank_bottom_temperature | temperature |
| 268 | v40_water_available | volume |
| 234 | (unmapped — `target_temperature` variant for some models) | – |
| 278, 281, 288 | (unmapped on my device) | – |

### Drop happened in one poll cycle

History on three of the affected sensors on my device, all in lockstep at the 60 s coordinator boundaries (times in UTC, +2 = CEST):

```
09:53:23 → 0.0   (drop)
09:55:23 → real  (one-poll recovery)
09:57:23 → 0.0   (permanent)
```

Same three timestamps, same three sensors. That matches everyone else's ~12:00 CEST report — single backend event, not many independent device issues.

### Both API endpoints affected, not just `/capabilities/`

Some integrations use `/magellan/cozytouch/setupviewv2` (called from `connect()`), others use `/magellan/capabilities/?deviceId=…` (called from `_async_update_data`). **Both now return the reduced 47-cap set.** Re-routing between endpoints will not help.

### Things I tried (all 404/405)

```
GET  /magellan/capabilities/{deviceId}/265
GET  /magellan/capabilities/265?deviceId={deviceId}
GET  /magellan/devices/{deviceId}/capabilities/265
GET  /magellan/v2/capabilities/?deviceId={deviceId}
GET  /magellan/v3/capabilities/?deviceId={deviceId}
GET  /magellan/iothub/capabilities/?deviceId={deviceId}
GET  /magellan/cozytouch/capabilities/?deviceId={deviceId}
GET  /magellan/cozytouch/setupview, setupviewv1, setupviewv3
POST /magellan/executions/refresh         { deviceId }
POST /magellan/executions/readcapability  { deviceId, capabilityId: 265 }
```

### Why sensors read `0.0` instead of "Unavailable"

`hub.py: get_capability_value(...)` falls back to `"0"` when a cap isn't in the device's capability list, which floats to `0.0` for temperature/volume sensors and looks like a real reading. Changing the default to `None` would let HA mark these as "Unavailable" instead of a misleading 0.0 — independent of whether Atlantic ever restores the caps. Happy to send a PR for that if it's useful.

### Cross-reference

Reverse-engineered cap list in #98 does **not** include 264–267 (condenser, tank top/middle/bottom). Consistent with @wolle160's note that the official mobile app never surfaced these — they were undocumented caps the cloud happened to emit and now doesn't.


---

alex-brazh :

Cozytouch app Support request sent. 

<img width="340" height="600" alt="Image" src="https://github.com/user-attachments/assets/404ca46a-e3c7-465c-a8de-3900340187e5" />

---

walter-ve :

For my info; do you guys still get any temperature reading?
I depend heavily to understand when to heat the boiler on the temp sensors as the % sensor is just not useful for that.

---

Ferabeo :

Like @Joonel, i opened a request via Cozytouch app Support request. 

The support call me 24h later and told me this issue (missing temps) was out of scope of the app so there is no issues for them.
So ticket closed and no escalation transfered to IT department.

Hope some of you will get better answer than me

---

wolle160 :

I sent the following error report to **office@austria-email.de** today, asking them to forward it to the IT / backend team. Maybe it helps if more of us escalate this on the manufacturer side as well – the Cozytouch app support clearly isn't going to escalate it on their own (see @Ferabeo's experience above).

Feel free to reuse / adapt the text.

**Subject:** Bug report: Capability loss in the Cozytouch Cloud API since 2026-05-12 – please forward to IT

Dear Sir or Madam,

I am contacting you regarding a reproducible bug in the Cozytouch Cloud that has existed since 12 May 2026, around 12:00 CEST, and which affects a large number of Atlantic / Austria Email devices. I would kindly ask you to forward this report to your IT / backend team, as this is clearly a server-side change that cannot be resolved through normal end-customer support.

**Affected device on my side:**
- Austria Email EVO 3 (heat pump water heater)
- Connected via Cozytouch Cloud
- Listed in the API as product ID 1652

**Symptom:**
Since 12 May 2026, approx. 12:00 CEST, the Cozytouch Cloud API suddenly returns significantly fewer capabilities for my device than before. The following sensor values, among others, are no longer available:

- Tank top temperature
- Tank middle temperature
- Tank bottom temperature
- Condenser temperature
- V40 hot water available
- V40 water capacity
- Tank capacity
- Current power consumption

Still working: hot water availability in %, boost mode, cumulative energy counter (kWh), away mode, off-peak hours.

**Technical observations:**
The capabilities list returned by the Cloud API for my device has been reduced from 56 to 47 entries. The removed capability IDs are reproducible: 234, 258, 264, 265, 267, 268, 278, 281 and 288. The removal happened within a single 60-second poll cycle – so clearly server-side, not device-side.

Both relevant API endpoints are affected:
- /magellan/cozytouch/setupviewv2
- /magellan/capabilities/?deviceId=…

Both now return the same reduced capability set. Alternative endpoint variants (v2, v3, iothub, devices/{id}/capabilities/265 etc.) respond with 404 or 405. Re-routing is therefore not possible.

**Scope:**
The issue does not only affect my device. It is currently being reported by numerous users simultaneously – owners of Atlantic Calypso Split (200L, 270L), Atlantic Lineo 120L, Atlantic Explorer V5 270L, ST CUBE WIFI WM 100L, Thermor Aéromax VS R290 and other models. The common timestamp (12 May 2026, around 12:00 CEST) strongly suggests a backend change on your side as the root cause.

**My request:**
Please forward this report to the responsible IT / backend team and ask them to restore the removed capabilities (especially the temperature sensors) on the Cloud API. These values are essential for any meaningful control and monitoring of the devices – for example, to decide whether the tank needs reheating based on actual storage temperatures.

I am happy to provide log files or a JSON dump of the API responses if that helps with debugging.

Thank you for your support and a timely clarification.

Kind regards

</details>

If more affected users could report this to the manufacturer of their device as well, it might raise the visibility enough to get this on the IT team's radar.

---

Kenzy2003 :

Same problem here with a Atlantic Calypso VM150 V5.

---

MrHeadz :

Same problem in the Netherlands  with Atlantic Explorer V5 270L, no temperate readings since 12-05-2026 11:58 somewhere. I know we are all aware that this is an API issue, but i just wanted to add the Atlantic Explorer V5 270L to the list ;)

---

GitHu-bro :

Même problème en France sur un Aeromax SPLIT 3 VS 270L

---

fabr31 :

same here

---

tomj44300 :

salut Guillaume @gduteil , j'espère que tu va bien depuis le temps, çà ne semble plus dispo coté serveur tu ne pourras y faire grand chose ,de tte façon les valeurs de température étaient un peu farfelue , comme le reste des infos c est du a peu près.
Plus jamais j'achète leur produit !
Ci-joint l'export que je viens de faire de mon chauffe eau aqueo 150 (le 1er chauffe eau de ce projet)

[Cozytouch.json](https://github.com/user-attachments/files/27899307/Cozytouch.json)

---

alex-brazh :

If anyone loves hardcore: asked Claude Code to find correlation between middle tank temp and V40 (%), got this formula:
`T ≈ 0.406 · V40 + 29.9 °C`

```yaml
# Estimated tank temperature derived from the V40 ("hot_water_available") sensor.
#
# Background: the Cozytouch integration's real temperature sensors
# (tank_middle_temperature, tank_bottom_temperature, condenser_temperature)
# went `unavailable` after a vendor change around 2026-05-12. The V40 sensor
# (% volume of 40 °C-equivalent water available) is still reported and
# tracks tank state closely.
#
# Fit:  T ≈ 0.406 · V40 + 29.9 °C
# Calibrated against tank_middle_temperature over 2026-05-07 → 2026-05-12
# (281 paired samples, r² = 0.90, RMSE ≈ 4.3 °C).
# Residuals are stratification noise — V40 lumps top/middle/bottom together,
# the original sensor only saw the middle. Recalibrate if the integration
# ever restores real temp readings.

template:
  - sensor:
      - name: Water Heater Tank Estimated Temperature
        unique_id: water_heater_tank_estimated_temperature
        device_class: temperature
        state_class: measurement
        unit_of_measurement: "°C"
        availability: >
          {{ states('sensor.st_cube_wifi_wm_100l_w_2400w_hot_water_available')
             not in ['unknown', 'unavailable', 'none'] }}
        state: >
          {% set v = states('sensor.st_cube_wifi_wm_100l_w_2400w_hot_water_available') | float %}
          {{ (0.406 * v + 29.9) | round(1) }}
```

---

pfiorentino :

> If anyone loves hardcore: asked Claude Code to find correlation between middle tank temp and V40 (%), got this formula: `T ≈ 0.406 · V40 + 29.9 °C`

Do you still have the V40 on your side?

Because here, the value also disappeared along with the condenser/top/middle/bottom temps :/

---

alex-brazh :

> Do you still have the V40 on your side? @pfiorentino 

Yeah, my ST CUBE WIFI WM 100L still has it.

<img width="317" height="532" alt="Image" src="https://github.com/user-attachments/assets/c4f8fbbd-e3d1-4196-bf09-732411ee7df0" />



---

pfiorentino :

> Yeah, my ST CUBE WIFI WM 100L still has it.

Oh! Okay, my bad 🙏 
I though you were speaking about the V40 volume (in liters) (the entity named `V40 hot water available`) ^^

I also have the Hot Water available entity.
Thanks!



---

walter-ve :

'V40' -amount of water @40°C sensor name sensor.calypso_split_v40_water_available- and the Percentage -i understand % versus a fully loaded buffer, sensor name sensor.calypso_split_hot_water_available- are different values.
Indeed the V40 -sensor.calypso_split_v40_water_available  -  is also gone.
Percentage is still there.

<img width="1080" height="2340" alt="Image" src="https://github.com/user-attachments/assets/2c66d934-9cdd-4b87-9717-4a3ad5089026" />

---

pfiorentino :

I see that many of us here are using the Calypso SPLIT VS 270L.

Has anyone recently tested the official [Atlantic Cozytouch integration](https://www.home-assistant.io/integrations/cozytouch/)?

I did a few years ago with no success, as the Calypso SPLIT VS 270L water heater was not supported at the time.

However, it seems to be supported now: https://www.overkiz.com/compatibility-wp/wp-admin/admin-post.php?action=export_pdf&range=50957

<img width="734" height="744" alt="Image" src="https://github.com/user-attachments/assets/3ce0c7ea-c0f6-458e-98f4-b06cc291a62c" />



---

ariebakker1970 :

Is this also working for the atlantic explorer V5?

---

jeroen85 :

> Is this also working for the atlantic explorer V5?

Nope, v5 does not use overkiz

---

54yroldHOTMOM :

Same as with the calypso split v3 it also can’t work with overkiz. Like the explorer v5. Was the first thing I tried to see if now I can use the official home assistant integration. 

---

wolle160 :

Same here – Overkiz/TaHoma doesn't work for the Austria Email EVO 3 (200) either. EVO 3 is not on the Overkiz compatibility list at all.

---

lwboersma-cell :

Same issues here. Using the Atlantic Explorer V5 and the same entities as listed above are missing. Also the issues started around 11:58 for those sensors. Have tried a lot before finding this topic. Would love to see a solution. For now i've switched to the water_available, however that sensor isn't the most reliable sensor in my opinion. 

<img width="549" height="356" alt="Image" src="https://github.com/user-attachments/assets/be4bbcd7-d85c-4437-ac39-0dd29dff8ef1" />

---

ariebakker1970 :

Hopefully, a fix will be released for this. It actually worked well on the Explorer V5. The only thing missing was the ability to switch the heating element on separately. This was possible on the V3 and V4 versions with the separate MQTT board. Unfortunately, the V5 does not support this option. That’s why I was already very happy with this HACS integration.

---

acalin-glitch :

📢 Mise à jour : Restauration de 11 capacités pour Home Assistant

Bonjour à tous,
Nous avons pris en compte vos remontées concernant la disparition de certaines capa utilisées dans vos intégrations Home Assistant.
Nous avons réimplémenté 11 capa pour répondre à vos besoins. Elles seront disponible fin juin.

📋 Liste des capacités restaurées
234   Consigne de température de l’eau en mode Boost
258   Capacité volumique du ballon
264   Température de l’eau en bas du ballon
265   Température de l’eau au milieu du ballon
266   Température de l’eau en haut du ballon
267   Température moyenne de l’eau dans le ballon
268   Volume restant de V40 dans le ballon
270   Volume maximal de V40 disponible à la consigne maximale
278   Puissance électrique instantanée du ballon
281   Besoin de chauffage de l’ECS
288   État des services ECS du système



---

ariebakker1970 :

Ok, that is good news. It’s great that it has been picked up and is even being expanded. I’ll keep an eye on it.

---

Kenzy2003 :

That's great news, thanks in advance!

---

PyrO70 :

Good news. Thanks for following up.

---

walter-ve :

Just for info: the message from Atlantic support says the values will be back end of june... (just if you are wondering when we might get the fixed, I read over it before ;-)).

---

antrax95 :

> Just for info: the message from Atlantic support says the values will be back end of june... (just if you are wondering when we might get the fixed, I read over it before ;-)).

Hi @walter-ve , I've just install this integration because Overkiz one didn't report anything for my Calypso split 270.  I've a couple of more things with this one but I miss temps ect... Do you think those didn't show up because there are not exposed anymore (yet) by Atlantic? 

---

walter-ve :

> > Just for info: the message from Atlantic support says the values will be back end of june... (just if you are wondering when we might get the fixed, I read over it before ;-)).
> 
> Hi [@walter-ve](https://github.com/walter-ve) , I've just install this integration because Overkiz one didn't report anything for my Calypso split 270. I've a couple of more things with this one but I miss temps ect... Do you think those didn't show up because there are not exposed anymore (yet) by Atlantic?

Indeed; that is because of atlantic removed them from the integration.  
From the status of the buffer you only get the percentage back.  In a future we hopefully get back the temps @condensor, bottom, middle and top...

And with the warmer weather I learned I  would have liked to get the outside temp as seen by the heatpump.  Because >35°C it will heat pure electric. And I prefer to run my heating when it is cooler outside.. 

---

Sokren :

It's back now

---

walter-ve :

> It's back now

Tnx for noting; I had to do a reload of the cozy integration and I have again the temp parameters.

---

54yroldHOTMOM :

Thanks! I checked yesterday or the day before. It wasn’t there yet.  Glad to have my temps back!

---

pfiorentino :

Wooohoo, I also have my temp sensors back 🥳 
It's finally time to close this ticket now 😎

---

jeroen85 :

> 📢 Mise à jour : Restauration de 11 capacités pour Home Assistant
> 
> Bonjour à tous, Nous avons pris en compte vos remontées concernant la disparition de certaines capa utilisées dans vos intégrations Home Assistant. Nous avons réimplémenté 11 capa pour répondre à vos besoins. Elles seront disponible fin juin.
> 
> 📋 Liste des capacités restaurées 234 Consigne de température de l’eau en mode Boost 258 Capacité volumique du ballon 264 Température de l’eau en bas du ballon 265 Température de l’eau au milieu du ballon 266 Température de l’eau en haut du ballon 267 Température moyenne de l’eau dans le ballon 268 Volume restant de V40 dans le ballon 270 Volume maximal de V40 disponible à la consigne maximale 278 Puissance électrique instantanée du ballon 281 Besoin de chauffage de l’ECS 288 État des services ECS du système

Are all these capabilities already included in the integration?
@acalin-glitch Maybe you can ask for the complete capability-list? 😅 

---

54yroldHOTMOM :

I had 60 sensors and now 71. So 11 sensors have been (re)added. About 7 I know and missed. The other 4 are unknown capabilities in my list

---

antrax95 :

Weird, i've restarted the integration and I have only 

<img width="1471" height="1001" alt="Image" src="https://github.com/user-attachments/assets/2895fc5e-6286-44a9-b062-272e63ea917a" />

---

gduteil :

> Weird, i've restarted the integration and I have only
> <img alt="Image" width="1471" height="1001" src="https://private-user-images.githubusercontent.com/48727903/617592427-2895fc5e-6286-44a9-b062-272e63ea917a.png?jwt=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJnaXRodWIuY29tIiwiYXVkIjoicmF3LmdpdGh1YnVzZXJjb250ZW50LmNvbSIsImtleSI6ImtleTUiLCJleHAiOjE3ODMzNzExMjQsIm5iZiI6MTc4MzM3MDgyNCwicGF0aCI6Ii80ODcyNzkwMy82MTc1OTI0MjctMjg5NWZjNWUtNjI4Ni00NGE5LWIwNjItMjcyZTYzZWE5MTdhLnBuZz9YLUFtei1BbGdvcml0aG09QVdTNC1ITUFDLVNIQTI1NiZYLUFtei1DcmVkZW50aWFsPUFLSUFWQ09EWUxTQTUzUFFLNFpBJTJGMjAyNjA3MDYlMkZ1cy1lYXN0LTElMkZzMyUyRmF3czRfcmVxdWVzdCZYLUFtei1EYXRlPTIwMjYwNzA2VDIwNDcwNFomWC1BbXotRXhwaXJlcz0zMDAmWC1BbXotU2lnbmF0dXJlPWIyOWMwMjE2YmU2MDAzMDA2ODk5OWMxYTgyYzI0NWIwZDlhYjgxZjVhNjEyNzdmZDNmYTZjMzVlNGIzMDEzMGMmWC1BbXotU2lnbmVkSGVhZGVycz1ob3N0JnJlc3BvbnNlLWNvbnRlbnQtdHlwZT1pbWFnZSUyRnBuZyJ9.rrZogZ_QK8UZKtLvl4RzsxVHwiYTNfLpIuDP9RL1BZ4">

If I remember well splits expose one device for the interface and another for the split itself, do you see the second one ?

---

antrax95 :

@gduteil,

Thanks, i've click on add entry then I saw the new device, everything is there now!!

---

mathieuletyrant :

@acalin-glitch  Salut,

Ton message du 28 mai nous a beaucoup servi : c'est la seule source officielle sur la signification des capabilities, et il a permis de corriger deux erreurs dans les intégrations (264 et 267, qu'on inversait).

Est-ce que tu pourrais obtenir la liste complète, même brute ? Je maintiens un des forks côté Home Assistant (https://github.com/mathieuletyrant/cozytouch-hacs)

Merci pour la restauration des onze capacités, au passage.
