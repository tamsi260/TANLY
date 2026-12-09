let res;
try {
  res = await eda.pcb_Drc.check(true, false, true);
} catch (e) {
  return JSON.stringify({ error: String(e && e.message || e) });
}
const arr = Array.isArray(res) ? res : [res];
let out = { type: typeof res, isArray: Array.isArray(res), count: arr.length, items: arr.slice(0, 200) };
return JSON.stringify(out);
