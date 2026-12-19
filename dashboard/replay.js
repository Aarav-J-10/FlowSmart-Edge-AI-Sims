/* Local playback only. Nothing is sent to a network or to a controller. */
"use strict";

(() => {
  const $ = id => document.getElementById(id);
  const runs = window.FLOWSMART?.runs;
  if (!Array.isArray(runs) || !runs.length) return;

  const labels = {
    junction: "Two-phase junction", four_way: "Four-phase junction",
    corridor: "Five-signal corridor", grid: "Urban grid",
    steady: "Steady demand", surge: "Demand surge", reverse: "Directional reversal",
    wave: "Oscillating demand", blocked: "Downstream blockage",
    ideal: "Ideal", noisy: "Noisy", outage: "Outage",
    recorded: "Reference template", fixed: "Tuned fixed", actuated: "Actuated",
    pressure: "Cyclic pressure", split: "V3-style split", persistence: "MPC · raw rates",
    mpc: "MPC · smoothed rates", eco: "MPC · local + CO₂", coordinated: "MPC · peer + CO₂",
    local: "Risk · local + CO₂", noeco: "Risk · peer, no CO₂",
    v8: "V8 · risk + peer + CO₂", selector: "Hysteretic selector"
  };
  const label = value => labels[value] || String(value);
  const clock = s => [Math.floor(s / 60), Math.floor(s % 60)]
    .map(n => String(n).padStart(2, "0")).join(":");
  const format = (v, decimals = 0) => Number.isFinite(v)
    ? v.toLocaleString("en", {minimumFractionDigits: decimals, maximumFractionDigits: decimals}) : "—";
  const metrics = {
    queue: {name: "Queued vehicles", digits: 0},
    co2: {name: "Estimated CO₂", digits: 2, unit: " kg"},
    trips: {name: "Completed trips", digits: 0},
    travel: {name: "Mean trip", digits: 1, unit: " s"}
  };
  const value = (frame, metric) => metric === "queue"
    ? frame?.nodes.reduce((total, node) => total + node.q.reduce((a, b) => a + b, 0), 0)
    : frame?.[metric];

  const sides = ["A", "B"].map((letter, index) => {
    const root = $("side").content.firstElementChild.cloneNode(true);
    const select = root.querySelector(".controller");
    const map = root.querySelector(".map");
    root.classList.add(letter.toLowerCase());
    root.querySelector(".tag").textContent = letter;
    select.setAttribute("aria-label", "Controller " + letter);
    map.setAttribute("aria-label", "Simulation " + letter + " queues and signals");
    $("pair").append(root);
    const side = {root, select, map, letter, state: root.querySelector(".state")};
    select.addEventListener("change", () => {
      const other = sides[1 - index];
      if (select.value === other.select.value) other.select.value = side.run.id;
      loadPair(false);
    });
    map.addEventListener("click", event => {
      if (!side.positions.length) return;
      const bounds = map.getBoundingClientRect();
      const distances = side.positions.map(([x, y]) =>
        Math.hypot(event.clientX - bounds.left - x, event.clientY - bounds.top - y));
      $("junction").value = distances.indexOf(Math.min(...distances));
      render();
    });
    return side;
  });

  let scenario = [], samples = [], series = [];
  let time = 0, duration = 0, timer = null, lastTick = 0;
  let chartTime = () => 0;

  function options(element, entries, preferred) {
    element.replaceChildren(...entries.map(([key, title]) => new Option(title, key)));
    if (entries.some(([key]) => String(key) === String(preferred))) element.value = preferred;
  }

  // Each dropdown only offers recorded combinations available under prior choices.
  function loadScenario() {
    scenario = runs;
    for (const key of ["network", "regime", "sensor", "seed"]) {
      const available = [...new Set(scenario.map(run => String(run[key])))];
      const selected = $(key).value || ({network: "corridor", regime: "surge", sensor: "noisy"})[key];
      options($(key), available.map(k => [k, label(k)]), selected);
      $(key).disabled = available.length === 1;
      $(key).title = available.length === 1 ? "Only one recorded option for this selection" : "";
      scenario = scenario.filter(run => String(run[key]) === $(key).value);
    }
    const entries = scenario.map(run => [run.id, label(run.method) + (run.status === "ok" ? "" : " · " + run.status)]);
    for (const [i, side] of sides.entries()) {
      const target = side.run?.method || (i ? "pressure" : "v8");
      const preferred = scenario.find(r => r.method === target) || scenario[i] || scenario[0];
      options(side.select, entries, preferred.id);
    }
    if (sides[1].select.value === sides[0].select.value && scenario.length > 1) {
      sides[1].select.value = scenario.find(r => r.id !== sides[0].select.value).id;
    }
    loadPair(true);
  }

  function loadPair(reset) {
    pause();
    for (const side of sides) {
      side.run = scenario.find(run => run.id === side.select.value);
      side.frames = side.run.frames || [];
      side.end = side.frames.at(-1)?.t || 0;
      side.state.classList.toggle("invalid", side.run.status !== "ok");
      $("label" + side.letter).textContent = side.letter + "  " + label(side.run.method);
    }
    const [a, b] = sides.map(s => s.run);
    const paired = !!a.demand && a.demand === b.demand && a.id !== b.id;
    const valid = sides.every(s => s.run.status === "ok" && s.frames.length);
    $("match").textContent = paired ? "✓ Matched demand" : "Unpaired run";
    $("match").classList.toggle("invalid", !paired);
    $("fingerprint").textContent = paired ? String(a.demand).slice(0, 14) + "…" : "See run IDs";
    $("fingerprint").title = paired ? a.demand : "";
    $("warning").hidden = valid && paired;
    $("warning").textContent = !valid
      ? "An invalid or missing trace is selected. Partial samples are shown where available. No effect is calculated."
      : "These runs do not form a distinct matched pair. No effect is calculated.";
    $("ids").replaceChildren(...sides.map(side => {
      const el = document.createElement("code");
      el.textContent = [side.letter, side.run.id, side.run.status, "demand " + side.run.demand].join("  ·  ");
      return el;
    }));

    duration = Math.max(...sides.map(s => s.end));
    samples = [...new Set([0, ...sides.flatMap(s => s.frames.map(f => f.t))])].sort((x, y) => x - y);
    $("seek").max = duration;
    $("duration").textContent = clock(duration);
    const n = Math.max(...sides.map(s => s.frames[0]?.nodes.length || 0));
    options($("junction"), Array.from({length: n}, (_, i) => [i, "Junction " + (i + 1)]),
      reset ? 0 : $("junction").value);
    if (reset) {
      // Open within the demand window, on a recorded sample.
      const end = Math.min(...sides.map(s => s.end));
      time = samples.find(t => t >= end * .3) ?? 0;
    }
    time = Math.min(time, duration);
    prepareChart();
    render();
  }

  function prepareChart() {
    const metric = $("metric").value;
    const {name, digits, unit = ""} = metrics[metric];
    series = sides.map(side => side.frames.map(f => [f.t, value(f, metric)]));
    const [a, b] = sides.map(({run}, i) => {
      if (metric === "co2" && Number.isFinite(run.co2_kg)) return run.co2_kg;
      if (metric === "travel" && Number.isFinite(run.mean_travel_s)) return run.mean_travel_s;
      return series[i].at(-1)?.[1];
    });
    const result = $("difference");
    if (!$("warning").hidden || !Number.isFinite(a) || !Number.isFinite(b)) {
      result.textContent = "No paired endpoint available.";
      return;
    }
    const sign = v => v > 0 ? "+" : "";
    const relative = b > 0 ? " (" + sign(a - b) + format((a - b) / b * 100, 1) + "%)" : "";
    const delta = document.createElement("strong");
    delta.textContent = sign(a - b) + format(a - b, digits) + unit + relative;
    result.replaceChildren(name + " at run end, A minus B   ", delta, ".");
  }

  // Binary search for the most recent sample. Never interpolate the KPI values.
  function locate(frames, t) {
    let lo = 0, hi = frames.length;
    while (lo < hi) {
      const mid = Math.floor((lo + hi) / 2);
      if (frames[mid].t <= t) lo = mid + 1;
      else hi = mid;
    }
    return lo - 1;
  }

  function inspect(side, node) {
    if (!node) return;
    const phases = node.q.length === 4 ? ["E", "W", "N", "S"] : ["EW", "NS"];
    for (const [i, phase] of phases.entries()) {
      const tr = $("inspection").insertRow();
      const tag = document.createElement("span");
      tag.className = "tag " + side.letter.toLowerCase();
      tag.textContent = side.letter;
      tr.insertCell().append(tag, phase);
      if (node.green === i) {
        tr.classList.add("lit");
        tr.cells[0].setAttribute("aria-label", side.letter + " " + phase + " green");
      }
      tr.insertCell().textContent = format(node.q[i]);
      tr.insertCell().textContent = node.confidence[i] === 0 ? "—" : format(node.estimate[i], 1);
      tr.insertCell().textContent = Number.isFinite(node.confidence[i]) ? format(node.confidence[i] * 100) + "%" : "—";
      tr.insertCell().textContent = format(node.passed[i]);
    }
  }

  function render() {
    $("elapsed").textContent = clock(time);
    $("seek").value = time;
    $("seek").setAttribute("aria-valuetext", clock(time));
    const focus = Number($("junction").value);
    $("inspection").replaceChildren();
    for (const side of sides) {
      const i = locate(side.frames, time);
      const frame = side.frames[i];
      const status = side.run.status === "ok"
        ? time >= side.end ? "End" : "Sample"
        : side.run.status;
      side.state.textContent = status + (frame ? " " + clock(frame.t) : "");
      side.positions = FlowDrawing.map(side.map, frame, side.frames[i + 1], time, focus);
      inspect(side, frame?.nodes[focus]);
      for (const [key, {digits}] of Object.entries(metrics)) {
        side.root.querySelector("." + key).textContent = format(value(frame, key), digits);
      }
    }
    chartTime = FlowDrawing.chart($("chart"), series, duration, time, clock);
  }

  function pause() {
    if (timer !== null) cancelAnimationFrame(timer);
    timer = null;
    $("playIcon").setAttribute("d", "M7 4l13 8-13 8z");
    $("play").title = "Play";
    $("play").setAttribute("aria-label", "Play");
  }

  function tick(now) {
    if (now - lastTick >= 32) {
      time += Math.min(100, now - lastTick) / 1000 * Number($("speed").value);
      lastTick = now;
      time = Math.min(duration, time);
      render();
    }
    if (time >= duration) pause();
    else timer = requestAnimationFrame(tick);
  }

  function seek(t) {
    pause();
    time = Math.max(0, Math.min(duration, t));
    render();
  }

  function exportCsv() {
    const rows = [["side", "run_id", "method", "network", "regime", "sensor", "seed", "status", "demand",
      "sample_s", "co2_kg", "completed_trips", "mean_trip_s", "queued_vehicles"]];
    for (const side of sides) {
      const {id, method, network, regime, sensor, seed, status, demand} = side.run;
      for (const f of side.frames) {
        rows.push([side.letter, id, method, network, regime, sensor, seed, status, demand,
          f.t, f.co2, f.trips, f.travel, value(f, "queue")]);
      }
    }
    const csv = rows.map(row => row.map(v => '"' + String(v ?? "").replaceAll('"', '""') + '"').join(",")).join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv], {type: "text/csv;charset=utf-8"}));
    link.download = "flowsmart-paired-samples.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  }

  $("play").addEventListener("click", () => {
    if (timer !== null) return pause();
    if (time >= duration) time = 0;
    $("playIcon").setAttribute("d", "M5 4h5v16H5zm9 0h5v16h-5z");
    $("play").title = "Pause";
    $("play").setAttribute("aria-label", "Pause");
    lastTick = performance.now();
    timer = requestAnimationFrame(tick);
  });
  $("back").addEventListener("click", () => seek(samples.findLast(t => t < time) ?? 0));
  $("next").addEventListener("click", () => seek(samples.find(t => t > time) ?? duration));
  $("seek").addEventListener("input", () => seek(Number($("seek").value)));
  $("chart").addEventListener("click", event => seek(chartTime(event.clientX)));
  $("junction").addEventListener("change", render);
  $("metric").addEventListener("change", () => { prepareChart(); render(); });
  $("export").addEventListener("click", exportCsv);
  for (const key of ["network", "regime", "sensor", "seed"]) {
    $(key).addEventListener("change", loadScenario);
  }
  window.addEventListener("resize", render);
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  $("player").hidden = false;
  loadScenario();
  $("missing").hidden = true;
})();
