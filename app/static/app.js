const $ = (id) => document.getElementById(id);
const HEADLINE = { yok: "Bu uçuş için tazminat hakkın yok", kapsam_disi: "Bu yönetmelik bu durumu kapsamıyor", eksik: "Bir bilgi eksik" };
const NO_EVENT = "Tazminat hesaplanacak bir olay bulamadım";
const NUMBERS = ["gecikme_saat", "bildirim_gun"];
const IS_QUESTION = /\?|m[ıiuü](y[ıiuü][mz])?(?!\p{L})|(?<!\p{L})(ne|nasıl|nasil|kim|kaç|kac|nerede|neden|niye|hangi)(?!\p{L})/iu;
const CHOICES = {
  havayolu: [["turk", "Evet, Türk"], ["yabanci", "Hayır, yabancı"]],
  neden: [["teknik_operasyonel", "Uçakta yer kalmamıştı"], ["yolcu_kaynakli", "Geç kaldım ya da belgem eksikti"], ["olaganustu", "Güvenlik ya da sağlık sebebiyle"]],
};

let story = "";
let facts = null;
let turn = 0; // an answer that belongs to an older story is thrown away

async function post(path, body) {
  let reply;
  try {
    reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch {
    throw new Error("Uygulamaya ulaşılamıyor. Sunucu çalışıyor mu?");
  }
  const data = await reply.json().catch(() => ({}));
  if (!reply.ok) throw new Error(data.error || "Bir sorun çıktı, tekrar dener misin?");
  return data;
}

/** Run the work of one button: it is off while the work runs, errors go to the error line. */
async function busy(button, label, work) {
  const before = button.textContent;
  button.disabled = true;
  button.textContent = label;
  $("error").hidden = true;
  try {
    await work();
  } catch (error) {
    $("error").textContent = error.message;
    $("error").hidden = false;
  } finally {
    button.disabled = false;
    button.textContent = before;
  }
}

const onSubmit = (id, work) => $(id).addEventListener("submit", (e) => {
  e.preventDefault();
  work(e.submitter ?? e.target.querySelector("button"));
});

/** "4,5" -> 4.5, empty -> null */
function toNumber(text) {
  if (!text.trim()) return null;
  const n = Number(text.trim().replace(",", "."));
  if (Number.isNaN(n)) throw new Error("Bu alana yalnız sayı yaz, örneğin 4,5.");
  return n;
}

/** `reply` is there when the text was not about an event: the regulation may still have an answer. */
function show(data, reply = null) {
  facts = data.facts;
  const r = data.result;
  const missing = r.durum === "eksik";
  turn++;
  $("result").hidden = false;
  $("answer").textContent = r.durum === "var" ? `${r.tutar} avro tazminat alabilirsin` : facts.olay === "diger" ? NO_EVENT : HEADLINE[r.durum];
  $("missing").hidden = !missing;
  $("write").hidden = r.durum !== "var";
  $("petition").hidden = true;
  $("explanation").textContent = missing ? "" : r.gerekce;
  $("source").textContent = "";
  $("facts").hidden = facts.olay === "diger";
  $("why").hidden = missing || facts.olay === "diger";
  listFacts(r);
  edit(false);
  if (reply?.madde) {
    $("answer").textContent = "Yönetmelikteki cevap";
    write(reply, $("explanation"), $("source"));
  } else if (missing) ask(r);
  else if (r.tutar || r.haklar.length) explain();
}

/** An answer from the regulation and the rule it rests on. */
function write({ cevap, madde, kural }, answer, source) {
  answer.textContent = cevap;
  source.textContent = madde ? `Dayanağı, madde ${madde} (${ARTICLE_TITLES[madde]}): ${kural}` : "";
}

const choice = (field) => $(field).querySelector(`[value="${facts[field]}"]`).textContent;

/** What the model understood, one line for each fact, and what the result rests on. */
function listFacts(r) {
  const none = "yazmamışsın", { olay, bildirim_gun } = facts;
  rows("known", [
    ["Ne oldu", choice("olay")],
    ["Nereden", facts.kalkis ?? none],
    ["Nereye", facts.varis ?? none],
    (olay === "gecikme" || r.gecikme) && ["Varışta gecikme", r.gecikme ?? none],
    olay === "iptal" && ["İptal haberi", bildirim_gun === null ? none : bildirim_gun ? `${bildirim_gun} gün önce` : "aynı gün"],
    olay !== "diger" && ["Sebep", choice("neden")],
    facts.havayolu !== "belirtilmedi" && ["Havayolu", choice("havayolu")],
  ]);
  rows("basis", [
    ["Gerekçe", r.gerekce],
    r.mesafe_km && ["Mesafe", `${r.mesafe_km.toLocaleString("tr")} km`],
    r.haklar.length && ["Diğer hakların", r.haklar.join(", ")],
    r.sarta_bagli && ["Dikkat", "Havayolu olağanüstü bir sebep kanıtlarsa tazminat ödemez."],
    r.maddeler.length && ["Maddeler", r.maddeler.map((n) => `${n}. ${ARTICLE_TITLES[n]}`).join(", ")],
  ]);
}

function rows(id, pairs) {
  $(id).replaceChildren(...pairs.filter(Boolean).flatMap(([name, value]) => {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = name;
    dd.textContent = value;
    return [dt, dd];
  }));
}

/** Ask for the one fact that is missing: with buttons when there are only a few answers. */
function ask(r) {
  const choices = CHOICES[r.alan] ?? [], input = $("missing-input");
  $("missing-label").textContent = r.soru;
  input.hidden = $("missing-send").hidden = choices.length > 0;
  $("missing-choices").replaceChildren(...choices.map(([value, text]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.addEventListener("click", () => busy(button, text, () => recheck({ [r.alan]: value })));
    return button;
  }));
  input.value = "";
  input.required = !choices.length;
  input.dataset.field = r.alan;
  if (["kalkis", "varis"].includes(r.alan)) input.setAttribute("list", "cities");
  else input.removeAttribute("list");
  if (!choices.length) input.focus();
}

/** The reason written by code is on the page at once. The model's own words replace it when they arrive. */
async function explain() {
  const mine = turn;
  const reply = await post("/api/explain", { facts }).catch(() => null);
  if (reply && mine === turn) $("explanation").textContent = reply.text;
}

function edit(open) {
  $("known").hidden = open;
  $("fields").hidden = !open;
  $("fix").textContent = open ? "Vazgeç" : "Yanlış varsa düzelt";
  if (!open) return;
  for (const field of $("facts").querySelectorAll("[name]")) {
    const value = facts[field.name] ?? "";
    field.value = typeof value === "number" ? String(Math.round(value * 100) / 100).replace(".", ",") : value;
  }
}

/** Calculate again without the model. A corrected delay replaces the landing times, or they would win. */
async function recheck(values) {
  const next = { ...facts, ...values };
  if ("gecikme_saat" in values) next.planlanan_varis = next.gerceklesen_varis = null;
  show(await post("/api/recheck", { facts: next }));
}

onSubmit("story-form", (button) => busy(button, "Hesaplanıyor…", async () => {
  story = $("story").value;
  $("result").hidden = true;
  const data = await post("/api/check", { story });
  const isQuestion = data.facts.olay === "diger" && IS_QUESTION.test(story);
  show(data, isQuestion ? await post("/api/ask", { question: story }) : null);
  $("result").scrollIntoView({ block: "nearest" });
}));

document.querySelectorAll("[data-story]").forEach((link) => link.addEventListener("click", (e) => {
  e.preventDefault();
  $("story").value = link.dataset.story;
  $("story-form").requestSubmit();
}));

onSubmit("missing", (button) => busy(button, "Hesaplanıyor…", () => {
  const { value, dataset } = $("missing-input");
  return recheck({ [dataset.field]: NUMBERS.includes(dataset.field) ? toNumber(value) : value.trim() });
}));

$("fix").addEventListener("click", () => edit($("fields").hidden));
onSubmit("facts", (button) => busy(button, "Hesaplanıyor…", () => {
  const form = Object.fromEntries(new FormData($("facts")));
  return recheck({ ...form, kalkis: form.kalkis.trim() || null, varis: form.varis.trim() || null,
    gecikme_saat: toNumber(form.gecikme_saat), bildirim_gun: toNumber(form.bildirim_gun) });
}));

$("write").addEventListener("click", (e) => busy(e.target, "Yazılıyor…", async () => {
  const mine = turn;
  const { text } = await post("/api/petition", { story, facts });
  if (mine !== turn) return;
  $("petition-text").value = text;
  $("petition").hidden = false;
  $("petition").scrollIntoView({ block: "nearest" });
}));

$("copy").addEventListener("click", async (e) => {
  try {
    await navigator.clipboard.writeText($("petition-text").value);
  } catch {
    $("petition-text").select();
    document.execCommand("copy");
  }
  e.target.textContent = "Kopyalandı";
  setTimeout(() => (e.target.textContent = "Kopyala"), 1800);
});

onSubmit("ask", (button) => busy(button, "Aranıyor…", async () => {
  $("reply").hidden = true;
  write(await post("/api/ask", { question: $("question").value }), ...$("reply").children);
  $("reply").hidden = false;
}));
