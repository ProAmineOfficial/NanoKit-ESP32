// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - the small 3D viewer of the part previews.
//
// Draws one part model (binary glTF written by tools/parts3d) on a transparent canvas: the part is opaque, there
// is no backdrop, so the circuit stays visible around it. The models are a few hundred flat-shaded triangles, so
// this file is a complete viewer in plain WebGL: no library is loaded for it.
//
// It draws only when something changed. A frame is requested while the visitor turns the model, while the
// open or close movement runs, or while the model's own motion plays; otherwise nothing runs. The motion of a
// model (a horn that sweeps, a shaft that turns, rings for sound) is an illustration written into the model
// file; it is not a measurement and it has nothing to do with a board.

(() => {
  "use strict";

  const VERTEX = `
    attribute vec3 position; attribute vec3 normal; attribute vec4 paint;
    uniform mat4 model; uniform mat3 turn; uniform mat4 view;
    varying vec3 vNormal; varying vec4 vPaint;
    void main() {
      vNormal = turn * normal; vPaint = paint;
      gl_Position = view * model * vec4(position, 1.0);
    }`;
  const FRAGMENT = `
    precision mediump float;
    varying vec3 vNormal; varying vec4 vPaint;
    uniform mat3 look; uniform float glow; uniform float alpha;
    void main() {
      vec3 n = normalize(look * vNormal);
      float key = max(dot(n, normalize(vec3(-0.42, 0.66, 0.62))), 0.0);
      float fill = max(dot(n, normalize(vec3(0.66, 0.30, 0.36))), 0.0);
      float facing = clamp(n.z, 0.0, 1.0);
      float metal = step(1.5, vPaint.a), emissive = step(0.5, mod(vPaint.a, 2.0) - 0.0) * step(mod(vPaint.a, 2.0), 1.5);
      vec3 h = normalize(normalize(vec3(-0.42, 0.66, 0.62)) + vec3(0.0, 0.0, 1.0));
      float shine = pow(max(dot(n, h), 0.0), 26.0) * mix(0.2, 0.7, metal);
      vec3 lit = vPaint.rgb * (0.40 + 0.58 * key + 0.18 * fill) + shine + pow(1.0 - facing, 3.0) * 0.10;
      vec3 colour = mix(lit, vPaint.rgb * (0.35 + glow), emissive);
      gl_FragColor = vec4(colour * alpha, alpha);
    }`;

  // ------------------------------------------------------------------------------------------ small maths
  const identity = () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  function multiply(a, b) {
    const out = new Array(16);
    for (let c = 0; c < 4; c += 1) for (let r = 0; r < 4; r += 1) out[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    return out;
  }
  const translation = (x, y, z) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1];
  const scaling = (s) => [s, 0, 0, 0, 0, s, 0, 0, 0, 0, s, 0, 0, 0, 0, 1];
  function rotation(axis, angle) {
    const [x, y, z] = axis;
    const length = Math.hypot(x, y, z) || 1;
    const [u, v, w] = [x / length, y / length, z / length];
    const c = Math.cos(angle), s = Math.sin(angle), t = 1 - c;
    return [t * u * u + c, t * u * v + s * w, t * u * w - s * v, 0, t * u * v - s * w, t * v * v + c, t * v * w + s * u, 0,
      t * u * w + s * v, t * v * w - s * u, t * w * w + c, 0, 0, 0, 0, 1];
  }
  const upper = (m) => [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]];

  // ------------------------------------------------------------------------------------------ the model file
  // Reads what tools/parts3d writes: unindexed triangles, one primitive per material, a translation per node.
  function parse(buffer) {
    const data = new DataView(buffer);
    if (data.getUint32(0, true) !== 0x46546c67) throw new Error("not a glTF binary");
    const jsonLength = data.getUint32(12, true);
    const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, jsonLength)));
    const binStart = 20 + jsonLength + 8;
    const nodes = [];
    const low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
    for (const node of gltf.nodes || []) {
      const mesh = gltf.meshes[node.mesh];
      if (!mesh) continue;
      const origin = node.translation || [0, 0, 0];
      const chunks = [];
      let count = 0;
      for (const primitive of mesh.primitives) {
        const accessor = gltf.accessors[primitive.attributes.POSITION];
        const view = gltf.bufferViews[accessor.bufferView];
        const positions = new Float32Array(buffer.slice(binStart + (view.byteOffset || 0), binStart + (view.byteOffset || 0) + accessor.count * 12));
        const material = gltf.materials[primitive.material] || {};
        const pbr = material.pbrMetallicRoughness || {};
        const colour = pbr.baseColorFactor || [0.7, 0.7, 0.7, 1];
        // The fourth paint value carries two flags for the shader: +1 for a part that gives light, +2 for metal.
        const flags = (material.emissiveFactor ? 1 : 0) + ((pbr.metallicFactor || 0) > 0.5 ? 2 : 0);
        chunks.push({ positions, colour, flags });
        count += accessor.count;
      }
      const vertices = new Float32Array(count * 10);
      let at = 0;
      for (const chunk of chunks) {
        const p = chunk.positions;
        for (let i = 0; i < p.length; i += 9) {
          const ax = p[i + 3] - p[i], ay = p[i + 4] - p[i + 1], az = p[i + 5] - p[i + 2];
          const bx = p[i + 6] - p[i], by = p[i + 7] - p[i + 1], bz = p[i + 8] - p[i + 2];
          let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
          const length = Math.hypot(nx, ny, nz) || 1;
          nx /= length; ny /= length; nz /= length;
          for (let k = 0; k < 9; k += 3) {
            vertices.set([p[i + k], p[i + k + 1], p[i + k + 2], nx, ny, nz, chunk.colour[0], chunk.colour[1], chunk.colour[2], chunk.flags], at);
            at += 10;
            for (let axis = 0; axis < 3; axis += 1) {
              const value = p[i + k + axis] + origin[axis];
              if (!String(node.name).startsWith("fx_")) { low[axis] = Math.min(low[axis], value); high[axis] = Math.max(high[axis], value); }
            }
          }
        }
      }
      nodes.push({ name: String(node.name || ""), origin, vertices, count, effect: String(node.name || "").startsWith("fx_") });
    }
    const extras = (gltf.extras && gltf.extras.nanokit) || {};
    return { nodes, low, high, animations: extras.animations || [], info: extras };
  }

  // -------------------------------------------------------------------------------------------- the viewer
  function create(canvas) {
    const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: true, preserveDrawingBuffer: false });
    if (!gl) return null;
    const compile = (type, source) => {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader) || "shader");
      return shader;
    };
    let program;
    try {
      program = gl.createProgram();
      gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX));
      gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT));
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error("link");
    } catch (error) {
      return null;
    }
    const where = (name) => gl.getUniformLocation(program, name);
    const uniforms = { model: where("model"), turn: where("turn"), view: where("view"), look: where("look"), glow: where("glow"), alpha: where("alpha") };
    const attributes = { position: gl.getAttribLocation(program, "position"), normal: gl.getAttribLocation(program, "normal"), paint: gl.getAttribLocation(program, "paint") };

    const state = {
      model: null, buffers: [], yaw: -0.56, pitch: 0.49, zoom: 1, opening: 1, playing: false, started: 0, frame: 0,
      lost: false, onchange: null,
    };
    const DEFAULT = { yaw: -0.56, pitch: 0.49 };          // the angle the still pictures are drawn from

    function release() {
      for (const item of state.buffers) gl.deleteBuffer(item.buffer);
      state.buffers = [];
    }

    function setModel(model) {
      release();
      state.model = model;
      for (const node of model ? model.nodes : []) {
        const buffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        gl.bufferData(gl.ARRAY_BUFFER, node.vertices, gl.STATIC_DRAW);
        state.buffers.push({ node, buffer });
      }
      state.started = performance.now();
      request();
    }

    // Where a node is at time t (seconds) when the motion plays: its own matrix, how bright it is, how solid.
    function pose(node, t) {
      let matrix = translation(...node.origin);
      let glow = 1, alpha = node.effect ? 0 : 1;
      if (!state.playing) return { matrix, glow, alpha };
      for (const animation of state.model.animations) {
        if (animation.node !== node.name) continue;
        const period = animation.period || 2;
        const phase = ((t / period + (animation.phase || 0)) % 1 + 1) % 1;
        const swing = 0.5 - 0.5 * Math.cos(phase * 2 * Math.PI);            // 0 -> 1 -> 0, eased
        if (animation.kind === "rotate") {
          const angle = ((animation.start || 0) + ((animation.end || 0) - (animation.start || 0)) * swing) * Math.PI / 180;
          matrix = multiply(matrix, rotation(animation.axis, angle));
        } else if (animation.kind === "spin") {
          matrix = multiply(matrix, rotation(animation.axis, phase * 2 * Math.PI));
        } else if (animation.kind === "slide") {
          const d = (animation.distance || 0) * 0.001 * swing;
          matrix = multiply(matrix, translation(animation.axis[0] * d, animation.axis[1] * d, animation.axis[2] * d));
        } else if (animation.kind === "blink") {
          glow = phase < (animation.duty || 0.5) ? 1.25 : 0.12;
          if (node.effect) alpha = phase < (animation.duty || 0.5) ? 0.75 : 0;
        } else if (animation.kind === "pulse") {
          matrix = multiply(matrix, scaling(1 + ((animation.scale || 1.5) - 1) * phase));
          alpha = 0.55 * (1 - phase);
        }
      }
      return { matrix, glow, alpha };
    }

    function draw(now) {
      state.frame = 0;
      const model = state.model;
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(1, Math.round(canvas.clientWidth * ratio)), height = Math.max(1, Math.round(canvas.clientHeight * ratio));
      if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
      gl.viewport(0, 0, width, height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (!model || state.lost) return;
      gl.useProgram(program);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.CULL_FACE);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

      const centre = [0, 1, 2].map((axis) => (model.low[axis] + model.high[axis]) / 2);
      const size = Math.hypot(model.high[0] - model.low[0], model.high[1] - model.low[1], model.high[2] - model.low[2]) || 1;
      const eased = 1 - Math.pow(1 - state.opening, 3);
      // The model turns into place while it opens: a quarter turn less at the start, none at the end.
      const look = multiply(rotation([1, 0, 0], state.pitch), rotation([0, 1, 0], state.yaw - (1 - eased) * 0.7));
      const fit = (2 / size) * 0.92 * state.zoom * (0.62 + 0.38 * eased);
      const aspect = width / height;
      const project = [fit / Math.max(aspect, 1), 0, 0, 0, 0, fit * Math.min(aspect, 1), 0, 0, 0, 0, -fit * 0.4, 0, 0, 0, 0, 1];
      const view = multiply(project, multiply(look, translation(-centre[0], -centre[1], -centre[2])));
      gl.uniformMatrix4fv(uniforms.view, false, new Float32Array(view));
      gl.uniformMatrix3fv(uniforms.look, false, new Float32Array(upper(look)));

      const t = (now - state.started) / 1000;
      const pass = (effects) => {
        for (const { node, buffer } of state.buffers) {
          if (node.effect !== effects) continue;
          const { matrix, glow, alpha } = pose(node, t);
          if (alpha <= 0) continue;
          gl.depthMask(!effects);
          gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
          gl.enableVertexAttribArray(attributes.position); gl.vertexAttribPointer(attributes.position, 3, gl.FLOAT, false, 40, 0);
          gl.enableVertexAttribArray(attributes.normal); gl.vertexAttribPointer(attributes.normal, 3, gl.FLOAT, false, 40, 12);
          gl.enableVertexAttribArray(attributes.paint); gl.vertexAttribPointer(attributes.paint, 4, gl.FLOAT, false, 40, 24);
          gl.uniformMatrix4fv(uniforms.model, false, new Float32Array(matrix));
          gl.uniformMatrix3fv(uniforms.turn, false, new Float32Array(upper(matrix)));
          gl.uniform1f(uniforms.glow, glow);
          gl.uniform1f(uniforms.alpha, alpha * eased);
          gl.drawArrays(gl.TRIANGLES, 0, node.count);
        }
      };
      pass(false);
      pass(true);                                    // sound and light rings last, see-through
      gl.depthMask(true);
      if (state.playing && !document.hidden) request();
    }

    function request() { if (!state.frame) state.frame = window.requestAnimationFrame(draw); }

    canvas.addEventListener("webglcontextlost", (event) => { event.preventDefault(); state.lost = true; if (state.onchange) state.onchange("lost"); });
    document.addEventListener("visibilitychange", () => { if (!document.hidden && state.playing) request(); });

    return {
      setModel,
      get model() { return state.model; },
      get playing() { return state.playing; },
      get running() { return Boolean(state.frame); },
      get lost() { return state.lost; },
      set onchange(handler) { state.onchange = handler; },
      turn(dYaw, dPitch) { state.yaw += dYaw; state.pitch = Math.max(-0.35, Math.min(1.45, state.pitch + dPitch)); request(); },
      zoom(factor) { state.zoom = Math.max(0.5, Math.min(4, state.zoom * factor)); request(); },
      reset() { state.yaw = DEFAULT.yaw; state.pitch = DEFAULT.pitch; state.zoom = 1; request(); },
      view() { return { yaw: state.yaw, pitch: state.pitch, zoom: state.zoom }; },
      opening(value) { state.opening = Math.max(0, Math.min(1, value)); request(); },
      play(on) { state.playing = Boolean(on) && Boolean(state.model && state.model.animations.length); state.started = performance.now(); request(); },
      redraw: request,
      stop() { if (state.frame) window.cancelAnimationFrame(state.frame); state.frame = 0; state.playing = false; },
      dispose() { this.stop(); release(); state.model = null; },
    };
  }

  window.nanokitPartsViewer = { parse, create };
})();
