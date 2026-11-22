---
name: tiktok-modeling-textures
description: Procedural 3D modeling and PBR materials for TikTok renders in Blender 5.3 with studio_lib - organic and geometric objects (rings, spheres, rounded cubes, rocks, radial arrays, displacement), realistic glass, translucent jelly, chrome, gold, glossy plastic, stone, concrete, marble and backdrops. Use when the brief names objects, shapes, textures or materials ("verre transparent", "métal chromé", "pierre", "béton", "texture réaliste", "PBR", "modélisation procédurale", "objet organique").
---

# Modeling & materials

All builders are data-API based (headless-safe) and return the object. `import studio_lib as S`.

## Geometry
| Need | Call |
|---|---|
| Ring / donut / torus (hole = major − minor) | `S.torus(name, major, minor, major_seg=128, minor_seg=40, loc, rot)` |
| Soft-body-ready ball (even triangles) | `S.sphere(name, radius, subdiv=4)` |
| Smooth render ball (rigid, glass, chrome) | `S.uv_sphere(name, radius, 64, 32)` |
| Rounded cube / tile / domino | `S.cube(name, size=(x,y,z), bevel=0.02, segments=4)` |
| Cylinder / pillar / coin | `S.cylinder(name, radius, depth, 64)` |
| Infinite studio backdrop | `S.cyclorama(y_wall=3.5)` (floor z=0, wall at +Y; front-facing shots) |
| Round stage for orbits/turntables | `S.floor_disc(radius=15)` + `world_color` of the same tone |
| Organic / rocky surface | `S.add_displace(ob, strength=0.02, scale=0.25)` (needs dense mesh) |
| Smooth subdivision | `S.add_subsurf(ob, levels, render_levels)` |
| Bevelled hard edges (catch highlights!) | `S.add_bevel(ob, width, segments)` |
| Radial repetition (flower, gear, crown) | `S.array_circle(ob, count, radius)` |
| Scatter / fields / complex procedural | Geometry Nodes - follow `blender-geometry-nodes` (EL4CTEO) |
| Hard-surface details / booleans | `blender-hardsurface-modeling` ; sculpted organics: `blender-sculpting` |
Rules: real-world size (m); apply scale before physics/bevel; ≥ 64 segments on anything round the camera
sees closely; bevel every hard edge (pure 90° edges look CG).

## Materials (Principled BSDF, Blender 5.x sockets)
| Look | Call | Tips |
|---|---|---|
| Clear glass / crystal | `S.mat_glass("Glass", "#ffffff", roughness=0, ior=1.45, dispersion=0.02)` | needs `render_quality("glass")` (32 transmission bounces + caustics) and something behind it to refract |
| Coloured translucent jelly/gummy ✔ | `S.mat_translucent("Jelly", "#e3122b", transmission=.8, sss=.3, roughness=.08)` | coat 0.5 gives the wet highlight |
| Mirror chrome | `S.mat_chrome()` | lives on reflections: use `studio_lights("product")` (strip lights) |
| Brushed / tinted metal, gold | `S.mat_metal("Steel", "#c8c8c8", .3)`, `S.mat_gold()` | |
| Glossy plastic / candy | `S.mat_plastic("P", "#ff3355", roughness=.25, coat=.6)` | |
| Stone ✔ | `S.mat_stone("Stone", scale=1.4, cracks=.45)` | procedural noise + warped voronoi cracks + bump; pair with `add_displace` |
| Concrete | `S.mat_concrete()` | |
| Marble | `S.mat_marble()` | |
| Clay (look-dev / build-up reveal) | `S.mat_clay()` | |
| Emissive / neon | `S.mat_emission("Neon", "#66ccff", 8)` | |
| Backdrop | `S.mat_backdrop("Backdrop", "#d9cfc2", .55)` | muted warm greys/pastels keep the hero colour popping |
Colours are hex sRGB (converted to linear). Assign with `S.assign(ob, mat)`.

## Art direction (RenderX feel)
- One saturated hero colour; set/backdrop desaturated; at most 3 materials on screen.
- Contrast pairs that read instantly: soft vs hard (jelly vs stone), glass vs matte, chrome vs concrete.
- Highlights sell materials: bevels + area lights + glossy coat. Roughness 0.05-0.15 for "wet/new".
- Texture scale must match object size: stone `scale` 1-2 on a 1 m object; too large reads as tiles,
  too small reads as noise. Verify on a 30 % still before the final render.
- External textures/HDRIs: Poly Haven is blocked in this environment - stay procedural (or use files the
  user provides via `blender-pbr-materials`).
