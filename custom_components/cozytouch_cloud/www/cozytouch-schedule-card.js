/*
 * Cozytouch schedule card : a device's own weekly program, edited as the list
 * of slots the device actually stores and written back through
 * cozytouch_cloud.set_schedule.
 *
 * The program lives in the device, not in Home Assistant, so what this draws
 * is what runs when Home Assistant is off.
 */

const DAYS = [
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
  "sunday",
];

// What a day holds when get_schedule does not say : it answers `limit` for
// every program made of slots, and the service refuses anything longer.
const MAX_SLOTS = 10;

// The program of a tank that stores when it may heat, and nothing else.
const RANGES = "hot_water_ranges";

/* The day names are the browser's, in Home Assistant's language :
 * `hass.language` is what the user picked in their profile, and Intl already
 * knows how every locale abbreviates a weekday. The times need no help at
 * all -- an <input type="time"> displays and parses in the browser's own
 * format while its value stays "HH:MM".
 *
 * The handful of words that are not a date live in STRINGS, in the five
 * languages the integration itself ships. They are here rather than in
 * translations/ because a dashboard card cannot read an integration's
 * translation files -- Home Assistant does not serve them to the frontend.
 */
const dayNames = (language) => {
  const format = new Intl.DateTimeFormat(language, {
    weekday: "short",
    timeZone: "UTC",
  });
  // 2024-01-01 was a Monday, so day n of that week is DAYS[n - 1].
  return Object.fromEntries(
    DAYS.map((day, index) => [day, format.format(Date.UTC(2024, 0, index + 1))])
  );
};

const STRINGS = {
  en: { save: "Save", reload: "Reload", loading: "Loading…",
        comfort: "Comfort", eco: "Eco",
        noComfort: "Eco all day",
        readOnly: "Read only: change this program from the Cozytouch app",
        writing: "Writing…", written: "Written to the device",
        add: "Add a slot", remove: "Remove this slot",
        empty: "A day keeps at least one slot",
        duplicate: "Two slots cannot start at the same time",
        full: "A day holds %s slots at most",
        addPeriod: "Add a comfort period", removePeriod: "Remove this period",
        order: "A period ends after it starts",
        overlap: "Two periods cannot overlap",
        periodsFull: "A day holds three periods at most",
        noRoom: "The day is in comfort from end to end already",
        heating: "Heating program", cooling: "Cooling program",
        hot_water: "Hot water program",
        hot_water_ranges: "Hot water time ranges",
        ranges: { comfort: "Allowed", eco: "Not allowed",
          noComfort: "Heating not allowed all day",
          addPeriod: "Add a time range",
          removePeriod: "Remove this time range",
          noRoom: "Heating is allowed all day already" },
        dayMinimum: "A day needs %s h of heating allowed at least",
        step: "Times go by steps of %s minutes",
        notFollowed: "Heating is allowed at all times for now: these ranges apply once it is set to custom time slots",
        presence: "Presence", absence: "Absence", night: "Night",
        forced_absence: "Forced absence" },
  fr: { save: "Enregistrer", reload: "Recharger", loading: "Chargement…",
        comfort: "Confort", eco: "Éco",
        noComfort: "Éco toute la journée",
        readOnly: "Lecture seule : modifiez ce programme dans l'app Cozytouch",
        writing: "Écriture…", written: "Écrit dans l'appareil",
        add: "Ajouter un créneau", remove: "Supprimer ce créneau",
        empty: "Une journée garde au moins un créneau",
        duplicate: "Deux créneaux ne peuvent pas commencer à la même heure",
        full: "Un jour ne tient que %s créneaux",
        addPeriod: "Ajouter une période confort", removePeriod: "Supprimer cette période",
        order: "Une période finit après son début",
        overlap: "Deux périodes ne peuvent pas se chevaucher",
        periodsFull: "Un jour ne tient que trois périodes",
        noRoom: "La journée est déjà en confort d'un bout à l'autre",
        heating: "Programme chauffage", cooling: "Programme refroidissement",
        hot_water: "Programme eau chaude",
        hot_water_ranges: "Plages de chauffe eau chaude",
        ranges: { comfort: "Autorisée", eco: "Non autorisée",
          noComfort: "Chauffe non autorisée de la journée",
          addPeriod: "Ajouter une plage",
          removePeriod: "Supprimer cette plage",
          noRoom: "La chauffe est déjà autorisée toute la journée" },
        dayMinimum: "Il faut au moins %s h de chauffe autorisée par jour",
        step: "Les heures vont par pas de %s minutes",
        notFollowed: "La chauffe est autorisée en permanence : ces plages s'appliqueront une fois les plages personnalisées choisies",
        presence: "Présence", absence: "Absence", night: "Nuit",
        forced_absence: "Absence forcée" },
  es: { save: "Guardar", reload: "Recargar", loading: "Cargando…",
        comfort: "Confort", eco: "Eco",
        noComfort: "Eco todo el día",
        readOnly: "Solo lectura: cambie este programa en la app Cozytouch",
        writing: "Escribiendo…", written: "Escrito en el dispositivo",
        add: "Añadir una franja", remove: "Eliminar esta franja",
        empty: "Un día conserva al menos una franja",
        duplicate: "Dos franjas no pueden empezar a la misma hora",
        full: "Un día admite %s franjas como máximo",
        addPeriod: "Añadir un periodo de confort", removePeriod: "Eliminar este periodo",
        order: "Un periodo termina después de empezar",
        overlap: "Dos periodos no pueden solaparse",
        periodsFull: "Un día admite tres periodos como máximo",
        noRoom: "El día ya está en confort de principio a fin",
        heating: "Programa de calefacción", cooling: "Programa de refrigeración",
        hot_water: "Programa de agua caliente",
        hot_water_ranges: "Franjas de agua caliente",
        ranges: { comfort: "Permitido", eco: "No permitido",
          noComfort: "Calentamiento no permitido en todo el día",
          addPeriod: "Añadir una franja",
          removePeriod: "Eliminar esta franja",
          noRoom: "El calentamiento ya está permitido todo el día" },
        dayMinimum: "Un día necesita al menos %s h de calentamiento permitido",
        step: "Las horas van en pasos de %s minutos",
        notFollowed: "El calentamiento está siempre permitido: estas franjas se aplicarán al elegir las franjas personalizadas",
        presence: "Presencia", absence: "Ausencia", night: "Noche",
        forced_absence: "Ausencia forzada" },
  de: { save: "Speichern", reload: "Neu laden", loading: "Wird geladen…",
        comfort: "Komfort", eco: "Eco",
        noComfort: "Den ganzen Tag Eco",
        readOnly: "Nur lesbar: dieses Programm in der Cozytouch-App ändern",
        writing: "Wird geschrieben…", written: "Auf das Gerät geschrieben",
        add: "Zeitfenster hinzufügen", remove: "Dieses Zeitfenster entfernen",
        empty: "Ein Tag behält mindestens ein Zeitfenster",
        duplicate: "Zwei Zeitfenster können nicht gleichzeitig beginnen",
        full: "Ein Tag fasst höchstens %s Zeitfenster",
        addPeriod: "Komfortzeitraum hinzufügen", removePeriod: "Diesen Zeitraum entfernen",
        order: "Ein Zeitraum endet nach seinem Beginn",
        overlap: "Zwei Zeiträume dürfen sich nicht überschneiden",
        periodsFull: "Ein Tag fasst höchstens drei Zeiträume",
        noRoom: "Der Tag ist bereits durchgehend im Komfort",
        heating: "Heizprogramm", cooling: "Kühlprogramm",
        hot_water: "Warmwasserprogramm",
        hot_water_ranges: "Warmwasser-Zeitfenster",
        ranges: { comfort: "Erlaubt", eco: "Nicht erlaubt",
          noComfort: "Heizen den ganzen Tag nicht erlaubt",
          addPeriod: "Zeitfenster hinzufügen",
          removePeriod: "Dieses Zeitfenster entfernen",
          noRoom: "Heizen ist bereits den ganzen Tag erlaubt" },
        dayMinimum: "Ein Tag braucht mindestens %s Std. erlaubtes Heizen",
        step: "Uhrzeiten gehen in Schritten von %s Minuten",
        notFollowed: "Heizen ist derzeit immer erlaubt: diese Zeitfenster gelten, sobald eigene Zeitfenster gewählt sind",
        presence: "Anwesend", absence: "Abwesend", night: "Nacht",
        forced_absence: "Erzwungene Abwesenheit" },
  it: { save: "Salva", reload: "Ricarica", loading: "Caricamento…",
        comfort: "Comfort", eco: "Eco",
        noComfort: "Eco tutto il giorno",
        readOnly: "Sola lettura: modifica questo programma dall'app Cozytouch",
        writing: "Scrittura…", written: "Scritto sul dispositivo",
        add: "Aggiungi una fascia", remove: "Rimuovi questa fascia",
        empty: "Una giornata tiene almeno una fascia",
        duplicate: "Due fasce non possono iniziare alla stessa ora",
        full: "Un giorno tiene al massimo %s fasce",
        addPeriod: "Aggiungi un periodo comfort", removePeriod: "Rimuovi questo periodo",
        order: "Un periodo finisce dopo il suo inizio",
        overlap: "Due periodi non possono sovrapporsi",
        periodsFull: "Un giorno tiene al massimo tre periodi",
        noRoom: "La giornata è già in comfort dall'inizio alla fine",
        heating: "Programma di riscaldamento", cooling: "Programma di raffrescamento",
        hot_water: "Programma acqua calda",
        hot_water_ranges: "Fasce orarie acqua calda",
        ranges: { comfort: "Consentito", eco: "Non consentito",
          noComfort: "Riscaldamento non consentito tutto il giorno",
          addPeriod: "Aggiungi una fascia",
          removePeriod: "Rimuovi questa fascia",
          noRoom: "Il riscaldamento è già consentito tutto il giorno" },
        dayMinimum: "Un giorno richiede almeno %s h di riscaldamento consentito",
        step: "Gli orari vanno a passi di %s minuti",
        notFollowed: "Il riscaldamento è sempre consentito: queste fasce valgono una volta scelte le fasce personalizzate",
        presence: "Presenza", absence: "Assenza", night: "Notte",
        forced_absence: "Assenza forzata" },
};

const STYLE = `
  :host {
    /* Mushroom's own token where a mushroom theme defines it, Home
     * Assistant's own where it does not, so the card is as round as whatever
     * it is sitting between. */
    --radius: var(--mush-border-radius, var(--ha-card-border-radius, 12px));
    /* A chip is small enough that the card's own radius would swallow it, so
     * it takes a fraction of it : the default theme lands back on the 8px
     * these were written at, and a rounder theme rounds them too. */
    --chip-radius: calc(var(--radius) * .7);
    --chip-height: 32px;
    --fill: rgba(var(--rgb-primary-text-color, 0, 0, 0), .08);
  }
  ha-card { padding: 16px; border-radius: var(--radius); }
  h2 { font-size: 15px; font-weight: 600; letter-spacing: .01em;
       margin: 0; color: var(--primary-text-color); }

  /* The head is what the card says when it is closed : what the program is
   * asking for right now. The week is the editor behind it. */
  .head { display: flex; align-items: center; gap: 10px; cursor: pointer;
          user-select: none; }
  .head h2 { flex: 1; }
  .now { display: flex; align-items: center; gap: 6px; height: var(--chip-height);
         border-radius: var(--chip-radius); padding: 0 9px; color: rgba(0, 0, 0, .78);
         font-size: 12px; font-weight: 700; }
  .now .at { font-weight: 500; opacity: .75; }
  .caret { color: var(--secondary-text-color); font-size: 11px; width: 10px; }
  .week { margin-top: 14px; }

  /* The day name owns a column of its own : a day with more slots than the
   * card is wide wraps under its own chips, and a wrapped line that started
   * under the name would read as another day. */
  .day { display: grid; grid-template-columns: 34px 1fr; gap: 6px;
         align-items: start; margin-bottom: 6px; }
  .name { font-size: 12px; font-weight: 500; line-height: var(--chip-height);
          color: var(--secondary-text-color); }
  .slots { display: flex; flex-wrap: wrap; gap: 6px; }

  /* A slot is one chip carrying the two things it is : when it starts and
   * what it asks for. The inputs are native, so the time picker and the
   * number keyboard are the ones the phone already has. */
  .slot { display: flex; align-items: center; height: var(--chip-height);
          border-radius: var(--chip-radius); padding: 0 2px 0 7px; color: rgba(0, 0, 0, .78);
          font-size: 12px; font-weight: 600; }
  /* See docs/decisions.md, "Its fields are sized to what they hold". */
  .slot input { appearance: none; border: none; background: transparent;
                font: inherit; color: inherit; padding: 0; }
  .slot input[type=time] { width: 4.6em; min-width: 0; font-weight: 700;
                           opacity: .8; }
  .slot input[type=time]::-webkit-calendar-picker-indicator { display: none; }
  .slot input[type=time]::-webkit-datetime-edit,
  .slot input[type=time]::-webkit-datetime-edit-fields-wrapper { padding: 0; }
  .slot input[type=number] { width: 3em; min-width: 0; text-align: right;
                             margin-left: 6px; -moz-appearance: textfield; }
  @supports (field-sizing: content) {
    .slot input[type=time], .slot input[type=number] {
      field-sizing: content; width: auto; }
  }
  .slot select { appearance: none; border: none; background: transparent;
                 font: inherit; color: inherit; padding: 0; margin-left: 6px;
                 cursor: pointer; }
  .slot input[type=number]::-webkit-inner-spin-button,
  .slot input[type=number]::-webkit-outer-spin-button { appearance: none; }
  .slot .unit { padding-right: 2px; }
  .slot button { border: none; background: transparent; cursor: pointer;
                 color: rgba(0, 0, 0, .45); font-size: 15px; line-height: 1;
                 width: 20px; padding: 0; }
  .slot button:hover { color: rgba(0, 0, 0, .8); }
  .slot.fixed { padding-right: 8px; }
  .slot.period { background: rgb(240, 213, 138); }
  .slot.period .unit { padding: 0 6px; opacity: .6; }
  .none { font-size: 12px; line-height: var(--chip-height);
          color: var(--secondary-text-color); }

  .add { width: 30px; height: var(--chip-height); border-radius: var(--chip-radius);
         border: none; cursor: pointer; background: var(--fill);
         color: var(--secondary-text-color); font-size: 16px; font-family: inherit; }
  .add[disabled] { opacity: .35; cursor: default; }

  .foot { display: flex; align-items: center; gap: 8px; margin-top: 14px; }
  button.action { height: var(--chip-height); padding: 0 14px; border: none;
           border-radius: var(--chip-radius); cursor: pointer; font-family: inherit;
           font-size: 12px; font-weight: 500; background: var(--fill);
           color: var(--primary-text-color); }
  button.action[disabled] { opacity: .4; cursor: default; }
  button#save:not([disabled]) { background: var(--primary-color);
           color: var(--text-primary-color); }
  .msg { font-size: 12px; flex: 1; color: var(--secondary-text-color); }
  .msg.error { color: var(--error-color); }
  .msg.ok { color: var(--success-color, green); }
  .msg.warn { color: var(--warning-color, orange); }
`;

const toMinutes = (hhmm) => {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
};

const toClock = (minutes) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(
    minutes % 60
  ).padStart(2, "0")}`;

const refuse = (code, message) => Object.assign(new Error(message), { code });

/* The setpoint a day holds at a minute, which is the last slot before it,
 * or `carried`, what the previous day ended on. See docs/decisions.md. */
export const inChargeAt = (slots, minute, carried = null) => {
  let held = carried;
  for (const slot of slots) {
    if (toMinutes(slot.time) <= minute) held = slot.temperature;
  }
  return held;
};

/* Where the week is now : which day it is and how far into it, in the
 * browser's own clock. getDay() counts from Sunday, DAYS from Monday. */
export const nowInWeek = (date = new Date()) => ({
  day: DAYS[(date.getDay() + 6) % 7],
  minute: date.getHours() * 60 + date.getMinutes(),
});

/* The rules build_matrix enforces, enforced here too so a day is refused
 * while it is still on screen rather than after Save has written the six
 * days before it.
 */
const checked = (slots) => {
  const times = slots.map((slot) => slot.time);
  if (times.length === 0) {
    throw refuse("empty", "A day keeps at least one slot");
  }
  if (new Set(times).size !== times.length) {
    throw refuse("duplicate", "Two slots cannot start at the same time");
  }
  return [...slots].sort((a, b) => toMinutes(a.time) - toMinutes(b.time));
};

/* Change one slot, or drop it when `change` is null. Pure, and exported, so
 * tests/test_schedule_card.mjs can hold these to the rules without a
 * browser. */
export const writeSlot = (slots, index, change) => {
  const next = slots.map((slot) => ({ ...slot }));
  if (change === null) {
    next.splice(index, 1);
  } else {
    next[index] = { ...next[index], ...change };
  }
  return checked(next);
};

/* A new slot lands in the middle of the longest stretch the day leaves
 * empty, holding whatever was already in charge there : adding one should
 * change nothing until somebody sets it to something. Before the first slot
 * that is `carried`, the previous day's last setpoint. */
export const addSlot = (slots, carried = null, limit = MAX_SLOTS) => {
  if (slots.length >= limit) {
    throw refuse("full", `A day holds ${limit} slots at most`);
  }

  const starts = slots.map((slot) => toMinutes(slot.time)).sort((a, b) => a - b);
  // A day that starts later than 00:00 has a morning to fill too, held at
  // whatever was carried into it.
  const opens = starts.length && starts[0] > 0 && carried !== null;
  const bounds = opens ? [0, ...starts, 24 * 60] : [...starts, 24 * 60];
  let widest = 0;
  let at = 0;
  for (let index = 0; index < bounds.length - 1; index++) {
    const gap = bounds[index + 1] - bounds[index];
    if (gap > widest) {
      widest = gap;
      // Rounded to the half hour, which is how a program is usually written,
      // and never onto the slot that opens the gap.
      at = Math.max(
        bounds[index] + 1,
        Math.round((bounds[index] + gap / 2) / 30) * 30
      );
    }
  }

  // The slot in charge there is copied whole, so whatever get_schedule put
  // on it beside a temperature comes along. `carried` may be such a slot.
  const held = slots.reduce(
    (found, slot) => (toMinutes(slot.time) <= at ? slot : found),
    carried !== null && typeof carried === "object" ? carried : null
  );
  return checked([
    ...slots,
    held ? { ...held, time: toClock(at) } : { time: toClock(at), temperature: carried },
  ]);
};

/* A period's end in minutes, 00:00 standing for midnight at the end of the
 * day, as the device writes it. */
const endMinutes = (hhmm) => toMinutes(hhmm) || 24 * 60;

/* Whether a minute falls in one of the day's comfort periods. */
export const inPeriod = (periods, minute) =>
  periods.some(
    (period) => toMinutes(period.start) <= minute && minute < endMinutes(period.end)
  );

/* The rules `program.day_of` enforces on a zone's comfort periods, enforced
 * here too so a day is refused while it is still on screen. */
export const MAX_PERIODS = 3;

const checkedPeriods = (periods) => {
  if (periods.length > MAX_PERIODS) {
    throw refuse("periodsFull", "A day holds three periods at most");
  }
  const sorted = [...periods].sort(
    (a, b) => toMinutes(a.start) - toMinutes(b.start)
  );
  let ended = 0;
  for (const period of sorted) {
    // 00:00 to 00:00 is how the device writes a period it does not use.
    if (
      period.start === period.end ||
      endMinutes(period.end) <= toMinutes(period.start)
    ) {
      throw refuse("order", "A period ends after it starts");
    }
    if (toMinutes(period.start) < ended) {
      throw refuse("overlap", "Two periods cannot overlap");
    }
    ended = endMinutes(period.end);
  }
  return sorted;
};

/* What a tank asks of a day of time ranges, as `build_ranges` refuses it.
 * Checked when saving and not at each edit : a day at the minimum already
 * goes under it while a range is being moved. See docs/decisions.md. */
export const checkRanges = (periods, { step = 1, minimum = 0 } = {}) => {
  let allowed = 0;
  for (const period of checkedPeriods(periods)) {
    const start = toMinutes(period.start);
    const end = endMinutes(period.end);
    if (start % step || end % step) {
      throw Object.assign(refuse("step", `Times go by steps of ${step} minutes`), {
        value: step,
      });
    }
    allowed += end - start;
  }
  if (!periods.length || allowed < minimum) {
    const hours = Math.max(minimum, step) / 60;
    throw Object.assign(
      refuse("dayMinimum", `A day needs ${hours} h of heating allowed at least`),
      { value: hours }
    );
  }
};

/* Change one period, or drop it when `change` is null ; a day may be left
 * with none, which is eco all day. */
export const writePeriod = (periods, index, change) => {
  const next = periods.map((period) => ({ ...period }));
  if (change === null) {
    next.splice(index, 1);
  } else {
    next[index] = { ...next[index], ...change };
  }
  return checkedPeriods(next);
};

/* A new period takes the middle half of the longest stretch the day leaves
 * in eco, on the half hour. */
export const addPeriod = (periods) => {
  if (periods.length >= MAX_PERIODS) {
    throw refuse("periodsFull", "A day holds three periods at most");
  }

  const sorted = checkedPeriods(periods);
  const bounds = [0, ...sorted.flatMap((p) => [toMinutes(p.start), endMinutes(p.end)]), 24 * 60];
  let widest = 0;
  let from = 0;
  for (let index = 0; index < bounds.length; index += 2) {
    const gap = bounds[index + 1] - bounds[index];
    if (gap > widest) {
      widest = gap;
      from = bounds[index];
    }
  }
  if (widest === 0) {
    throw refuse("noRoom", "The day is in comfort from end to end already");
  }
  const half = (minutes) => Math.round(minutes / 30) * 30;
  const start = Math.min(half(from + widest / 4), from + widest - 1);
  const end = Math.max(half(from + (widest * 3) / 4), start + 1);
  return checkedPeriods([
    ...sorted,
    { start: toClock(start), end: toClock(end % (24 * 60)) },
  ]);
};

export const escapeHtml = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (found) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[found]
  );

// The card's base in a browser, and something importable outside one : the
// pure helpers above are held to their rules by tests/test_schedule_card.mjs,
// which runs in node and has no DOM.
const CardBase = typeof HTMLElement === "undefined" ? class {} : HTMLElement;

class CozytouchScheduleCard extends CardBase {
  setConfig(config) {
    if (!config.entity) {
      throw new Error("cozytouch-schedule-card needs an `entity`");
    }
    this._config = { program: "heating", min: 5, max: 30, step: 0.5, ...config };
    this._days = null;
    this._language = null;
    this._open = false;
    this._dirty = new Set();
    this._status = "";
  }

  /* Rendering is driven by edits, not by state changes : a rebuild on every
   * poll would take the focus out of the field while somebody is typing. */
  set hass(hass) {
    const language = hass.language || "en";
    if (language !== this._language) {
      this._language = language;
      this._labels = dayNames(language);
      // Anything before the dash is a language Home Assistant offers and the
      // card does not : fr-CA falls back to fr before it falls back to en.
      this._t = STRINGS[language] || STRINGS[language.split("-")[0]] || STRINGS.en;
    }

    // The ranges a tank may heat in are edited as comfort periods are, in
    // words of their own.
    if (this._config.program === RANGES) this._t = { ...this._t, ...this._t.ranges };

    this._hass = hass;
    // Closed, the head is a clock : nothing is focused, so redrawing it on a
    // state update is what keeps it from going stale without a timer.
    if (this._days === null) this._load();
    else if (!this._open) this._render();
  }

  getCardSize() {
    return 8;
  }

  async _load() {
    this._days = {};
    try {
      const result = await this._hass.callWS({
        type: "call_service",
        domain: "cozytouch_cloud",
        service: "get_schedule",
        service_data: { program: this._config.program },
        target: { entity_id: this._config.entity },
        return_response: true,
      });
      const answer = result.response[this._config.entity];
      this._periods = answer.kind === "periods";
      this._readOnly = answer.writable !== true;
      this._limit = answer.limit || MAX_SLOTS;
      this._levels = answer.levels || [];
      this._rules = { step: answer.step, minimum: answer.day_minimum };
      this._followed = answer.followed !== false;
      this._days = (this._periods ? answer.periods : answer.days) || {};
    } catch (err) {
      this._status = `error|${this._say(err)}`;
    }
    this._render();
  }

  /* An error the card raised itself carries a code and is said in the
   * reader's language; anything from Home Assistant or the network is
   * repeated as it came. */
  _say(err) {
    const template = err.code && this._t[err.code];
    return template
      ? template.replace("%s", (err.value ?? this._limit).toLocaleString(this._language))
      : err.message || String(err);
  }

  _temperaturesInUse() {
    if (this._periods) return [];
    const seen = new Set();
    for (const slots of Object.values(this._days || {})) {
      for (const slot of slots) {
        if (slot.temperature !== null) seen.add(slot.temperature);
      }
    }
    return [...seen].sort((a, b) => a - b);
  }

  /* Blue where it is coldest, red where it is warmest, through sand rather
   * than through the spectrum, and across the setpoints the program actually
   * uses rather than the config's min and max. See docs/decisions.md. */
  _colour(temperature) {
    if (temperature === null || temperature === undefined) {
      return "var(--divider-color)";
    }

    const COLD = [124, 165, 214];
    const MID = [240, 213, 138];
    const WARM = [214, 106, 84];

    const used = this._temperaturesInUse();
    const low = Math.min(...used, temperature);
    const high = Math.max(...used, temperature);
    const ratio = high === low ? 0 : (temperature - low) / (high - low);

    const [from, to, t] =
      ratio < 0.5 ? [COLD, MID, ratio * 2] : [MID, WARM, (ratio - 0.5) * 2];
    const mix = from.map((v, i) => Math.round(v + (to[i] - v) * t));
    return `rgb(${mix.join(",")})`;
  }

  _apply(day, produce) {
    const before = JSON.stringify(this._days[day]);
    try {
      this._days[day] = produce(this._days[day]);
    } catch (err) {
      this._status = `warn|${this._say(err)}`;
      return this._render();
    }

    if (JSON.stringify(this._days[day]) !== before) this._dirty.add(day);
    this._status = "";
    this._render();
  }

  _checkDay(day) {
    try {
      checkRanges(this._days[day], this._rules);
    } catch (err) {
      throw new Error(`${this._labels[day]} : ${this._say(err)}`);
    }
  }

  async _save() {
    try {
      // Every day before the first write, so a refusal leaves none written.
      if (this._config.program === RANGES) {
        for (const day of this._dirty) this._checkDay(day);
      }
    } catch (err) {
      this._status = `warn|${this._say(err)}`;
      return this._render();
    }

    this._status = `busy|${this._t.writing}`;
    this._render();
    try {
      for (const day of this._dirty) {
        await this._hass.callService("cozytouch_cloud", "set_schedule", {
          entity_id: this._config.entity,
          program: this._config.program,
          days: [day],
          [this._periods ? "periods" : "slots"]: this._days[day],
        });
      }
      this._dirty.clear();
      this._status = `ok|${this._t.written}`;
    } catch (err) {
      this._status = `error|${this._say(err)}`;
    }
    this._render();
  }

  _render() {
    if (!this._shadow) this._shadow = this.attachShadow({ mode: "open" });

    const [kind, ...rest] = this._status.split("|");
    const message = rest.join("|");
    const days = DAYS.filter((day) => this._days[day]);
    const title =
      this._config.title || this._t[this._config.program] || this._config.program;
    const body =
      days.length === 0 ? this._empty(kind, message) : this._week(days, kind, message);

    this._shadow.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="head" id="head">
          <h2>${escapeHtml(title)}</h2>
          ${this._nowChip()}
          <span class="caret">${this._open ? "\u25B2" : "\u25BC"}</span>
        </div>
        ${this._open || this._dirty.size ? `<div class="week">${body}</div>` : ""}
      </ha-card>`;

    this._bind();
  }

  /* What the program holds at this minute, on today's day. Absent while the
   * card is still loading, or for a program the device reports without the
   * day we are in. */
  _nowChip() {
    const { day, minute } = nowInWeek();
    const slots = this._days?.[day];
    if (!slots) return "";
    if (this._periods) {
      const comfort = !this._followed || inPeriod(slots, minute);
      return `<div class="now" style="background:${
        comfort ? "rgb(214,106,84)" : "rgb(124,165,214)"
      }">
        <span class="at">${toClock(minute)}</span>
        <span>${comfort ? this._t.comfort : this._t.eco}</span>
      </div>`;
    }
    const temperature = inChargeAt(
      slots,
      minute,
      this._carriedInto(day)?.temperature ?? null
    );
    if (temperature === null) return "";
    return `<div class="now" style="background:${this._colour(temperature)}">
      <span class="at">${toClock(minute)}</span>
      <span>${escapeHtml(temperature.toLocaleString(this._language))}°</span>
    </div>`;
  }

  /* The slot the day before `day` ends on, which holds until `day`'s first. */
  _carriedInto(day) {
    if (this._periods) return null;
    const previous = this._days?.[DAYS[(DAYS.indexOf(day) + 6) % 7]];
    return previous?.length ? previous[previous.length - 1] : null;
  }

  /* What a slot asks for : a temperature to type, or one of the levels the
   * program answered when its slots carry a state. */
  _value(day, index, slot) {
    if (slot.state === undefined) {
      return `<input type="number" value="${escapeHtml(slot.temperature)}"
                 min="${escapeHtml(this._config.min)}"
                 max="${escapeHtml(this._config.max)}"
                 step="${escapeHtml(this._config.step)}"
                 data-day="${day}" data-index="${index}" data-field="temperature">
          <span class="unit">°</span>`;
    }
    const states = this._levels.map((level) => level.state);
    if (!states.includes(slot.state)) states.push(slot.state);
    const options = states.map((state) => {
      const level = this._levels.find((found) => found.state === state);
      const degrees =
        level && level.temperature !== null
          ? ` · ${level.temperature.toLocaleString(this._language)}°`
          : "";
      return `<option value="${escapeHtml(state)}" ${state === slot.state ? "selected" : ""}
                >${escapeHtml((this._t[state] || state) + degrees)}</option>`;
    });
    return `<select data-day="${day}" data-index="${index}" data-field="state"
              >${options.join("")}</select>`;
  }

  _empty(kind, message) {
    return `<div class="msg ${kind || ""}">${escapeHtml(
      message || this._t.loading
    )}</div>`;
  }

  _week(days, kind, message) {
    const pending = this._dirty.size;
    // The cloud refuses every write to a week of comfort periods : see
    // docs/decisions.md, *issue #236*.
    if (this._readOnly) {
      return `
        ${days.map((day) => this._row(day)).join("")}
        <div class="foot">
          <button class="action" id="reload">${this._t.reload}</button>
          <div class="msg">${this._t.readOnly}</div>
        </div>`;
    }
    const waiting = this._followed
      ? ""
      : `<div class="msg">${escapeHtml(this._t.notFollowed)}</div>`;
    return `
      ${waiting}
      ${days.map((day) => this._row(day)).join("")}
      <div class="foot">
        <button class="action" id="save" ${pending ? "" : "disabled"}>${
          this._t.save
        }${pending ? ` (${pending})` : ""}</button>
        <button class="action" id="reload">${this._t.reload}</button>
        <div class="msg ${kind || ""}">${escapeHtml(message || "")}</div>
      </div>`;
  }

  _periodRow(day) {
    const periods = this._days[day];
    const chips = periods
      .map((period, index) =>
        this._readOnly
          ? `<div class="slot period fixed">
          <span>${escapeHtml(period.start)}</span>
          <span class="unit">→</span>
          <span>${escapeHtml(period.end)}</span>
        </div>`
          : `<div class="slot period">
          <input type="time" value="${escapeHtml(period.start)}"
                 data-day="${day}" data-index="${index}" data-field="start">
          <span class="unit">→</span>
          <input type="time" value="${escapeHtml(period.end)}"
                 data-day="${day}" data-index="${index}" data-field="end">
          <button data-drop="${day}" data-index="${index}"
                  title="${this._t.removePeriod}">×</button>
        </div>`
      )
      .join("");

    const full = periods.length >= MAX_PERIODS;
    const add = this._readOnly
      ? ""
      : `<button class="add" data-add="${day}" ${full ? "disabled" : ""}
                title="${full ? this._t.periodsFull : this._t.addPeriod}"
                >+</button>`;
    return `<div class="day">
      <div class="name">${this._labels[day]}</div>
      <div class="slots">
        ${chips || `<div class="none">${this._t.noComfort}</div>`}
        ${add}
      </div>
    </div>`;
  }

  _row(day) {
    if (this._periods) return this._periodRow(day);
    const slots = this._days[day];
    const chips = slots
      .map((slot, index) => {
        // A day keeps one slot, so the last has no remove button rather
        // than a button that always refuses.
        const fixed = slots.length === 1;
        return `<div class="slot ${fixed ? "fixed" : ""}"
                  style="background:${this._colour(slot.temperature)}">
          <input type="time" value="${escapeHtml(slot.time)}"
                 data-day="${day}" data-index="${index}" data-field="time">
          ${this._value(day, index, slot)}
          ${
            fixed
              ? ""
              : `<button data-drop="${day}" data-index="${index}"
                   title="${this._t.remove}">×</button>`
          }
        </div>`;
      })
      .join("");

    const full = slots.length >= this._limit;
    return `<div class="day">
      <div class="name">${this._labels[day]}</div>
      <div class="slots">
        ${chips}
        <button class="add" data-add="${day}" ${full ? "disabled" : ""}
                title="${full ? this._t.full.replace("%s", this._limit) : this._t.add}"
                >+</button>
      </div>
    </div>`;
  }

  _bind() {
    const root = this._shadow;

    root.querySelectorAll("[data-field]").forEach((el) =>
      el.addEventListener("change", () => {
        const { day, index, field } = el.dataset;
        const value = field === "temperature" ? Number(el.value) : el.value;
        // An emptied time field parses as "", which would leave the day
        // without the slot the user is still editing.
        if (field !== "temperature" && !value) return this._render();
        const write = this._periods ? writePeriod : writeSlot;
        // A state comes with the temperature its level answered, which is
        // what the slot is coloured by.
        const level = this._levels.find((found) => found.state === value);
        const change =
          field === "state"
            ? { state: value, temperature: level ? level.temperature : null }
            : { [field]: value };
        this._apply(day, (held) => write(held, Number(index), change));
      })
    );

    root.querySelectorAll("[data-drop]").forEach((el) =>
      el.addEventListener("click", () =>
        this._apply(el.dataset.drop, (held) =>
          (this._periods ? writePeriod : writeSlot)(
            held,
            Number(el.dataset.index),
            null
          )
        )
      )
    );

    root.querySelectorAll("[data-add]").forEach((el) =>
      el.addEventListener("click", () =>
        this._apply(el.dataset.add, (held) =>
          this._periods
            ? addPeriod(held)
            : addSlot(held, this._carriedInto(el.dataset.add), this._limit)
        )
      )
    );

    root.getElementById("head").addEventListener("click", () => {
      this._open = !this._open;
      this._render();
    });

    root.getElementById("save")?.addEventListener("click", () => this._save());
    root.getElementById("reload")?.addEventListener("click", () => {
      this._days = null;
      this._dirty.clear();
      this._status = "";
      this.hass = this._hass;
    });
  }
}

// Guarded so the pure helpers above can be imported by node, which has
// neither a custom element registry nor a window.
if (typeof customElements !== "undefined") {
  customElements.define("cozytouch-schedule-card", CozytouchScheduleCard);

  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "cozytouch-schedule-card",
    name: "Cozytouch Schedule",
    description: "Edit a device's own weekly heating, cooling or hot water program",
  });
}
