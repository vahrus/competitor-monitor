const $ = (id) => document.getElementById(id);

function setStatus(text, kind = "") {
  const el = $("status");
  el.className = `status ${kind}`.trim();
  el.textContent = text || "";
}

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function toTitleCaseKey(k) {
  const map = {
    strengths: "Сильные стороны",
    weaknesses: "Слабые стороны",
    unique_offers: "Уникальные предложения (УТП)",
    recommendations: "Рекомендации",
    description: "Описание",
    marketing_insights: "Маркетинговые инсайты",
    visual_style_score: "Оценка визуального стиля",
    visual_style_notes: "Заметки по стилю",
    page_title: "Заголовок страницы",
    extracted_text_preview: "Текст (превью)",
  };
  return map[k] || k;
}

function renderList(items) {
  const safe = (items || []).filter((x) => x !== null && x !== undefined).map((x) => String(x));
  if (!safe.length) return `<p class="out-p">—</p>`;
  return `<ul class="out-list">${safe.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
}

function renderValue(v, depth = 0) {
  if (v === null || v === undefined) return `<p class="out-p">—</p>`;
  if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") {
    return `<p class="out-p">${esc(v)}</p>`;
  }
  if (Array.isArray(v)) {
    return renderList(v.map((x) => (typeof x === "object" ? JSON.stringify(x) : x)));
  }
  if (typeof v === "object") {
    // Render object as key-value blocks (no JSON braces)
    const entries = Object.entries(v);
    if (!entries.length) return `<p class="out-p">—</p>`;
    const rows = entries
      .map(([k, vv]) => {
        const inner = depth >= 2 ? `<p class="out-p">${esc(String(vv))}</p>` : renderValue(vv, depth + 1);
        return `<div class="kv"><div class="k">${esc(toTitleCaseKey(k))}</div><div class="v">${inner}</div></div>`;
      })
      .join("");
    return `<div class="out-kv">${rows}</div>`;
  }
  return `<p class="out-p">${esc(String(v))}</p>`;
}

function renderResult(data) {
  if (!data || typeof data !== "object") {
    return `<p class="out-p">${esc(String(data ?? ""))}</p>`;
  }

  // /analyze_text
  if (data.analysis && typeof data.analysis === "object") {
    const a = data.analysis;
    return `
      <div class="out-title">Отчёт по конкурентному тексту</div>
      <div class="out-meta">Модель: ${esc(data.model || "—")}</div>
      <div class="out-section"><h3>Сильные стороны</h3>${renderList(a.strengths)}</div>
      <div class="out-section"><h3>Слабые стороны</h3>${renderList(a.weaknesses)}</div>
      <div class="out-section"><h3>Уникальные предложения (УТП)</h3>${renderList(a.unique_offers)}</div>
      <div class="out-section"><h3>Рекомендации по улучшению стратегии</h3>${renderList(a.recommendations)}</div>
    `;
  }

  // /analyze_image
  if (typeof data.description === "string" && "visual_style_score" in data) {
    return `
      <div class="out-title">Отчёт по изображению конкурента</div>
      <div class="out-meta">Модель: ${esc(data.model || "—")}</div>
      <div class="out-section"><h3>Описание изображения</h3>${renderValue(data.description)}</div>
      <div class="out-section"><h3>Маркетинговые инсайты</h3>${renderList(data.marketing_insights)}</div>
      <div class="out-section"><h3>Оценка визуального стиля</h3>
        <p class="out-p"><strong>${esc(data.visual_style_score)}</strong> / 10</p>
        ${Array.isArray(data.visual_style_notes) ? renderList(data.visual_style_notes) : ""}
      </div>
    `;
  }

  // /parse_demo
  if (data.insights && typeof data.insights === "object" && data.url) {
    return `
      <div class="out-title">Отчёт по сайту конкурента</div>
      <div class="out-meta">URL: ${esc(data.url)} • Модель: ${esc(data.model || "—")}</div>
      <div class="out-section"><h3>Заголовок страницы</h3>${renderValue(data.page_title || "—")}</div>
      <div class="out-section"><h3>Извлечённый текст (превью)</h3>${renderValue(data.extracted_text_preview || "—")}</div>
      <div class="out-section"><h3>Инсайты и рекомендации</h3>${renderValue(data.insights)}</div>
    `;
  }

  // /history or /health or fallback
  if (Array.isArray(data.items)) {
    const items = data.items.slice().reverse();
    const blocks = items
      .map((it, idx) => {
        const title = it?.endpoint ? `Запрос ${idx + 1}: ${it.endpoint}` : `Запрос ${idx + 1}`;
        // const meta = it?.ts ? `Время: ${it.ts}` : "";
        const meta = it?.ts? `Время: ${new Date(it.ts).toLocaleString('ru-RU')}`: "";
        return `
          <div class="out-section">
            <h3>${esc(title)}</h3>
            ${meta ? `<div class="out-meta">${esc(meta)}</div>` : ""}
            ${it?.result ? renderValue(it.result) : `<p class="out-p">—</p>`}
          </div>
        `;
      })
      .join("");
    return `<div class="out-title">История (последние 10)</div>${blocks || `<p class="out-p">Пока пусто.</p>`}`;
  }

  return `
    <div class="out-title">Результат</div>
    <div class="out-section">${renderValue(data)}</div>
  `;
}

function setOutput(obj) {
  const out = $("output");
  if (obj === null || obj === undefined || (typeof obj === "object" && !Object.keys(obj).length)) {
    out.innerHTML = `<p class="out-p">Пока нет результата. Запустите анализ.</p>`;
    return;
  }
  if (typeof obj === "string") {
    out.innerHTML = `<p class="out-p">${esc(obj)}</p>`;
    return;
  }
  out.innerHTML = renderResult(obj);
}

async function safeJson(resp) {
  const ct = resp.headers.get("content-type") || "";
  if (ct.includes("application/json")) return await resp.json();
  return { ok: false, detail: await resp.text() };
}

async function postJson(path, body) {
  const resp = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await safeJson(resp);
  if (!resp.ok) {
    const msg = data?.detail ? String(data.detail) : `HTTP ${resp.status}`;
    throw new Error(msg);
  }
  return data;
}

async function getJson(path) {
  const resp = await fetch(path);
  const data = await safeJson(resp);
  if (!resp.ok) {
    const msg = data?.detail ? String(data.detail) : `HTTP ${resp.status}`;
    throw new Error(msg);
  }
  return data;
}

async function analyzeText() {
  const text = $("textInput").value.trim();
  if (!text) {
    setStatus("Введите текст для анализа.", "err");
    return;
  }
  setStatus("Анализирую текст…", "");
  setOutput({});
  try {
    const data = await postJson("/analyze_text", { text });
    setOutput(data);
    setStatus("Готово.", "ok");
  } catch (e) {
    setStatus(`Ошибка: ${e.message}`, "err");
  }
}

async function analyzeImage() {
  const file = $("imageInput").files?.[0];
  const context = $("imageContext").value.trim();
  if (!file) {
    setStatus("Выберите изображение.", "err");
    return;
  }
  setStatus("Анализирую изображение…", "");
  setOutput({});
  try {
    const form = new FormData();
    form.append("file", file);
    if (context) form.append("context", context);

    const resp = await fetch("/analyze_image", { method: "POST", body: form });
    const data = await safeJson(resp);
    if (!resp.ok) {
      const msg = data?.detail ? String(data.detail) : `HTTP ${resp.status}`;
      throw new Error(msg);
    }

    setOutput(data);
    setStatus("Готово.", "ok");
  } catch (e) {
    setStatus(`Ошибка: ${e.message}`, "err");
  }
}

async function parseDemo() {
  const url = $("urlInput").value.trim();
  if (!url) {
    setStatus("Введите URL.", "err");
    return;
  }
  setStatus("Открываю страницу и анализирую…", "");
  setOutput({});
  try {
    const data = await postJson("/parse_demo", { url });
    setOutput(data);
    setStatus("Готово.", "ok");
  } catch (e) {
    setStatus(`Ошибка: ${e.message}`, "err");
  }
}

async function showHistory() {
  setStatus("Загружаю историю…", "");
  setOutput({});
  try {
    const data = await getJson("/history");
    setOutput(data);
    setStatus("Готово.", "ok");
  } catch (e) {
    setStatus(`Ошибка: ${e.message}`, "err");
  }
}

async function showHealth() {
  setStatus("Проверяю /health…", "");
  setOutput({});
  try {
    const data = await getJson("/health");
    setOutput(data);
    setStatus("OK.", "ok");
  } catch (e) {
    setStatus(`Ошибка: ${e.message}`, "err");
  }
}

function copyOutput() {
  const text = $("output").innerText || "";
  navigator.clipboard
    .writeText(text)
    .then(() => setStatus("Скопировано в буфер.", "ok"))
    .catch(() => setStatus("Не удалось скопировать.", "err"));
}

function clearOutput() {
  setOutput({});
  setStatus("");
}

function bind() {
  $("btnAnalyzeText").addEventListener("click", analyzeText);
  $("btnClearText").addEventListener("click", () => {
    $("textInput").value = "";
    setStatus("");
  });
  $("btnAnalyzeImage").addEventListener("click", analyzeImage);
  $("btnParse").addEventListener("click", parseDemo);
  $("btnHistory").addEventListener("click", showHistory);
  $("btnHealth").addEventListener("click", showHealth);
  $("btnCopy").addEventListener("click", copyOutput);
  $("btnClear").addEventListener("click", clearOutput);
}

bind();
setOutput({});

