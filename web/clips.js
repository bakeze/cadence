/* Atelier de clips viraux.
 *
 * Quatre étapes, dans l'ordre : récupérer la vidéo, régler l'analyse, trier les
 * passages trouvés, programmer les clips. Chaque opération longue côté serveur
 * est un « job » que l'on suit en interrogeant /api/jobs/<id>.
 */

(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const state = {
    studio: null,
    source: null,
    moments: [],
    children: [],
    preset: "auto",
    limit: 8,
    keywords: "",
    mode: "auto",
    picked: new Set(),
    polling: null,
  };

  /* ===================================================================== API */

  async function api(path, options = {}) {
    const response = await fetch(path, {
      headers: options.body instanceof FormData ? {} : { "Content-Type": "application/json" },
      ...options,
    });
    let payload = {};
    try {
      payload = await response.json();
    } catch {
      /* réponse vide */
    }
    if (!response.ok) throw new Error(payload.error || `Erreur ${response.status}`);
    return payload;
  }

  /** Suit un job jusqu'à sa fin, en rafraîchissant une barre de progression. */
  function follow(job, bar, onDone) {
    stopFollowing();
    showProgress(bar, job);

    state.polling = setInterval(async () => {
      let current;
      try {
        current = (await api(`/api/jobs/${job.id}`)).job;
      } catch (error) {
        stopFollowing();
        hideProgress(bar);
        toast(error.message, "err");
        return;
      }
      showProgress(bar, current);
      if (current.status === "done") {
        stopFollowing();
        hideProgress(bar);
        onDone(current);
      } else if (current.status === "error") {
        stopFollowing();
        hideProgress(bar);
        note(bar.dataset.note, current.error || current.message, "err");
      }
    }, 900);
  }

  function stopFollowing() {
    if (state.polling) clearInterval(state.polling);
    state.polling = null;
  }

  function showProgress(bar, job) {
    bar.hidden = false;
    $("i", bar).style.width = `${Math.max(2, job.progress)}%`;
    $(".what", bar).textContent = job.message || "…";
    $("b", bar).textContent = `${Math.round(job.progress)} %`;
  }

  function hideProgress(bar) {
    bar.hidden = true;
  }

  /* ================================================================ affichage */

  function toast(message, kind = "") {
    const element = $("#toast");
    element.textContent = message;
    element.className = `toast show ${kind}`;
    clearTimeout(element._timer);
    element._timer = setTimeout(() => {
      element.className = "toast";
    }, 5200);
  }

  function note(id, html, kind = "") {
    const element = document.getElementById(id);
    if (!element) return;
    if (!html) {
      element.hidden = true;
      return;
    }
    element.hidden = false;
    element.className = `note ${kind}`;
    element.innerHTML = html;
  }

  const clock = (seconds) => {
    const total = Math.max(0, Math.round(seconds));
    const minutes = Math.floor(total / 60);
    return `${minutes}:${String(total % 60).padStart(2, "0")}`;
  };

  const length = (seconds) => {
    const total = Math.round(seconds);
    if (total < 60) return `${total} s`;
    return `${Math.floor(total / 60)} min ${String(total % 60).padStart(2, "0")}`;
  };

  /** Vert au-delà de 70, ambre à partir de 50, gris en dessous. */
  const tone = (score) => (score >= 70 ? "#22c55e" : score >= 50 ? "#f59e0b" : "#8d8d8d");

  const escape = (text) =>
    String(text ?? "").replace(/[&<>"']/g, (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

  /* ============================================================ étape 1 : lien */

  async function probe() {
    const url = $("#url").value.trim();
    if (!url) return;
    note("note1", "");
    const button = $("#btn-probe");
    button.disabled = true;
    button.innerHTML = '<span class="spin"></span>Lecture…';
    try {
      const { info } = await api("/api/clips/probe", {
        method: "POST",
        body: JSON.stringify({ url }),
      });
      const box = $("#link-preview");
      box.hidden = false;
      box.innerHTML = `
        ${info.thumbnail ? `<img src="${escape(info.thumbnail)}" alt="">` : ""}
        <div class="meta">
          <h3>${escape(info.title || "Vidéo")}</h3>
          <p>${escape(info.uploader || "")}${info.uploader && info.duration ? " · " : ""}${
        info.duration ? length(info.duration) : ""
      }${info.extractor ? ` · ${escape(info.extractor)}` : ""}</p>
        </div>`;
      $("#btn-fetch").hidden = false;
      if (info.duration && info.duration < 45) {
        note("note1", "Cette vidéo est très courte : elle ne donnera probablement qu'un seul passage.", "warn");
      }
    } catch (error) {
      $("#link-preview").hidden = true;
      $("#btn-fetch").hidden = true;
      note("note1", escape(error.message), "err");
    } finally {
      button.disabled = false;
      button.textContent = "Vérifier le lien";
    }
  }

  async function fetchVideo() {
    const url = $("#url").value.trim();
    if (!url) return;
    note("note1", "");
    $("#btn-fetch").disabled = true;
    $("#btn-probe").disabled = true;
    try {
      const { job } = await api("/api/clips/import", {
        method: "POST",
        body: JSON.stringify({ url }),
      });
      follow(job, $("#prog1"), (done) => {
        adopt(done.result.project);
        toast("Vidéo récupérée.", "ok");
      });
    } catch (error) {
      note("note1", escape(error.message), "err");
    } finally {
      $("#btn-fetch").disabled = false;
      $("#btn-probe").disabled = false;
    }
  }

  async function uploadFile(file) {
    if (!file) return;
    note("note1", "");
    const form = new FormData();
    form.append("video", file);
    $("#prog1").hidden = false;
    $(".what", $("#prog1")).textContent = "Envoi du fichier…";
    $("i", $("#prog1")).style.width = "20%";
    try {
      const { project } = await api("/api/projects", { method: "POST", body: form });
      hideProgress($("#prog1"));
      adopt(project);
      toast("Vidéo importée.", "ok");
    } catch (error) {
      hideProgress($("#prog1"));
      note("note1", escape(error.message), "err");
    }
  }

  /** Une vidéo source est en place : on ouvre l'étape des réglages. */
  async function adopt(project) {
    state.source = project;
    state.moments = [];
    state.children = [];
    state.picked.clear();
    history.replaceState({}, "", `${location.pathname}?p=${encodeURIComponent(project.id)}`);

    $("#step1").classList.add("done");
    $("#link-preview").hidden = false;
    $("#link-preview").innerHTML = `
      <img src="${escape(project.thumbnail_url)}" alt="">
      <div class="meta">
        <h3>${escape(project.name)}</h3>
        <p>${project.width}×${project.height} · ${length(project.duration)}${
      project.source_url ? ` · <a class="mini" style="padding:2px 6px" href="${escape(project.source_url)}" target="_blank" rel="noopener">voir l'original</a>` : ""
    }</p>
      </div>`;
    $("#btn-fetch").hidden = true;

    const hasCues = project.cue_count > 0;
    $("#transcribe-fields").hidden = hasCues;
    note(
      "note2",
      hasCues
        ? `Cette vidéo est déjà transcrite (${project.cue_count} sous-titres) : l'analyse part directement du texte.`
        : "",
      "ok",
    );

    unlock("step2");
    if (hasCues) await loadClips();
    $("#step2").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function unlock(id) {
    const step = document.getElementById(id);
    step.hidden = false;
    step.classList.remove("locked");
    step.classList.add("active");
  }

  /* ======================================================== étape 2 : analyse */

  async function analyze() {
    if (!state.source) return;
    note("note2", "");
    const button = $("#btn-analyze");
    button.disabled = true;
    try {
      const { job } = await api(`/api/projects/${state.source.id}/analyze`, {
        method: "POST",
        body: JSON.stringify({
          preset: state.preset,
          limit: Number($("#limit").value) || 8,
          keywords: $("#keywords").value.trim(),
          language: $("#language").value,
          model: $("#model").value,
        }),
      });
      follow(job, $("#prog2"), async (done) => {
        $("#step2").classList.add("done");
        await loadClips();
        toast(done.message, "ok");
        $("#step3").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    } catch (error) {
      note("note2", escape(error.message), "err");
    } finally {
      button.disabled = false;
    }
  }

  /* ==================================================== étape 3 : les passages */

  async function loadClips() {
    const data = await api(`/api/projects/${state.source.id}/clips`);
    state.moments = data.clips || [];
    state.children = data.children || [];
    state.source = { ...state.source, ...data.project };
    if (data.preset) {
      state.preset = data.preset;
      $$(".chip[data-preset]").forEach((chip) =>
        chip.setAttribute("aria-pressed", String(chip.dataset.preset === state.preset)));
    }
    if (data.keywords) $("#keywords").value = data.keywords;
    renderMoments();
    renderChildren();
  }

  function renderMoments() {
    const host = $("#moments");
    if (!state.moments.length) {
      $("#step3").hidden = true;
      return;
    }
    unlock("step3");

    const chosen = state.moments.filter((moment) => moment.selected).length;
    $("#moment-count").textContent =
      `${state.moments.length} passage${state.moments.length > 1 ? "s" : ""} trouvé${
        state.moments.length > 1 ? "s" : ""} · ${chosen} retenu${chosen > 1 ? "s" : ""}`;
    $("#btn-build").textContent = `Créer ${chosen} clip${chosen > 1 ? "s" : ""}`;
    $("#btn-build").disabled = chosen === 0;

    host.innerHTML = state.moments
      .map((moment) => {
        const colour = tone(moment.score);
        const circumference = 2 * Math.PI * 32;
        const dash = (circumference * moment.score) / 99;
        const subs = [
          ["accroche", moment.scores.hook],
          ["rythme", moment.scores.flow],
          ["valeur", moment.scores.value],
          ["sujet", moment.scores.trend],
        ];
        return `
        <article class="moment ${moment.selected ? "picked" : ""}" data-id="${moment.id}">
          <div class="ring" style="--tone:${colour}">
            <svg viewBox="0 0 78 78" aria-hidden="true">
              <circle class="track" cx="39" cy="39" r="32"></circle>
              <circle class="value" cx="39" cy="39" r="32"
                      stroke-dasharray="${circumference.toFixed(1)}"
                      stroke-dashoffset="${(circumference - dash).toFixed(1)}"></circle>
            </svg>
            <b>${moment.score}</b>
            <em>viralité</em>
          </div>
          <div class="main">
            <div class="row1">
              <label class="pick">
                <input type="checkbox" ${moment.selected ? "checked" : ""} data-act="pick">
              </label>
              <input class="title" value="${escape(moment.title)}" data-act="title"
                     aria-label="Titre du clip" maxlength="95">
            </div>
            <div class="stamps">
              <span>${clock(moment.start)} → ${clock(moment.end)}</span>
              <span>${moment.duration.toFixed(1)} s</span>
              ${moment.engine === "claude" ? '<span class="via">noté par Claude</span>' : ""}
            </div>
            <div class="subs">
              ${subs
                .map(
                  ([label, value]) => `
                <div>
                  <span>${label}<i>${value}</i></span>
                  <u><b style="width:${value}%;background:${value >= 65 ? colour : "#5d5d7a"}"></b></u>
                </div>`,
                )
                .join("")}
            </div>
            ${moment.reason ? `<p class="why">${escape(moment.reason)}</p>` : ""}
            <p class="quote" data-act="expand" title="Cliquez pour tout lire">${escape(moment.text)}</p>
            <input class="tags" value="${escape((moment.hashtags || []).map((t) => `#${t}`).join(" "))}"
                   data-act="tags" aria-label="Hashtags">
            <div class="tools">
              <button class="mini" data-act="play">▶ Revoir ce passage</button>
            </div>
          </div>
        </article>`;
      })
      .join("");
  }

  function momentFor(element) {
    const id = element.closest(".moment")?.dataset.id;
    return state.moments.find((moment) => moment.id === id);
  }

  async function patchMoment(moment, changes) {
    try {
      const { clip } = await api(`/api/projects/${state.source.id}/clips/${moment.id}`, {
        method: "PATCH",
        body: JSON.stringify(changes),
      });
      Object.assign(moment, clip);
    } catch (error) {
      toast(error.message, "err");
    }
  }

  function onMomentsClick(event) {
    const action = event.target.dataset.act;
    const moment = momentFor(event.target);
    if (!moment) return;

    if (action === "pick") {
      moment.selected = event.target.checked;
      event.target.closest(".moment").classList.toggle("picked", moment.selected);
      const chosen = state.moments.filter((item) => item.selected).length;
      $("#btn-build").textContent = `Créer ${chosen} clip${chosen > 1 ? "s" : ""}`;
      $("#btn-build").disabled = chosen === 0;
      $("#moment-count").textContent =
        `${state.moments.length} passage${state.moments.length > 1 ? "s" : ""} trouvé${
          state.moments.length > 1 ? "s" : ""} · ${chosen} retenu${chosen > 1 ? "s" : ""}`;
      patchMoment(moment, { selected: moment.selected });
    } else if (action === "expand") {
      event.target.classList.toggle("open");
    } else if (action === "play") {
      playRange(moment);
    }
  }

  function onMomentsChange(event) {
    const action = event.target.dataset.act;
    const moment = momentFor(event.target);
    if (!moment) return;
    if (action === "title") {
      patchMoment(moment, { title: event.target.value });
    } else if (action === "tags") {
      patchMoment(moment, { hashtags: event.target.value });
    }
  }

  /** Lit le passage dans la vidéo source, pour vérifier la coupe avant de monter. */
  function playRange(moment) {
    // L'image n'est peut-être pas encore descendue : elle arrive en fond
    // pendant que l'on trie les passages.
    const fetching = state.source?.video;
    if (fetching && fetching.state !== "ready") {
      toast(
        fetching.state === "error"
          ? `Image indisponible : ${fetching.message}`
          : `L'image finit d'arriver (${Math.round(fetching.progress)} %) — réessayez dans un instant.`,
        fetching.state === "error" ? "err" : "",
      );
      return;
    }
    const box = $("#scrub");
    const video = $("#scrub video");
    box.hidden = false;
    $("#scrub p").textContent =
      `${escape(moment.title)} — de ${clock(moment.start)} à ${clock(moment.end)}`;
    if (video.dataset.src !== state.source.video_url) {
      video.src = state.source.video_url;
      video.dataset.src = state.source.video_url;
    }
    const stopAt = moment.end;
    video.currentTime = moment.start;
    video.play().catch(() => {});
    clearInterval(video._watch);
    video._watch = setInterval(() => {
      if (video.currentTime >= stopAt) {
        video.pause();
        clearInterval(video._watch);
      }
    }, 120);
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function refine() {
    const button = $("#btn-refine");
    button.disabled = true;
    button.innerHTML = '<span class="spin"></span>Claude relit…';
    note("note3", "");
    try {
      const { job } = await api(`/api/projects/${state.source.id}/clips/refine`, { method: "POST" });
      follow(job, $("#prog3"), async (done) => {
        await loadClips();
        toast(done.message, "ok");
      });
    } catch (error) {
      note("note3", escape(error.message), "err");
    } finally {
      button.disabled = false;
      button.textContent = "Affiner avec l'IA";
    }
  }

  async function build() {
    const ids = state.moments.filter((moment) => moment.selected).map((moment) => moment.id);
    if (!ids.length) return;
    note("note3", "");
    $("#btn-build").disabled = true;
    try {
      const { job } = await api(`/api/projects/${state.source.id}/clips/build`, {
        method: "POST",
        body: JSON.stringify({ ids, reframe: state.mode }),
      });
      follow(job, $("#prog3"), async (done) => {
        await loadClips();
        toast(done.message, "ok");
        if (done.result.failed?.length) {
          note(
            "note3",
            `${done.result.failed.length} passage(s) n'ont pas pu être découpés : ` +
              done.result.failed.map((item) => escape(item.error)).join(" · "),
            "warn",
          );
        }
        $("#step4").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    } catch (error) {
      note("note3", escape(error.message), "err");
      $("#btn-build").disabled = false;
    }
  }

  /* ================================================= étape 4 : programmation */

  function renderChildren() {
    const host = $("#clips");
    if (!state.children.length) {
      $("#step4").hidden = true;
      return;
    }
    unlock("step4");

    state.children.forEach((child) => state.picked.add(child.id));
    host.innerHTML = state.children
      .map((child) => {
        const meta = child.clip_meta || {};
        const score = meta.score ?? 0;
        return `
        <article class="clipcard ${state.picked.has(child.id) ? "picked" : ""}" data-id="${child.id}"
                 style="--tone:${tone(score)}">
          <div class="thumb" data-act="play-clip" title="Lire le clip">
            <img src="${escape(child.thumbnail_url)}" alt="" loading="lazy">
            <span class="badge">${score}</span>
            <input type="checkbox" ${state.picked.has(child.id) ? "checked" : ""}
                   aria-label="Programmer ce clip">
            <span class="dur">${child.duration.toFixed(0)} s</span>
            <span class="play" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg>
            </span>
          </div>
          <div class="info">
            <h4>${escape(meta.title || child.name)}</h4>
            <div class="sub">${child.width}×${child.height} · ${child.cue_count} sous-titres${
          meta.reframe_detail ? `<br>${escape(meta.reframe_detail)}` : ""
        }${meta.published_to_queue ? "<br>déjà dans la file" : ""}</div>
            <div class="links">
              <button data-act="play-clip" type="button">▶ Voir</button>
              <a href="${escape(child.editor_url)}" target="_blank" rel="noopener">Éditer</a>
            </div>
          </div>
        </article>`;
      })
      .join("");
    refreshSendButton();
    setDefaultDate();
  }

  function refreshSendButton() {
    const count = state.picked.size;
    const button = $("#btn-send");
    button.textContent = `Programmer ${count} clip${count > 1 ? "s" : ""} sur YouTube`;
    button.disabled = count === 0 || !state.studio?.publish?.ready;
    describeRhythm();
  }

  function setDefaultDate() {
    const field = $("#start-date");
    if (field.value) return;
    const slot = state.studio?.publish?.next_slot;
    const when = slot ? new Date(slot) : new Date(Date.now() + 86400000);
    field.value = when.toISOString().slice(0, 10);
    const publish = state.studio?.publish;
    if (publish?.post_hour != null) {
      $("#start-time").value =
        `${String(publish.post_hour).padStart(2, "0")}:${String(publish.post_minute).padStart(2, "0")}`;
    }
    if (publish?.interval_days) $("#interval").value = publish.interval_days;
    describeRhythm();
  }

  /** Heures de publication d'une journée, en minutes depuis minuit.
   *
   * Reprend la règle de `publish.day_offsets` : les clips d'une journée
   * s'étalent jusqu'à 21 h, sans jamais se suivre à moins d'une demi-heure.
   * L'aperçu doit annoncer exactement ce que le serveur programmera.
   */
  function dayTimes(perDay, startMinutes) {
    if (perDay <= 1) return [startMinutes];
    const room = 21 * 60 - startMinutes;
    const gap = room > 0 ? Math.max(30, Math.floor(room / (perDay - 1))) : 30;
    return Array.from({ length: perDay }, (_, index) => startMinutes + gap * index);
  }

  const clockFace = (minutes) =>
    `${String(Math.floor(minutes / 60) % 24).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

  /** Phrase l'effet des réglages de rythme, et la durée que le lot occupera. */
  function describeRhythm() {
    const perDay = Number($("#per-day").value) || 1;
    const interval = Number($("#interval").value) || 1;
    const [hour, minute] = ($("#start-time").value || "08:30").split(":").map(Number);
    const times = dayTimes(perDay, (hour || 0) * 60 + (minute || 0)).map(clockFace);

    const rate = perDay > 1 ? `${perDay} clips` : "1 clip";
    const pace = interval > 1 ? `tous les ${interval} jours` : "par jour";
    let text = `<b>${rate} ${pace}</b>, à ${times.join(", ").replace(/, ([^,]*)$/, " et $1")}.`;

    // L'étalement ne se dit qu'à partir de deux clips : pour un seul, il vaut
    // toujours un jour et la phrase n'apprend rien.
    const count = state.picked.size;
    if (count > 1) {
      const span = (Math.ceil(count / perDay) - 1) * interval + 1;
      text += ` Les ${count} clips sélectionnés s'étalent sur ${span} jour${span > 1 ? "s" : ""}.`;
    }
    $("#rhythm").innerHTML = text;
  }

  /** Ouvre le clip produit dans un lecteur, au format vertical. */
  function playClip(id) {
    const child = state.children.find((item) => item.id === id);
    if (!child) return;
    const meta = child.clip_meta || {};
    const box = $("#player");
    const video = $("#player video");
    // L'export fini s'il existe, sinon le clip recadré sans sous-titres.
    const finished = child.exported && child.last_export;
    video.src = finished ? child.last_export : child.video_url;
    video.poster = child.thumbnail_url;
    $("#player h3").textContent = meta.title || child.name;
    $("#player .state").textContent = finished
      ? "Export final, sous-titres incrustés"
      : "Clip recadré — les sous-titres sont incrustés à l'export";
    box.hidden = false;
    video.play().catch(() => {});
    box.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function onClipsAction(event) {
    const action = event.target.closest("[data-act]")?.dataset.act;
    if (action !== "play-clip") return;
    const card = event.target.closest(".clipcard");
    if (card) playClip(card.dataset.id);
  }

  function onClipsClick(event) {
    if (event.target.type !== "checkbox") return;
    const card = event.target.closest(".clipcard");
    const id = card.dataset.id;
    if (event.target.checked) state.picked.add(id);
    else state.picked.delete(id);
    card.classList.toggle("picked", event.target.checked);
    refreshSendButton();
  }

  async function send() {
    const ids = [...state.picked];
    if (!ids.length) return;
    note("note4", "");
    $("#btn-send").disabled = true;
    const [hour, minute] = ($("#start-time").value || "08:30").split(":").map(Number);
    try {
      const { job } = await api("/api/clips/publish", {
        method: "POST",
        body: JSON.stringify({
          ids,
          start: $("#start-date").value || null,
          hour,
          minute,
          interval_days: Number($("#interval").value) || 1,
          per_day: Number($("#per-day").value) || 1,
        }),
      });
      follow(job, $("#prog4"), async (done) => {
        const outcome = done.result || {};
        const plan = $("#plan");
        plan.hidden = false;
        plan.innerHTML = (outcome.sent || [])
          .map(
            (item) => `<div>
              <time>${new Date(item.publish_at).toLocaleString("fr-FR", {
                weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
              })}</time>
              <strong>${escape(item.title)}</strong>
            </div>`,
          )
          .join("");
        const connected = outcome.connected;
        note(
          "note4",
          connected
            ? `Les clips sont dans la file de YouTube Automate. Ouvrez <a class="mini" style="padding:2px 6px" href="${escape(outcome.url)}" target="_blank" rel="noopener">son interface</a> et cliquez sur <b>Envoyer</b> : YouTube les publiera tout seul aux dates prévues.`
            : `Les clips sont dans la file, mais la chaîne YouTube n'est pas encore connectée. Ouvrez <a class="mini" style="padding:2px 6px" href="${escape(outcome.url)}" target="_blank" rel="noopener">YouTube Automate</a> et cliquez sur « Connecter mon compte YouTube ».`,
          connected ? "ok" : "warn",
        );
        toast(done.message, "ok");
        await refreshStudio();
        await loadClips();
      });
    } catch (error) {
      note("note4", escape(error.message), "err");
      $("#btn-send").disabled = false;
    }
  }

  /* ================================================================ réglages */

  function paintSettings(refine) {
    const field = $("#apikey-state");
    $("#settings-path").textContent = refine.settings_file || "data/settings.json";
    if (!refine.anthropic_key_set) {
      field.textContent = "Aucune clé enregistrée — le bouton « Affiner avec l'IA » reste grisé.";
      $("#btn-key-clear").disabled = true;
      return;
    }
    // D'où vient la clé : le fichier de réglages, ou une variable d'environnement
    // déjà présente. L'utilisateur doit savoir laquelle sert.
    const where =
      refine.anthropic_key_source === "settings"
        ? "enregistrée ici"
        : `lue dans ${refine.anthropic_key_source}`;
    field.textContent = `Clé ${where} : ${refine.anthropic_key_masked}`;
    $("#btn-key-clear").disabled = refine.anthropic_key_source !== "settings";
  }

  async function saveKey() {
    const input = $("#apikey");
    const value = input.value.trim();
    if (!value) {
      note("note-settings", "Collez la clé avant d'enregistrer.", "warn");
      return;
    }
    await writeSettings({ anthropic_api_key: value }, "Clé enregistrée.");
    input.value = "";
  }

  async function clearKey() {
    await writeSettings({ anthropic_api_key: "" }, "Clé effacée.");
    $("#apikey").value = "";
  }

  async function writeSettings(changes, success) {
    note("note-settings", "");
    $("#btn-key-save").disabled = true;
    try {
      const { refine } = await api("/api/settings", {
        method: "POST",
        body: JSON.stringify(changes),
      });
      state.studio.refine = refine;
      paintSettings(refine);
      applyRefineState(refine);
      note(
        "note-settings",
        refine.available
          ? `${escape(success)} L'affinage par ${escape(refine.model)} est maintenant disponible.`
          : `${escape(success)} ${escape(refine.reason)}`,
        refine.available ? "ok" : "warn",
      );
      toast(success, "ok");
    } catch (error) {
      note("note-settings", escape(error.message), "err");
    } finally {
      $("#btn-key-save").disabled = false;
    }
  }

  /** Met le bouton d'affinage et son explication en accord avec l'état réel. */
  function applyRefineState(refine) {
    const button = $("#btn-refine");
    button.disabled = !refine.available;
    button.title = refine.available
      ? `Renote les passages et réécrit les titres avec ${refine.model}`
      : refine.reason;
    const why = $("#refine-why");
    why.textContent = refine.available ? "" : refine.reason;
    // Sans clé, on renvoie vers le panneau plutôt que de laisser l'utilisateur
    // chercher où la mettre.
    if (!refine.available && !refine.anthropic_key_set) {
      why.innerHTML =
        `${escape(refine.reason)} <button class="mini" data-act="open-settings" type="button">Ouvrir les réglages</button>`;
    }
  }

  function toggleSettings(force) {
    const panel = $("#settings");
    const open = force !== undefined ? force : panel.hidden;
    panel.hidden = !open;
    panel.classList.toggle("active", open);
    $("#btn-settings").setAttribute("aria-expanded", String(open));
    if (open) panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  /* ====================================================== mise en place / état */

  async function refreshStudio() {
    state.studio = await api("/api/clips/studio");
    const studio = state.studio;

    // Étape 1 — yt-dlp présent ?
    if (!studio.ingest.available) {
      note("note1", `${escape(studio.ingest.reason)}`, "warn");
      $("#btn-probe").disabled = true;
      $("#btn-fetch").disabled = true;
    }

    // Étape 2 — moteur de transcription.
    const language = $("#language");
    if (!language.options.length) {
      language.innerHTML = Object.entries(studio.languages)
        .map(([code, label]) => `<option value="${code}">${escape(label)}</option>`)
        .join("");
      language.value = "auto";
      $("#model").innerHTML = Object.entries(studio.models)
        .map(([key, model]) => `<option value="${key}">${escape(model.label)} — ${escape(model.description)}</option>`)
        .join("");
    }
    if (!studio.whisper) {
      note("note2", "Le moteur de transcription n'est pas installé : l'analyse ne peut pas démarrer. Consultez le README.", "err");
      $("#btn-analyze").disabled = true;
    }

    // Étape 2 — paliers de durée.
    const chips = $("#presets");
    if (!chips.children.length) {
      chips.innerHTML = studio.presets
        .map(
          (preset) => `<button class="chip" data-preset="${preset.id}"
            aria-pressed="${preset.id === state.preset}"
            title="${preset.min} à ${preset.max} secondes">${escape(preset.label)}</button>`,
        )
        .join("");
    }

    // Étape 3 — modes de recadrage et disponibilité de Claude.
    const modes = $("#modes");
    if (!modes.children.length) {
      modes.innerHTML = studio.reframe
        .map(
          (mode) => `<button class="chip" data-mode="${mode.id}"
            aria-pressed="${mode.id === state.mode}">${escape(mode.label)}</button>`,
        )
        .join("");
    }
    if (!studio.tracking) {
      note("note3", "OpenCV n'est pas installé : le recadrage sera centré, sans suivi du visage.", "warn");
    }
    applyRefineState(studio.refine);
    paintSettings(studio.refine);

    // Étape 4 — état de YouTube Automate.
    const publish = studio.publish;
    const dot = $("#yt-dot");
    dot.className = `dot ${publish.ready ? (publish.connected ? "on" : "off") : "off"}`;
    // Trois états bien distincts : éteint, allumé mais en panne, prêt.
    $("#yt-text").textContent = publish.ready
      ? publish.connected
        ? `YouTube Automate prêt · ${publish.queued} vidéo${publish.queued > 1 ? "s" : ""} déjà en file`
        : "YouTube Automate démarré, chaîne non connectée"
      : publish.running
        ? "YouTube Automate répond, mais signale une erreur"
        : publish.installed
          ? "YouTube Automate n'est pas démarré"
          : "YouTube Automate n'est pas installé";
    $("#yt-open").href = publish.url;
    note("note4", publish.ready && publish.connected ? "" : escape(publish.reason || ""), "warn");
    refreshSendButton();
  }

  /** Reprend la main sur un projet déjà présent (rechargement de la page). */
  async function resume() {
    const id = new URLSearchParams(location.search).get("p");
    if (!id) return;
    try {
      const { project } = await api(`/api/projects/${id}`);
      // `adopt` enchaîne lui-même sur loadClips quand la vidéo est transcrite.
      await adopt(project);
    } catch {
      history.replaceState({}, "", location.pathname);
    }
  }

  /* =================================================================== écoute */

  function bind() {
    $("#btn-probe").addEventListener("click", probe);
    $("#btn-fetch").addEventListener("click", fetchVideo);
    $("#url").addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        probe();
      }
    });
    $("#file").addEventListener("change", (event) => uploadFile(event.target.files[0]));

    $("#presets").addEventListener("click", (event) => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      state.preset = chip.dataset.preset;
      $$(".chip", $("#presets")).forEach((other) =>
        other.setAttribute("aria-pressed", String(other === chip)));
    });

    $("#modes").addEventListener("click", (event) => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      state.mode = chip.dataset.mode;
      $$(".chip", $("#modes")).forEach((other) =>
        other.setAttribute("aria-pressed", String(other === chip)));
    });

    $("#limit").addEventListener("input", (event) => {
      $("#limit-value").textContent = event.target.value;
    });

    $("#presets").addEventListener("click", () => {
      // Au-delà d'une minute, ce n'est plus un Short : autant le dire avant de
      // lancer une analyse qui produira des clips inexploitables.
      const long = state.preset === "long" || state.preset === "xlong";
      note(
        "note2",
        long
          ? "Ce palier produit des clips de plus d'une minute. Les Shorts, Reels et TikTok sont taillés pour 15 à 60 secondes : au-delà, l'audience décroche et la découpe prend beaucoup plus longtemps."
          : "",
        "warn",
      );
    });

    $("#btn-settings").addEventListener("click", () => toggleSettings());
    $("#btn-key-save").addEventListener("click", saveKey);
    $("#btn-key-clear").addEventListener("click", clearKey);
    $("#apikey").addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        saveKey();
      }
    });
    $("#refine-why").addEventListener("click", (event) => {
      if (event.target.dataset.act === "open-settings") toggleSettings(true);
    });

    $("#btn-analyze").addEventListener("click", analyze);
    $("#btn-refine").addEventListener("click", refine);
    $("#btn-build").addEventListener("click", build);
    $("#btn-send").addEventListener("click", send);
    for (const id of ["#per-day", "#interval", "#start-time"]) {
      $(id).addEventListener("input", describeRhythm);
    }

    $("#moments").addEventListener("click", onMomentsClick);
    $("#moments").addEventListener("change", onMomentsChange);
    $("#clips").addEventListener("change", onClipsClick);
    $("#clips").addEventListener("click", onClipsAction);
    $("#player .close").addEventListener("click", () => {
      $("#player video").pause();
      $("#player").hidden = true;
    });

    $("#btn-pick-all").addEventListener("click", () => {
      const every = state.moments.every((moment) => moment.selected);
      state.moments.forEach((moment) => {
        moment.selected = !every;
        patchMoment(moment, { selected: moment.selected });
      });
      renderMoments();
    });

    window.addEventListener("beforeunload", stopFollowing);
  }

  (async () => {
    bind();
    try {
      await refreshStudio();
    } catch (error) {
      toast(`Le serveur ne répond pas : ${error.message}`, "err");
      return;
    }
    await resume();
  })();
})();
