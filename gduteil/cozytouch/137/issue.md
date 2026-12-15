# Model mapping for Product ID 1365

rodkai007 :

Model mapping for Product ID 1365

Product:
THE DURALIS CONNECT VM 200 2200M PE

The integration successfully discovers the device but identifies it as:

Unknown Product (1365)

JSON dump attached.

Confirmed mappings:

* Capability 271 -> hot_water_available (%)
* Capability 312 -> water_temperature
* Capability 59 -> power_consumption
* Capability 269 -> water_consumption
* Capability 179 -> wifi_signal

Program schedule:

* 245 -> Monday
* 246 -> Tuesday
* 247 -> Wednesday
* 248 -> Thursday
* 249 -> Friday
* 250 -> Saturday
* 251 -> Sunday

Temperature tests:

When setting DHW temperature from 50°C to 60°C:

* target_temperature changes 50 -> 60
* target_temperature_dhw changes 50 -> 60
* temp_312 changes 50 -> 60

Capabilities 105906 and 105907 changed from 46.0 to 58.5 and appear to represent an internally calculated temperature rather than the user setpoint.

The device is fully operational through the integration and supports:

* Hot water available
* Boost mode
* Away mode
* Weekly program
* Temperature control
* Water consumption
* Power consumption
* WiFi signal

[Cozytouch.json](https://github.com/user-attachments/files/29044401/Cozytouch.json)
