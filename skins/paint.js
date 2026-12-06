// Paint for the skins: per-vertex colours from simple rules on the skin's shape.
// Head pieces are in the head frame (pivot at the origin), body pieces in the robot frame.
// h = height above the bare skin surface (core + gap + wall): > 0 raised relief, < 0 recessed.
const PAINT = (() => {
  const se = (d, a, b, ct, cb, E, g) => {
    const c = d[2] >= 0 ? ct + g : cb + g;
    return Math.pow(Math.pow(Math.abs(d[0] / (a + g)), E) + Math.pow(Math.abs(d[1] / (b + g)), E) + Math.pow(Math.abs(d[2] / c), E), -1 / E);
  };
  const HEAD = {c: [0, 0, 2], a: 41.04, b: 58.63, ct: 46.91, cb: 46.91};
  const BODY = {c: [2, 0, 32], a: 55.4, b: 39.57, ct: 31.66, cb: 39.57};
  function geo(p, S) {
    const v = [p[0] - S.c[0], p[1] - S.c[1], p[2] - S.c[2]], r = Math.hypot(...v) || 1, d = v.map(x => x / r);
    const h = r - se(d, S.a, S.b, S.ct, S.cb, 2.5, 1.9);
    const lat = Math.asin(d[2]) * 180 / Math.PI, lon = Math.atan2(d[1], d[0]) * 180 / Math.PI;
    return {x: p[0], y: p[1], z: p[2], h, lat, lon, alon: Math.abs(lon)};
  }
  const ell = (g, lo, la, rl, ra) => Math.hypot((g.alon - lo) / rl, (g.lat - la) / ra);
  const mix = (a, b, t) => { const A = new THREE.Color(a), B = new THREE.Color(b); return A.lerp(B, Math.max(0, Math.min(1, t))).getHex(); };
  // shade: recesses a little darker, so the relief reads under flat light
  const shade = (c, g) => g.h < -0.1 ? mix(c, 0x000000, Math.min(0.28, -g.h * 0.35)) : c;
  const R = {
    panda: {
      head: g => {
        if (g.z > 53 || (g.h > 2 && Math.abs(g.y) > 30 && g.z > 22)) return 0x1d1e22;                        // ears
        if (g.x > 0 && ell(g, 30, -12, 31, 25) < 1) return 0x1d1e22;                                         // eye patches
        if (g.alon < 6 && g.lat < -30 && g.lat > -38 && g.x > 0) return 0x1d1e22;                            // nose
        if (ell(g, 52, -30, 7, 5) < 1) return 0xf2b8c4;                                                      // cheeks
        return shade(0xf6f5f0, g);
      },
      body: g => shade(0x26282d, g),
    },
    calabaza: {
      head: g => {
        if (g.z > 58 && Math.abs(g.y) < 16 && Math.abs(g.x) < 18) return mix(0x5e7a2c, 0x7a5a2a, (g.z - 58) / 14); // stem
        return shade(mix(0xf08a2a, 0xd8661c, -g.h * 1.2), g);
      },
      body: g => shade(mix(0xf08a2a, 0xd8661c, -g.h * 1.2), g),
    },
    daifuku: {
      head: g => {
        if (g.z > 57.5) return 0x6f9e48;                                                                     // leaves
        if (g.z > 47 && Math.abs(g.y) < 28 && Math.abs(g.x) < 28 && g.h > 0.35) return 0xf4a9bd;                                                       // sakura on top
        if (ell(g, 50, -28, 8, 6) < 1) return 0xf6a2b5;                                                      // cheeks
        if (g.x > 0 && g.lat < -20 && g.alon < 20 && g.h < -0.12) return 0x6b4a4a;                           // mouth
        return shade(0xfdf5f2, g);
      },
      body: g => shade(g.h > 0.6 ? 0xf7cdd7 : 0xefb6c4, g),
    },
    muneco_nieve: {
      head: g => {
        if (g.x > 41 && Math.hypot(g.y, (g.z + 9.8) + (g.x - 42.4) * 0.21) < 7.2) return mix(0xf28c28, 0xe0701a, (g.x - 42) / 24); // carrot
        if (g.x > 0 && g.lat < -22 && g.alon < 32 && g.h > 0.35) return 0x26272c;                           // coal smile
        if (ell(g, 50, -27, 7, 5.5) < 1) return 0xf7b3c0;                                                    // cheeks
        return shade(0xf8fafd, g);
      },
      body: g => {
        if (g.z > 56.5) return (Math.floor((g.x + 60) / 9) % 2) ? 0xd23b3f : 0xb32a33;                       // scarf
        if (g.x > 30 && g.y > 14 && g.z > 44) return 0xd23b3f;                                               // scarf ends
        if (g.x > 30 && g.h > 0.7) return 0x26272c;                                                          // coal buttons
        return shade(0xf8fafd, g);
      },
    },
    astronauta: {
      head: g => {
        if (g.z > 58 && Math.abs(g.x) < 9 && Math.abs(g.y) < 9) return 0xff6a3d;                             // antenna tip
        if (g.x > 0 && ell(g, 0, -8, 58, 24) < 1 && g.h < 1.0) return 0x24304d;                              // visor
        if (g.h > 2.5) return 0xc9ced6;                                                                      // ear pods and trims
        return shade(0xf3f5f8, g);
      },
      body: g => g.x < -32 ? shade(0xc9ced6, g) : (g.h > 1.2 ? 0xd3d8e0 : shade(0xf3f5f8, g)),
    },
    gato: {
      head: g => {
        if (g.z > 46 && g.x > 2 && Math.abs(g.y) > 18 && g.h > 1) return 0xf4a6b8;                          // inner ears
        if (g.x > 0 && g.alon < 8 && g.lat > -36 && g.lat < -25 && g.h > 11.3) return 0xee8fa6;                   // nose
        if (g.x > 0 && (ell(g, 30, -34, 18, 6) < 1 && g.h > 11.3 || g.lat < -44 && g.alon < 40)) return shade(0xfff1dc, g); // whisker pads, chin
        return shade(0xf2a24c, g);
      },
      body: g => {
        if (g.z < 26 && ((g.x > 38 && Math.abs(g.y) > 10) || g.x < -52)) return 0xfff1dc;                     // paws, front and back
        if (g.x > 20 && Math.hypot(g.y / 22, (g.z - 44) / 16) < 1) return shade(0xfff1dc, g);                 // chest
        if (g.x < -20 && Math.floor((g.x + 60) / 8) % 2 === 0) return shade(0xd27428, g);                      // back stripes
        return shade(0xf2a24c, g);
      },
    },
    perro: {
      head: g => {
        if (Math.abs(g.y) > 46 && g.h > 2.5 && g.z > -14) return shade(0x8a5634, g);                           // floppy ears
        if (g.x > 0 && g.alon < 9 && g.lat > -38 && g.lat < -26 && g.h > 9.6) return 0x24201f;                 // nose
        if (g.x > 0 && ell(g, 0, -33, 18, 10) < 1 && g.h > 2) return shade(0xfff4e6, g);                       // muzzle
        if (g.x > 0 && ell(g, 34, -10, 13, 15) < 1 && g.y > 0) return shade(0xb0784a, g);                      // patch round one eye
        return shade(0xeccb9c, g);
      },
      body: g => {
        if (g.y > 42 && Math.hypot(g.x - 20, g.z - 54) < 8) return 0xf2c23c;                                    // tag, on the left shoulder
        if (g.z > 56.5) return 0xd2343c;                                                                        // collar
        if (g.x > 20 && Math.hypot(g.y / 22, (g.z - 44) / 12) < 1) return shade(0xfff4e6, g);                 // chest
        return shade(0xeccb9c, g);
      },
    },
    murcielago: {
      head: g => {
        if (g.z > 48 && g.x > 2 && Math.abs(g.y) > 24) return 0xd99bbd;                                      // inner ears
        return shade(0x5a4875, g);
      },
      body: g => (g.x > 22 && Math.abs(g.y) < 24) ? shade(0x8a77a6, g) : shade(0x4b3b63, g),
      wing: g => g.z > 60 ? 0x2a2038 : 0x3c2f52,
    },
  };
  // colour for one vertex of a piece; null if the skin has no rule for it
  return (skin, piece, p) => {
    const r = R[skin]; if (!r) return null;
    if (piece.startsWith('wing')) return r.wing ? r.wing({x: p[0], y: p[1], z: p[2]}) : null;
    const inHead = !/Chest|Back/.test(piece);
    return inHead ? r.head(geo(p, HEAD)) : r.body(geo(p, BODY));
  };
})();
