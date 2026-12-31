"use client";

import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";

const VERTEX = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";

// A sun low behind the subject, two warps of slow cloud, and film grain.
const FRAGMENT = `
precision highp float;
uniform vec2 r; uniform float t; uniform vec2 sun; uniform float tilt;
float h(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return n(p)*.6+n(p*2.1+3.)*.28+n(p*4.3+7.)*.12;}
void main(){
  vec2 uv=gl_FragCoord.xy/r; vec2 q=vec2((uv.x-sun.x)*r.x/r.y,uv.y-sun.y);
  float w=fbm(q*1.5+vec2(t*.05,-t*.03));
  float w2=fbm(q*2.2+w*1.7+vec2(-t*.04,t*.05));
  float d=length(q*vec2(.8,1.))+(w2-.5)*.5+max(0.,uv.y-sun.y-.1)*tilt;
  vec3 yolk=vec3(1.,.80,.42),amber=vec3(1.,.60,.24),coral=vec3(1.,.36,.23),dusk=vec3(.42,.23,.92),night=vec3(.12,.06,.22);
  vec3 c=mix(yolk,amber,smoothstep(.04,.34,d));
  c=mix(c,coral,smoothstep(.24,.5,d));
  c=mix(c,dusk,smoothstep(.44,.8,d));
  c=mix(c,night,smoothstep(.85,1.6,d));
  c+=(h(gl_FragCoord.xy+fract(t)*61.)-.5)*.08;
  gl_FragColor=vec4(c,1.);
}`;

/**
 * Living sunrise. The CSS gradient underneath is what people see when WebGL
 * is missing, so the page never depends on it. Runs at half resolution, stops
 * off screen, and holds still for people who prefer reduced motion.
 */
export function Dawn({
  className,
  sunX = 0.5,
  sunY = 0.42,
  tilt = 0,
}: {
  className?: string;
  sunX?: number;
  sunY?: number;
  /** Pulls night down from the top edge, so a title there stays readable. */
  tilt?: number;
}) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const gl = canvas?.getContext("webgl", { antialias: false, alpha: false });
    if (!canvas || !gl) return;

    const program = gl.createProgram();
    for (const [type, source] of [
      [gl.VERTEX_SHADER, VERTEX],
      [gl.FRAGMENT_SHADER, FRAGMENT],
    ] as const) {
      const shader = gl.createShader(type);
      if (!shader) return;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const at = gl.getAttribLocation(program, "p");
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    const size = gl.getUniformLocation(program, "r");
    const time = gl.getUniformLocation(program, "t");
    gl.uniform2f(gl.getUniformLocation(program, "sun"), sunX, sunY);
    gl.uniform1f(gl.getUniformLocation(program, "tilt"), tilt);

    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const started = performance.now();
    let frame = 0;
    let visible = false;

    const draw = () => {
      gl.uniform1f(time, 20 + (performance.now() - started) / 1000);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const loop = () => {
      draw();
      frame = visible && !still ? requestAnimationFrame(loop) : 0;
    };
    const resize = new ResizeObserver(([entry]) => {
      canvas.width = Math.max(2, Math.round(entry.contentRect.width / 2));
      canvas.height = Math.max(2, Math.round(entry.contentRect.height / 2));
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(size, canvas.width, canvas.height);
      draw();
      canvas.style.opacity = "1";
    });
    const seen = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible && !frame) loop();
    });
    resize.observe(canvas);
    seen.observe(canvas);

    return () => {
      cancelAnimationFrame(frame);
      resize.disconnect();
      seen.disconnect();
    };
  }, [sunX, sunY, tilt]);

  return (
    <div
      aria-hidden
      className={cn("absolute inset-0 overflow-hidden", className)}
      style={{
        background: `radial-gradient(120% 110% at ${sunX * 100}% ${100 - sunY * 100}%, #ffcc6b 0%, #ff993d 20%, #ff5b3a 40%, #6a3df0 72%, #1f0f38 100%)`,
      }}
    >
      <canvas ref={ref} className="h-full w-full opacity-0 transition-opacity duration-700" />
    </div>
  );
}
