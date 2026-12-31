/**
 * Moves the rooster of public/landing/rooster-*.webp. One picture, no
 * layers: the shader bends it. The head turns on the neck, the eyes follow,
 * the lids drop, the beak opens, and the comb and wattles arrive late, as
 * loose skin does. One hand can call you over: it bends at the wrist and the
 * fingers curl. Measures are in the pixels of the original drawing.
 */

export type Mood = "idle" | "think" | "talk";

type Box = { x: number; y: number; w: number; h: number };
export type Scene = { src: string; still: string; /** What the file covers. */ art: Box; /** What is shown, with room to move. */ view: Box; round?: boolean; /** The right hand is free and beckons. */ calls?: boolean };

const BUST = { src: "/landing/rooster-bust.webp", art: { x: 360, y: 0, w: 680, h: 620 }, view: { x: 360, y: -30, w: 680, h: 650 } };

export const SCENES = {
  bust: { ...BUST, still: BUST.src },
  /** Same bust in the disc of the chat button, without the tail and the logo it would cut in half. */
  button: { ...BUST, src: "/landing/rooster-chat.webp", still: "/landing/rooster-button.webp", round: true },
  /** Both hands, for the top of the landing. */
  hands: {
    src: "/landing/rooster-hands.webp",
    still: "/landing/rooster-hands.webp",
    art: { x: 111, y: 21, w: 1193, h: 691 },
    view: { x: 111, y: -9, w: 1173, h: 721 },
  },
  /** One hand calls you over, for the sign-in pages. */
  come: {
    src: "/landing/rooster-hands.webp",
    still: "/landing/rooster-hands.webp",
    art: { x: 111, y: 21, w: 1193, h: 691 },
    view: { x: 111, y: -9, w: 1193, h: 721 },
    calls: true,
  },
} satisfies Record<string, Scene>;

const VERTEX = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";

const FRAGMENT = `
precision highp float;
uniform sampler2D art;uniform vec2 size;uniform vec4 view;uniform vec4 box;uniform float weigh;uniform vec4 look;uniform vec4 pose;uniform vec4 loose;uniform float clip;uniform float shut;uniform vec3 call;
// The picture is cut at the bottom, so its last row goes on for ever.
vec4 pick(vec2 q){vec2 t=(q-box.xy)/box.zw;
  return texture2D(art,clamp(t,.001,.999))*step(0.,t.x)*step(t.x,1.)*step(0.,t.y);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float blob(vec2 q,vec2 c,vec2 r){vec2 d=(q-c)/r;return exp(-dot(d,d));}
vec2 about(vec2 q,vec2 hub,float a){return rot(-a)*(q-hub)+hub;}
// Bends the hand at the wrist, then the fingers at the knuckles.
vec2 beckon(vec2 q){
  vec2 d=q-vec2(1050.,665.);
  q=about(q,vec2(1050.,665.),call.x*smoothstep(8.,62.,d.x*.55-d.y*.83)*smoothstep(1002.,1040.,q.x));
  d=q-vec2(1120.,618.);
  return about(q,vec2(1120.,618.),call.y*smoothstep(6.,95.,d.x*.93-d.y*.1));
}
float lid=0.,edge=0.;
void eye(inout vec2 q,vec2 c,vec2 r,vec2 iris,float closed){
  vec2 d=(q-c)/r;float inside=1.-smoothstep(.86,1.02,length(d));
  float low=mix(-1.25,1.05,closed)-.18*d.x*d.x;
  float over=inside*(1.-smoothstep(low-.1,low+.06,d.y))*step(.02,closed);
  lid=max(lid,over);edge=max(edge,inside*step(.02,closed)*(1.-smoothstep(.0,.16,abs(d.y-low))));
  q-=look.zw*(1.-smoothstep(9.,17.,length(q-iris-look.zw)))*inside;
}
void main(){
  vec2 uv=gl_FragCoord.xy/size,p=view.xy+vec2(uv.x,1.-uv.y)*view.zw,q=p;
  if(call.z>.5)q=beckon(q);
  float neck=1.-smoothstep(395.,560.,p.y);
  q.y+=pose.w*3.5*(1.-neck);
  // one hand up, the other down, like a pair of scales
  float side=(p.x-700.)/420.;
  q.y-=weigh*(call.z>.5&&side>0.?0.:1.)*sign(side)*smoothstep(.38,1.,abs(side))*(1.-smoothstep(645.,712.,p.y));
  vec2 hub=vec2(700.,500.);
  q=mix(q,rot(-pose.x)*(q-hub-vec2(0.,pose.y))+hub,neck);
  // turning: the middle of the face travels further than its outline
  q-=look.xy*vec2(29.,17.)*exp(-pow(length((q-vec2(700.,275.))/vec2(120.,165.)),4.));
  // comb and wattles
  float up=clamp((205.-q.y)/185.,0.,1.);
  q.x-=loose.x*up*up;q.y-=loose.y*up;
  q-=loose.zw*(blob(q,vec2(655.,430.),vec2(42.,46.))+blob(q,vec2(746.,430.),vec2(42.,46.)));
  // beak: everything under the upper half slides down, most in the middle
  float mouth=(1.-smoothstep(8.,72.,abs(q.x-700.)))*smoothstep(300.,372.,q.y)*(1.-smoothstep(384.,470.,q.y));
  q.y-=pose.z*mouth;
  eye(q,vec2(657.,245.),vec2(18.5,14.5),vec2(660.,246.),shut);
  eye(q,vec2(749.,245.),vec2(19.,15.),vec2(745.5,244.),shut);
  vec4 c=pick(q);
  c.rgb=mix(c.rgb,vec3(.86,.50,.36)*(.78+.26*smoothstep(232.,256.,q.y)),lid);
  c.rgb=mix(c.rgb,vec3(.16,.04,.04),edge*.9);
  if(clip>0.&&p.y>400.)c*=1.-smoothstep(198.,200.5,length(p-vec2(700.,400.)));
  gl_FragColor=c;
}`;

export type Pose = {
  lookX: number; lookY: number; eyeX: number; eyeY: number;
  tilt: number; lift: number; beak: number; breath: number; lid: number;
  combX: number; combY: number; wattleX: number; wattleY: number;
  /** Pixels the right hand is down and the left hand is up. */
  weigh: number;
  /** Radians the free hand is up, and its fingers are curled. */
  hand: number; fingers: number;
};

export const REST: Pose = {
  lookX: 0, lookY: 0, eyeX: 0, eyeY: 0, tilt: 0, lift: 0, beak: 0, breath: 0, lid: 0,
  combX: 0, combY: 0, wattleX: 0, wattleY: 0, weigh: 0, hand: 0, fingers: 0,
};

export function createRig(canvas: HTMLCanvasElement, art: TexImageSource, { art: box, view, round = false, calls = false }: Scene) {
  const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true });
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [type, source] of [
    [gl.VERTEX_SHADER, VERTEX],
    [gl.FRAGMENT_SHADER, FRAGMENT],
  ] as const) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, "a");
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, art);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const at = (name: string) => gl.getUniformLocation(program, name);
  const u = {
    size: at("size"), view: at("view"), look: at("look"), pose: at("pose"),
    loose: at("loose"), clip: at("clip"), lid: at("shut"), box: at("box"), weigh: at("weigh"), call: at("call"),
  };
  return {
    draw(p: Pose) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(u.size, canvas.width, canvas.height);
      gl.uniform4f(u.view, view.x, view.y, view.w, view.h);
      gl.uniform4f(u.box, box.x, box.y, box.w, box.h);
      gl.uniform1f(u.weigh, p.weigh);
      gl.uniform3f(u.call, p.hand, p.fingers, calls ? 1 : 0);
      gl.uniform4f(u.look, p.lookX, p.lookY, p.eyeX, p.eyeY);
      gl.uniform4f(u.pose, p.tilt, p.lift, p.beak, p.breath);
      gl.uniform4f(u.loose, p.combX, p.combY, p.wattleX, p.wattleY);
      gl.uniform1f(u.clip, round ? 1 : 0);
      gl.uniform1f(u.lid, p.lid);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}

const bump = (t: number, from: number, to: number) =>
  t <= from || t >= to ? 0 : Math.sin(((t - from) / (to - from)) * Math.PI) ** 2;

/** Decides what the rooster does. Call `step` once per frame. */
export function createActor() {
  const pose: Pose = { ...REST };
  const speed = { comb: 0, wattle: 0, drop: 0 };
  let mood: Mood = "idle";
  let time = 0;
  let crowAt = -9;
  let blinkAt = 1.8;
  let glanceAt = 1.2;
  let glance = { x: 0, y: 0 };
  let target: { x: number; y: number } | null = null;

  return {
    crow() {
      if (time - crowAt > 2) crowAt = time;
    },
    setMood(next: Mood) {
      mood = next;
    },
    lookAt(next: { x: number; y: number } | null) {
      target = next;
    },
    step(dt: number) {
      time += dt;
      const t = time - crowAt;
      const crow = bump(t, 0.05, 0.6) + bump(t, 0.6, 1.9);
      if (time > glanceAt) {
        // Birds do not sweep their gaze. They snap to a point and hold it.
        glance = Math.random() < 0.6 ? { x: Math.random() * 1.8 - 0.9, y: Math.random() - 0.5 } : { x: 0, y: 0 };
        glanceAt = time + 0.7 + Math.random() * 2.2;
      }
      if (time > blinkAt + 0.18) blinkAt = time + 1.6 + Math.random() * 3.4;
      const want = mood === "think" ? { x: -0.7, y: -0.8 } : (target ?? glance);
      const ease = (from: number, to: number, rate: number) => from + (to - from) * (1 - Math.exp(-rate * dt));

      const before = { tilt: pose.tilt, x: pose.lookX, lift: pose.lift };
      pose.lookX = ease(pose.lookX, want.x, 15);
      pose.lookY = ease(pose.lookY, want.y - crow * 0.9, 15);
      pose.eyeX = ease(pose.eyeX, want.x * 5, 24);
      pose.eyeY = ease(pose.eyeY, want.y * 3, 24);
      pose.tilt = ease(pose.tilt, want.x * 0.085 + (mood === "think" ? -0.09 : 0) + Math.sin(t * 30) * crow * 0.012, 14);
      pose.lift = ease(pose.lift, -crow * 13 + (mood === "talk" ? Math.sin(time * 8) * 2 : 0), 20);
      pose.beak = ease(pose.beak, crow * 21 + (mood === "talk" ? 5 + 7 * Math.sin(time * 17) * Math.sin(time * 5) : -4), 26);
      pose.breath = Math.sin(time * 2.1);
      pose.weigh = 17 * Math.sin(time * 1.15) + 5 * Math.sin(time * 2.7);
      // Up, three "come here", down again, and a pause.
      const turn = time % 5.2;
      const up = Math.min(1, Math.max(0, (turn - 0.5) / 0.55)) * (1 - Math.min(1, Math.max(0, (turn - 3.5) / 0.7)));
      const pull = turn > 1 && turn < 3.55 ? Math.sin((((turn - 1) % 0.85) / 0.85) * Math.PI) ** 1.4 : 0;
      pose.hand = ease(pose.hand, 0.1 + 0.46 * up + 0.05 * pull, 11);
      pose.fingers = ease(pose.fingers, 0.44 * pull - 0.06, 20);
      pose.lid = Math.max(Math.min(1, bump(time, blinkAt, blinkAt + 0.18) * 1.4), Math.min(1, crow * 0.9));

      // Loose skin: springs pushed by the head.
      const push = (pose.tilt - before.tilt) * 620 + (pose.lookX - before.x) * 26;
      const fall = pose.lift - before.lift;
      speed.comb += (-pose.combX * 190 - speed.comb * 9) * dt - push * 6;
      pose.combX = Math.max(-16, Math.min(16, pose.combX + speed.comb * dt));
      speed.wattle += (-pose.wattleX * 120 - speed.wattle * 7) * dt - push * 7;
      pose.wattleX = Math.max(-13, Math.min(13, pose.wattleX + speed.wattle * dt));
      speed.drop += (-pose.wattleY * 150 - speed.drop * 8) * dt - fall * 9;
      pose.wattleY = Math.max(-9, Math.min(9, pose.wattleY + speed.drop * dt));
      pose.combY = pose.wattleY * 0.6;
      return pose;
    },
  };
}
