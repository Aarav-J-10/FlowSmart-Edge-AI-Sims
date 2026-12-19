/* Layout uses the trace coordinates rather than a geographic basemap. */
"use strict";

window.FlowDrawing = (() => {
  const TAU = Math.PI * 2;

  function canvasFrame(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    return {ctx, width, height};
  }

  function path(ctx, coords, colour, thickness = 1) {
    ctx.beginPath();
    for (const [x, y] of coords) ctx.lineTo(x, y);
    ctx.strokeStyle = colour;
    ctx.lineWidth = thickness;
    ctx.stroke();
  }

  function dot(ctx, x, y, r, colour) {
    ctx.fillStyle = colour;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, TAU);
    ctx.fill();
  }

  // A passing dot represents a discharge in the next sampling interval.
  // Departure times and direction within grouped phases are illustrative.
  function flow(ctx, node, following, phase, angle, scale, progress, limit) {
    ctx.save();
    ctx.rotate(angle);
    const vehicleCount = Math.min(12, Math.round(node.q[phase]));
    const length = Math.min(5, (limit - 18 * scale) / 12);
    const lane = node.q.length === 4 ? -4 * scale : 0;
    ctx.fillStyle = "#95c8ff";
    for (let j = 0; j < vehicleCount; j++) {
      ctx.fillRect(-17 * scale - (j + 1) * length, lane - 4 * scale,
        Math.max(1, length * .73), 8 * scale);
    }
    const count = Math.min(12, (following?.passed[phase] ?? node.passed[phase]) - node.passed[phase]);
    for (let i = 0; i < count; i++) {
      const u = progress * 2 - (i + .5) / count;
      if (u >= 0 && u <= 1) {
        const x = 13 * scale + u * (limit - 13 * scale);
        dot(ctx, x, lane, 3.4 * scale, "#26434f");
        dot(ctx, x, lane, 2.1 * scale, "#ffffff");
      }
    }
    ctx.restore();
  }

  function drawSignal(ctx, node, selected, scale) {
    ctx.save();
    ctx.scale(scale, scale);
    const clear = node.green === -1;
    const colour = clear ? "#ffbd58" : "#57f8aa";
    dot(ctx, 0, 0, 14, "#0a1d26");
    if (selected) {
      ctx.beginPath();
      ctx.arc(0, 0, 16, 0, TAU);
      ctx.strokeStyle = "#ffffffb8";
      ctx.lineWidth = 1.4;
      ctx.stroke();
    }
    if (clear) {
      dot(ctx, 0, 0, 6, colour);
    } else {
      const four = node.q.length === 4;
      ctx.rotate(four ? [0, Math.PI, -TAU / 4, TAU / 4][node.green] : node.green * TAU / 4);
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      path(ctx, [[-8, 0], [8, 0]], colour, 2.7);
      path(ctx, [[4, -4], [8, 0], [4, 4]], colour, 2.7);
      if (!four) path(ctx, [[-4, -4], [-8, 0], [-4, 4]], colour, 2.7);
    }
    ctx.restore();
  }

  function map(canvas, frame, next, t, focus) {
    const {ctx, width: w, height: h} = canvasFrame(canvas);
    const nodes = frame?.nodes || [];
    const positions = nodes.map(node => [node.x * w, node.y * h]);
    const corridor = nodes.length > 1 && nodes.every(n => n.y === nodes[0].y);
    const scale = corridor ? Math.min(1, w / 475) : 1;
    if (!nodes.length) {
      ctx.textAlign = "center";
      ctx.font = "14px sans-serif";
      ctx.fillStyle = "#fff";
      ctx.fillText("No samples available", w / 2, h / 2);
      return positions;
    }
    const xValues = [...new Set(positions.map(p => p[0]))];
    const yValues = [...new Set(positions.map(p => p[1]))];
    for (let x = 0; x < w; x += 18) {
      for (let y = 0; y < h; y += 18) dot(ctx, x, y, .75, "#28424b");
    }
    const streets = [
      ...xValues.map(x => [[x, 0], [x, h]]),
      ...yValues.map(y => [[0, y], [w, y]])
    ];
    for (const road of streets) path(ctx, road, "#41606d", 28 * scale);
    for (const road of streets) path(ctx, road, "#253f4c", 25 * scale);
    ctx.setLineDash([5, 6]);
    for (const road of streets) path(ctx, road, "#53717d", 1);
    ctx.setLineDash([]);

    const progress = next ? (t - frame.t) / (next.t - frame.t) : 0;
    const xLimit = Math.min(80, w * (corridor ? .078 : .18));
    const yLimit = Math.min(70, h * (yValues.length === 1 ? .4 : .22));
    nodes.forEach((node, i) => {
      const [x, y] = positions[i];
      ctx.save();
      ctx.translate(x, y);
      const angles = node.q.length === 4 ? [0, Math.PI, -TAU / 4, TAU / 4] : [0, TAU / 4];
      angles.forEach((angle, phase) => {
        const limit = Math.abs(Math.cos(angle)) > .5 ? xLimit : yLimit;
        flow(ctx, node, next?.nodes[i], phase, angle, scale, progress, limit);
      });
      drawSignal(ctx, node, i === focus, scale);
      ctx.restore();

      const total = node.q.reduce((sum, n) => sum + n, 0);
      const label = "J" + (i + 1) + " · " + total;
      const small = corridor && w < 420;
      ctx.font = "600 " + (small ? 11 : 13) + 'px "Segoe UI", sans-serif';
      ctx.textBaseline = "middle";
      ctx.textAlign = "center";
      const labelWidth = Math.ceil(ctx.measureText(label).width) + (small ? 9 : 16);
      const labelX = Math.max(labelWidth / 2 + 2, Math.min(w - labelWidth / 2 - 2,
        x + (corridor ? 0 : Math.min(61, w / 6))));
      const labelY = corridor ? h - 25 : y - Math.min(32, h * .16);
      ctx.fillStyle = i === focus ? "#e5f6f5" : "#0d212d";
      ctx.beginPath();
      ctx.roundRect(labelX - labelWidth / 2, labelY - 11, labelWidth, 22, 5);
      ctx.fill();
      ctx.fillStyle = i === focus ? "#132c35" : "#eff7fb";
      ctx.fillText(label, labelX, labelY);
    });
    return positions;
  }

  function chart(canvas, series, maxTime, time, clock) {
    const {ctx, width, height} = canvasFrame(canvas);
    const pad = {left: 45, right: 20, top: 10, bottom: 24};
    const w = width - pad.left - pad.right;
    const h = height - pad.top - pad.bottom;
    const largest = series.reduce((max, samples) =>
      samples.reduce((peak, [, v]) => Math.max(peak, v || 0), max), .001);
    const magnitude = 10 ** Math.floor(Math.log10(largest));
    const ceiling = Math.ceil(largest / magnitude * 2) * magnitude / 2;
    const x = t => pad.left + w * t / (maxTime || 1);
    const y = v => pad.top + h * (1 - v / ceiling);
    ctx.font = '12px "Segoe UI", sans-serif';
    ctx.fillStyle = "#536970";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (let i = 0; i <= 4; i++) {
      const value = ceiling * i / 4;
      path(ctx, [[pad.left, y(value)], [pad.left + w, y(value)]], "#e3ebe8");
      ctx.fillText(String(+value.toPrecision(3)), pad.left - 8, y(value));
    }
    ctx.textAlign = "center";
    for (let i = 0; i <= 4; i++) {
      const t = maxTime * i / 4;
      ctx.fillText(clock(t), x(t), height - 8);
    }
    series.forEach((samples, i) => {
      ctx.beginPath();
      let connected = false;
      for (const [t, value] of samples) {
        if (!Number.isFinite(value)) { connected = false; continue; }
        if (connected) ctx.lineTo(x(t), y(value));
        else ctx.moveTo(x(t), y(value));
        connected = true;
      }
      ctx.setLineDash(i ? [6, 4] : []);
      ctx.strokeStyle = i ? "#6246bc" : "#006e60";
      ctx.lineWidth = 2.25;
      ctx.stroke();
    });
    ctx.setLineDash([]);
    path(ctx, [[x(time), pad.top], [x(time), y(0)]], "#233e4a", 1.4);
    dot(ctx, x(time), pad.top, 3, "#233e4a");
    return clientX => (clientX - canvas.getBoundingClientRect().left - pad.left) / w * maxTime;
  }

  return {map, chart};
})();
