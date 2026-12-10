# Overkiz : what is left to cover every command, the weekly program first

mathieuletyrant :

Follow-up to #260, which shows the PassAPC devices from Atlantic's Overkiz server and writes most of what the app writes. This lists what is still missing to cover every command, the weekly program first.

Background and evidence : `docs/decisions.md`, *A zone and the heat pump are written as the app writes them*.

## The weekly program (calendar)

What the app does (Android 3.35.0, read, not captured) : it sends the whole week to the main component, `setTimeProgramById(<program number>, <week>)`, the week in the shape `core:TimeProgram<n>State` reads (seven days, three comfort periods a day, an unused one `00:00`-`00:00`). The program edited is the one the zone's `core:ActiveHeatingTimeProgramState` / `core:ActiveCoolingTimeProgramState` names.

- [x] Read : a calendar per zone and per side (heating, cooling), an event per comfort period (3caf797).
- [x] Write : `set_schedule` takes `periods` (start/end, three a day at most) for an Overkiz zone (3caf797). An editable calendar is not done.
- [x] Confirmed on a real device (Alfea Extensa, 2000.1.5b260 dump, 2026-12-10) : `setTimeProgramById("1", <week>)` completed and `core:TimeProgram1State` reads the new Thursday. The `refreshTimeProgramById` that follows is still a guess at its parameter.
- [x] `get_schedule` answering for an Overkiz zone (3caf797).
- [x] The app sends the number as a string and the week as an array (its library quotes only STRING parameters ; read 2026-12-10). What the server accepts is still unseen.
- [x] `io:ThermalSchedulingModeState` : under common scheduling the heating program serves both sides.

## Commands not sent yet

- [x] `setActiveHeatingTimeProgram` / `setActiveCoolingTimeProgram` (zone) : a select per side, off by default (a781140). The app never sends them, so the parameter is a guess.
- [x] `setHeatingCoolingAutoSwitch` (main component) : the app's AUTO mode, on a zone control only (a781140). No dump of one yet.
- [x] Zone-control products (`…ZoneControl…`) : the app's sequences are in (`manu`, `set{Heating,Cooling}TargetTemperature`, refreshes on the main component 30 s later ; a781140).
- [ ] A dump of a zone control : none seen, so none of the above is checked against a real one.
- [x] `setAbsenceMode` and `numberOfDaysScheduling` absences : the app's heat pump has neither ; it sends the two dates or nothing. Nothing to add.

## Reading gaps

- [ ] A state saying the heat pump is running (asked by the first tester) : the Alfea's dump holds none. `core:HeatingPowerConsumptionState` and its `Extra` siblings are rated powers in kW (the main component's attribute says so), not a running signal.
- [x] An absence's start and end as two timestamp sensors on the heat pump, read as the app reads them (b40ed70). No real value seen yet : a dump taken during an absence would confirm.
- [x] `io:DerogationRemainingTimeState` : minutes, by the app ; shown as a duration sensor on the zone (b40ed70).
- [x] Failed executions : read from `history/executions` (ee7567c), and the dump keeps the last thirty changes with how they ended (ee2c4ab).
- [x] Polling : the devices are listed once a session and daily, then followed by the event listener every 30 s (aa54ad7). Whether the per-minute read is what left the tester unavailable after ten minutes is unproven ; a dump from this build says it (`poll.failures`).

## To confirm on real hardware

A dump of build 2000.1.5b260 (Alfea Extensa R32, one zone, 2026-12-10) holds nineteen writes, all completed ; `docs/decisions.md`, *What the first tester's hardware took*.

- [x] Zone prog / comfort, comfort and eco setpoints, override on and off : completed and read back (4861acc).
- [ ] Zone off : completed, but the zone reads on again in the same dump by a route it does not show. Override with a duration : not tried.
- [x] Heat pump mode, heating to cooling and back : completed and read back.
- [ ] Whether stopping the heat pump should also switch the hot water off, as the app does.
- [ ] Hot water on/off, boost, comfort and eco setpoints (the app does not write those two ; the official integration does).
- [ ] An absence : the object form completes three times, each cancelled, and shows nowhere : the date states are not listed after a cancelling, and the tester saw no effect in the app. A dump taken during one is needed.
- [ ] A boiler (PassAPC `productId` 1) : its tank's mode select and its zone have never been seen from Overkiz.
- [ ] The numbers' bounds (7-35 °C zone, 5-35 absence, 30-65 hot water) are ours ; replace them with the device's or the app's.

## Housekeeping

- [x] The tank's device name : a tank under the server's generated label (`<word> (<address>#<part>)`, #229's dump) or under none is called hot water, translated (a500c5f). To confirm on a real account.
- [ ] `away_window` reads a naive date through the process's time zone, not Home Assistant's : seen in the test instance (08:30 sent, 09:30 written). Check on a real install.


---
_Generated by [Claude Code](https://claude.ai/code)_
