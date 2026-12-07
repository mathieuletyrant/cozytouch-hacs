# Device report: Naema 2 Duo 35

astrmn :

### What the device is

Hi,

I found your integration because I was having some issues with the native Overkiz Cozytouch integration in Home Assistant.

### What is missing or wrong

Climate card not working.
Most controls are wrong.

### What the Cozytouch app offers for it

Preset modes: Off, Manual, Scheduled
Boost for warm water

### Screenshots of the Cozytouch app

<img width="603" height="1311" alt="IMG_6959" src="https://github.com/user-attachments/assets/6b197cb3-8863-4b22-b69b-888a35980293" />
<img width="603" height="1311" alt="IMG_6960" src="https://github.com/user-attachments/assets/fc21936e-d599-4981-a1aa-79b07ef526cf" />
<img width="603" height="1311" alt="IMG_6961" src="https://github.com/user-attachments/assets/a22c3b81-d210-43c9-a1c9-ca46b5f77ec2" />
<img width="603" height="1311" alt="IMG_6962" src="https://github.com/user-attachments/assets/2f96bd5e-4c47-4265-b1aa-bc19c1db78d6" />
<img width="603" height="1311" alt="IMG_6963" src="https://github.com/user-attachments/assets/51faac6f-78ca-4a4a-8256-e2e69d884dc1" />
<img width="603" height="1311" alt="IMG_6964" src="https://github.com/user-attachments/assets/81a1bcf3-3599-46e4-b68a-138ed1164439" />
<img width="603" height="1311" alt="IMG_6965" src="https://github.com/user-attachments/assets/86a6efb0-b031-44c1-9ed7-841700888453" />
<img width="603" height="1311" alt="IMG_6966" src="https://github.com/user-attachments/assets/8b29283a-b31f-4366-9766-d4221df77e01" />

### Diagnostics

[config_entry-cozytouch-01M968HZDWQ007AZN2YDWBXP6T.json](https://github.com/user-attachments/files/35944737/config_entry-cozytouch-01M968HZDWQ007AZN2YDWBXP6T.json)

### Versions

HA: 2026.12.0 Integration: 2026.12.3

---

mathieuletyrant :

Thanks! 

The broken climate card was our bug (null values crashed the entity), fixed in #253.

But your boiler seems to use Atlantic's other protocol, the one the official Overkiz integration uses, so controls may not work here. Can you try the DHW boost from HA and send a new diagnostics file? If the write is refused, the Overkiz integration is the way to go.

Out of curiosity, what wasn't working with Overkiz?
