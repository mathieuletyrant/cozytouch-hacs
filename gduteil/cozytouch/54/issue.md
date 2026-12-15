# Missing AC UI Aeromax5 / AC UI

mta-fcan :

Bonjour @gduteil !
thanks for your great work.

I have 2 gateways:
1) Atlantic (Thermor) Bridge Cozytouch v2 to connect my Thermor Aeromax 5 water heater
I can control it with Overkiz integration but the Aeromax doesn't appear in the JSON dump. Is it expected although the Bridge gateway is in the JSON S/N 2090-9601-XXXX?

2) Atlantic Naviclim connected to 9 UI for Takao M2 various models
I modified model.py line 210 to increase the value of modelId to 570 so it brings the control of the missing AC UI, can you please check the JSON attached?

Best,
Marc

[Cozytouch.json](https://github.com/user-attachments/files/20623546/Cozytouch.json)

 

---

gduteil :

Hi,

If it doesn't appear in JSON that means it is using old API (Overkiz) and will not be visible in this integration.
The JSON dump is a direct dump of what the new API returns, I'm surprised your Cozytouch v2 is still using old API...

I'll change the UI modelId to 570, there might be more but I prefer waiting to see an AC UI>570 to add it to avoid adding an invalid model type.


---

mta-fcan :

Hi, I used a script to pull the data and can find the info from Overkiz server. The water heater shows up. But when I use cozytouch module I get "No New device" message. Is it the old API or something else? 

[output_ABSENCE-ON-20250925.log](https://github.com/user-attachments/files/22206752/output_ABSENCE-ON-20250925.log)
[test.py](https://github.com/user-attachments/files/22206751/test.py)
