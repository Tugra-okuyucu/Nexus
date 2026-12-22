// Nexus 0.1 • Ağa, saate, diske veya hesaba kendiliğinden erişmez.
(function(root) {
  "use strict";
  const sources = ["calendar", "mail", "github", "notes"];
  function validate(r) {
    if (!r || r.version !== 1 || typeof r.enabled !== "boolean" ||
        typeof r.id !== "string" || !/^[a-z0-9-]{1,64}$/.test(r.id) ||
        typeof r.goal !== "string" || !r.goal.trim() || r.goal.length > 500 ||
        r.action !== "private_summary" || r.recipient !== "self")
      throw Error("Rutin kimliği, amacı veya işlem türü geçersiz.");
    if (!Array.isArray(r.sources) || !r.sources.length ||
        !r.sources.every(x => sources.includes(x)) || new Set(r.sources).size !== r.sources.length)
      throw Error("Geçerli bir kaynak seçin.");
    if (!Array.isArray(r.days) || !r.days.length ||
        !r.days.every(x => Number.isInteger(x) && x >= 1 && x <= 7) ||
        typeof r.time !== "string" || !/^([01]\d|2[0-3]):[0-5]\d$/.test(r.time))
      throw Error("Gün ve saat seçin.");
    if (typeof r.timezone !== "string" || !r.timezone.trim()) throw Error("Saat dilimi eksik.");
    new Intl.DateTimeFormat("en", {timeZone:r.timezone});
    return r;
  }
  function plan(r, date) {
    validate(r);
    if (!r.enabled) return {state:"disabled"};
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone:r.timezone, year:"numeric",month:"2-digit",day:"2-digit",
      hour:"2-digit", minute:"2-digit",hourCycle:"h23"
    }).formatToParts(date);
    const v = Object.fromEntries(parts.map(p => [p.type,p.value]));
    const day = new Date(Date.UTC(+v.year, +v.month-1, +v.day)).getUTCDay() || 7;
    if (!r.days.includes(day) || v.hour+":"+v.minute !== r.time) return {state:"waiting"};
    return {state:"due",key:[r.id,v.year,v.month,v.day,r.time].join("/")};
  }
  // Host supplies trusted, scoped callbacks. No credentials belong in the routine.
  async function run(r, date, host) {
    const item = plan(r,date);
    if (item.state !== "due") return item;
    const request = Object.freeze({id:r.id, goal:r.goal, sources:Object.freeze([...r.sources]),
      action:r.action,recipient:r.recipient,timezone:r.timezone,days:Object.freeze([...r.days]),time:r.time});
    if (!host || typeof host.authorize !== "function" || await host.authorize(request) !== true)
      return {state:"blocked"};
    if (typeof host.claim !== "function" || typeof host.summarize !== "function" ||
        typeof host.deliverToSelf !== "function") return {state:"unconfigured"};
    if (await host.claim(item.key) !== true) return {state:"duplicate"};
    const missing = [], records = {};
    for (const name of request.sources) {
      try {
        const value = await host.read[name]();
        if (value == null) throw Error();
        records[name] = value;
      } catch { missing.push(name); }
    }
    if (missing.length === request.sources.length) return {state:"unavailable",missing};
    let result;
    try {
      result = await host.summarize({goal:request.goal,records,missing:[...missing]});
      if (typeof result !== "string" || !result.trim()) throw Error();
    } catch { return {state:"summary_failed",missing}; }
    const names = {calendar:"Takvim",mail:"E-posta",github:"GitHub",notes:"Notlar"};
    const notice = missing.length ? "Erişilemeyen kaynaklar — "+missing.map(x=>names[x]).join(", ")+".\n" : "";
    try {
      if (await host.deliverToSelf(notice+result,item.key) === true)
        return {state:missing.length?"partial":"delivered",missing};
    } catch { /* Do not retry an ambiguous delivery. */ }
    return {state:"unconfirmed",missing};
  }
  const api = Object.freeze({validate,plan,run});
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.NexusRoutines = api;
})(globalThis);
