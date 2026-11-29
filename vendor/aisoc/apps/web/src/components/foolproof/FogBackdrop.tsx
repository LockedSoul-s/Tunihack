'use client';

/**
 * FogBackdrop: the gray fog above the Sefirah castle.
 *
 * Raw WebGL, zero dependencies (a three.js import would change the lockfile and the Docker build):
 *   pass 1  a full-screen fbm-noise fog shader, swirled by the pointer, drifting with scroll,
 *           with a crimson moon glow in the upper right
 *   pass 2  a perspective-projected field of "spirit dust" (gold / silver / rare crimson motes);
 *           the camera yaws and pitches with the pointer and travels with scroll, so it reads as depth
 *
 * Safety rails (this sits behind a security console, so it must never get in the way):
 *   - decorative only: aria-hidden, pointer-events none
 *   - a CSS gradient fallback is always rendered underneath (no WebGL = still on-brand)
 *   - prefers-reduced-motion: ONE static frame, no pointer/scroll reaction
 *   - pauses while the tab is hidden; adapts quality down if frames are slow
 *   - renders at reduced resolution (fog is soft) and caps devicePixelRatio
 *   - cleans up GL resources, listeners and observers on unmount; survives context loss
 */

import { useEffect, useRef } from 'react';

const FOG_VS = `
attribute vec2 aPos;
void main() { gl_Position = vec4(aPos, 0.0, 1.0); }
`;

const FOG_FS = `
precision mediump float;
uniform vec2 uRes;
uniform float uTime;
uniform vec2 uMouse;
uniform float uScroll;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
             mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
  return v;
}

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
  p.y += uScroll * 0.35;                              // scroll parallax: the fog drifts as you read

  vec2 m = (uMouse - 0.5) * vec2(uRes.x / uRes.y, 1.0);
  vec2 d = p - m;
  float r = length(d);
  vec2 q = p * 1.55 + vec2(uTime * 0.018, -uTime * 0.012);
  q += vec2(-d.y, d.x) * 0.55 * exp(-r * 3.2);        // the pointer stirs the fog

  float f = fbm(q + 1.4 * fbm(q * 1.3 + uTime * 0.025));

  vec3 base = vec3(0.030, 0.027, 0.050);
  vec3 fogCol = mix(vec3(0.060, 0.056, 0.082), vec3(0.185, 0.180, 0.218), smoothstep(0.28, 0.86, f));
  float vig = smoothstep(1.2, 0.2, length(uv - 0.5));
  vec3 col = base + (fogCol - base) * (0.35 + 0.65 * f) * vig;

  float md = distance(uv * vec2(uRes.x / uRes.y, 1.0), vec2(0.80, 0.93) * vec2(uRes.x / uRes.y, 1.0));
  col += vec3(0.62, 0.10, 0.18) * exp(-md * 3.4) * 0.34 * (0.7 + 0.3 * f);   // crimson moon
  col += vec3(0.78, 0.52, 0.22) * exp(-md * 11.0) * 0.16;                    // its gilded halo

  gl_FragColor = vec4(col, 1.0);
}
`;

const DUST_VS = `
attribute vec3 aPos;
attribute vec4 aSeed;            // x size, y colour, z phase, w speed
uniform float uTime;
uniform vec2 uCam;               // yaw, pitch
uniform float uScroll;
uniform float uAspect;
uniform float uDpr;
varying vec3 vCol;
varying float vAlpha;

void main() {
  vec3 p = aPos;
  float t = uTime * aSeed.w;
  p.x += sin(t + aSeed.z * 6.2831) * 0.06;
  p.y += cos(t * 0.8 + aSeed.z * 9.0) * 0.05;
  p.z = fract(p.z + uScroll * 0.55 + t * 0.012);       // travel through the depth as you scroll
  float z = p.z;                                        // 0 near .. 1 far
  vec2 xy = p.xy * (1.6 - z * 0.9);
  float cy = cos(uCam.x), sy = sin(uCam.x);
  float cp = cos(uCam.y), sp = sin(uCam.y);
  xy = vec2(xy.x * cy - (z - 0.5) * sy * 0.9, xy.y * cp - (z - 0.5) * sp * 0.9);
  gl_Position = vec4(xy.x / uAspect, xy.y, 0.0, 1.0);
  float near = 1.0 - z;
  gl_PointSize = (1.5 + aSeed.x * 4.5) * (0.4 + near * 1.3) * uDpr;
  vAlpha = (0.15 + 0.85 * near) * (0.55 + 0.45 * sin(uTime * 1.3 + aSeed.z * 40.0));
  vCol = aSeed.y < 0.82 ? vec3(0.93, 0.80, 0.50)
       : aSeed.y < 0.96 ? vec3(0.78, 0.80, 0.90)
       : vec3(0.90, 0.22, 0.30);
}
`;

const DUST_FS = `
precision mediump float;
varying vec3 vCol;
varying float vAlpha;
void main() {
  vec2 c = gl_PointCoord - 0.5;
  float d = length(c);
  float a = smoothstep(0.5, 0.0, d);
  gl_FragColor = vec4(vCol, a * a * vAlpha * 0.85);
}
`;

function compile(gl: WebGLRenderingContext, type: number, src: string): WebGLShader | null {
  const s = gl.createShader(type);
  if (!s) return null;
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    gl.deleteShader(s);
    return null;
  }
  return s;
}

function program(gl: WebGLRenderingContext, vs: string, fs: string): WebGLProgram | null {
  const v = compile(gl, gl.VERTEX_SHADER, vs);
  const f = compile(gl, gl.FRAGMENT_SHADER, fs);
  if (!v || !f) return null;
  const p = gl.createProgram();
  if (!p) return null;
  gl.attachShader(p, v);
  gl.attachShader(p, f);
  gl.linkProgram(p);
  gl.deleteShader(v);
  gl.deleteShader(f);
  return gl.getProgramParameter(p, gl.LINK_STATUS) ? p : null;
}

export interface FogBackdropProps {
  /** Number of dust motes. Default adapts to the viewport. */
  particles?: number;
}

export function FogBackdrop({ particles }: FogBackdropProps) {
  const hostRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || typeof window === 'undefined') return;

    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
    const canvas = document.createElement('canvas');
    let gl: WebGLRenderingContext | null = null;
    try {
      gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' }) as
        | WebGLRenderingContext
        | null;
    } catch {
      gl = null;
    }
    if (!gl) return;                                   // CSS fallback stays visible
    const ctx: WebGLRenderingContext = gl;

    const fogProg = program(ctx, FOG_VS, FOG_FS);
    const dustProg = program(ctx, DUST_VS, DUST_FS);
    if (!fogProg || !dustProg) return;

    host.appendChild(canvas);

    // Geometry: one oversized triangle for the fog, a static buffer for the dust.
    const tri = ctx.createBuffer();
    ctx.bindBuffer(ctx.ARRAY_BUFFER, tri);
    ctx.bufferData(ctx.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), ctx.STATIC_DRAW);

    const narrow = window.innerWidth < 800;
    const count = particles ?? (narrow ? 220 : 520);
    const data = new Float32Array(count * 7);
    for (let i = 0; i < count; i++) {
      const o = i * 7;
      data[o] = Math.random() * 2 - 1;
      data[o + 1] = Math.random() * 2 - 1;
      data[o + 2] = Math.random();
      data[o + 3] = Math.pow(Math.random(), 2.2);      // size: mostly tiny, a few large
      data[o + 4] = Math.random();                     // colour pick
      data[o + 5] = Math.random();                     // phase
      data[o + 6] = 0.4 + Math.random() * 0.9;         // speed
    }
    const dust = ctx.createBuffer();
    ctx.bindBuffer(ctx.ARRAY_BUFFER, dust);
    ctx.bufferData(ctx.ARRAY_BUFFER, data, ctx.STATIC_DRAW);

    const fogU = {
      res: ctx.getUniformLocation(fogProg, 'uRes'),
      time: ctx.getUniformLocation(fogProg, 'uTime'),
      mouse: ctx.getUniformLocation(fogProg, 'uMouse'),
      scroll: ctx.getUniformLocation(fogProg, 'uScroll'),
    };
    const dustU = {
      time: ctx.getUniformLocation(dustProg, 'uTime'),
      cam: ctx.getUniformLocation(dustProg, 'uCam'),
      scroll: ctx.getUniformLocation(dustProg, 'uScroll'),
      aspect: ctx.getUniformLocation(dustProg, 'uAspect'),
      dpr: ctx.getUniformLocation(dustProg, 'uDpr'),
    };

    let scale = 0.5;                                   // fraction of CSS pixels the fog is rendered at
    let dustOn = true;
    let width = 1;
    let height = 1;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const resize = () => {
      width = Math.max(1, Math.floor(window.innerWidth * dpr * scale));
      height = Math.max(1, Math.floor(window.innerHeight * dpr * scale));
      canvas.width = width;
      canvas.height = height;
      ctx.viewport(0, 0, width, height);
    };
    resize();

    // Smoothed inputs.
    const mouse = { x: 0.5, y: 0.5, tx: 0.5, ty: 0.5 };
    let scrollTarget = 0;
    let scrollNow = 0;
    const readScroll = () => {
      const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      scrollTarget = Math.min(1, window.scrollY / max);
    };
    const onMove = (e: PointerEvent) => {
      mouse.tx = e.clientX / Math.max(1, window.innerWidth);
      mouse.ty = 1 - e.clientY / Math.max(1, window.innerHeight);
    };

    let raf = 0;
    let running = false;
    let last = performance.now();
    let slow = 0;
    const t0 = last;

    const draw = (now: number, still: boolean) => {
      const time = still ? 12.0 : (now - t0) / 1000;
      mouse.x += (mouse.tx - mouse.x) * 0.06;
      mouse.y += (mouse.ty - mouse.y) * 0.06;
      scrollNow += (scrollTarget - scrollNow) * 0.08;

      ctx.disable(ctx.BLEND);
      ctx.useProgram(fogProg);
      ctx.bindBuffer(ctx.ARRAY_BUFFER, tri);
      const aPos = ctx.getAttribLocation(fogProg, 'aPos');
      ctx.enableVertexAttribArray(aPos);
      ctx.vertexAttribPointer(aPos, 2, ctx.FLOAT, false, 0, 0);
      ctx.uniform2f(fogU.res, width, height);
      ctx.uniform1f(fogU.time, time);
      ctx.uniform2f(fogU.mouse, mouse.x, mouse.y);
      ctx.uniform1f(fogU.scroll, scrollNow);
      ctx.drawArrays(ctx.TRIANGLES, 0, 3);
      ctx.disableVertexAttribArray(aPos);

      if (dustOn) {
        ctx.useProgram(dustProg);
        ctx.enable(ctx.BLEND);
        ctx.blendFunc(ctx.SRC_ALPHA, ctx.ONE);          // additive: motes glow
        ctx.bindBuffer(ctx.ARRAY_BUFFER, dust);
        const stride = 7 * 4;
        const pPos = ctx.getAttribLocation(dustProg, 'aPos');
        const pSeed = ctx.getAttribLocation(dustProg, 'aSeed');
        ctx.enableVertexAttribArray(pPos);
        ctx.vertexAttribPointer(pPos, 3, ctx.FLOAT, false, stride, 0);
        ctx.enableVertexAttribArray(pSeed);
        ctx.vertexAttribPointer(pSeed, 4, ctx.FLOAT, false, stride, 3 * 4);
        ctx.uniform1f(dustU.time, time);
        ctx.uniform2f(dustU.cam, (mouse.x - 0.5) * 0.5, (mouse.y - 0.5) * 0.35);
        ctx.uniform1f(dustU.scroll, scrollNow);
        ctx.uniform1f(dustU.aspect, width / height);
        ctx.uniform1f(dustU.dpr, dpr * scale * 1.6);
        ctx.drawArrays(ctx.POINTS, 0, count);
        ctx.disableVertexAttribArray(pPos);
        ctx.disableVertexAttribArray(pSeed);
      }
    };

    const frame = (now: number) => {
      if (!running) return;
      const dt = now - last;
      last = now;
      // Adaptive quality: sustained slow frames first drop the dust, then the fog resolution.
      if (dt > 42) slow += 1;
      else slow = Math.max(0, slow - 1);
      if (slow > 40) {
        slow = 0;
        if (dustOn) dustOn = false;
        else if (scale > 0.3) {
          scale = 0.3;
          resize();
        }
      }
      draw(now, false);
      raf = requestAnimationFrame(frame);
    };

    const start = () => {
      if (reduced || running || document.hidden) return;
      running = true;
      last = performance.now();
      raf = requestAnimationFrame(frame);
    };
    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };
    const onVisibility = () => (document.hidden ? stop() : start());
    const onResize = () => {
      resize();
      readScroll();
      if (reduced) draw(performance.now(), true);
    };
    const onContextLost = (e: Event) => {
      e.preventDefault();
      stop();
    };

    readScroll();
    if (reduced) {
      draw(performance.now(), true);                   // a single still frame
    } else {
      window.addEventListener('pointermove', onMove, { passive: true });
      window.addEventListener('scroll', readScroll, { passive: true });
      document.addEventListener('visibilitychange', onVisibility);
      start();
    }
    window.addEventListener('resize', onResize, { passive: true });
    canvas.addEventListener('webglcontextlost', onContextLost);

    return () => {
      stop();
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('scroll', readScroll);
      window.removeEventListener('resize', onResize);
      document.removeEventListener('visibilitychange', onVisibility);
      canvas.removeEventListener('webglcontextlost', onContextLost);
      ctx.deleteBuffer(tri);
      ctx.deleteBuffer(dust);
      ctx.deleteProgram(fogProg);
      ctx.deleteProgram(dustProg);
      ctx.getExtension('WEBGL_lose_context')?.loseContext();
      canvas.remove();
    };
  }, [particles]);

  return <div ref={hostRef} className="fp-backdrop" aria-hidden="true" data-testid="fp-backdrop" />;
}

export default FogBackdrop;
