"""
Blender 4.0.2 — Dimensional Sword Slash -> Universe Rift -> Ultra-Detailed Cosmic Eye (v3)
Anime/Dark-Fantasy Realism:
  - Wet reflective cracked basalt floor + distant jagged monolith pillars + horizon mist
  - Rear 3/4 cloaked swordsman silhouette physically gripping the katana hilt
  - 1 colossal ultra-detailed Eldritch/Cosmic eye:
      * Polar-radial fibrous nebula iris (NOT flat gradient!)
      * Black-hole vertical slit pupil + blazing gold corona edge
      * Glossy wet cornea glass dome catching rift & star reflections
      * Heavy sculpted obsidian orbital brow/eyelid plates + jagged crest horns
  - Soft dusty galaxy glow (no solid marble donut) + branching rift lightning arcs

Modes:
  --mode sheet   : 6-frame contact sheet preview (540x960 @ 28 spp)
  --mode render  : Full animation range (--start N --end M --res WxH --samples S --gpu cpu|0|1|all)
"""

import argparse
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["sheet", "render"], default="sheet")
    p.add_argument("--out", default="/home/antigravity/truebink/slash_rift/renders_v3")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=120)
    p.add_argument("--res", default="540x960")
    p.add_argument("--samples", type=int, default=28)
    p.add_argument("--gpu", default="cpu", help="cpu | 0 | 1 | all")
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth(obj):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True


def setup_render(res_w, res_h, samples, gpu_mode="cpu"):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = -0.15

    if gpu_mode == "cpu":
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = False
    else:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for idx, d in enumerate(prefs.devices):
            if d.type == "CUDA":
                d.use = True if gpu_mode == "all" else (str(idx) == str(gpu_mode))
            else:
                d.use = False
        scene.cycles.device = "CUDA"
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            scene.cycles.use_denoising = True
        except Exception:
            scene.cycles.use_denoising = False

    # Moonlit storm-indigo sky gradient (anime night horizon!)
    world = bpy.data.worlds.new("AnimeStormWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.028, 0.068, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.008, 0.014, 0.038, 1.0)
    ramp.color_ramp.elements[-1].position = 0.72
    ramp.color_ramp.elements[-1].color = (0.002, 0.004, 0.012, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Compositor: controlled Fog Glow bloom
    scene.use_nodes = True
    c = scene.node_tree
    c.nodes.clear()
    rl = c.nodes.new("CompositorNodeRLayers")
    glare = c.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.4
    glare.size = 7
    glare.mix = -0.30
    comp = c.nodes.new("CompositorNodeComposite")
    c.links.new(rl.outputs["Image"], glare.inputs["Image"])
    c.links.new(glare.outputs["Image"], comp.inputs["Image"])


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def make_emission_mat(name, color, strength=10.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_wet_basalt_floor_mat():
    """Wet mirror-puddle dark basalt floor reflecting slash & cosmic rift glow."""
    m = bpy.data.materials.new("WetBasaltFloor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.018, 0.028, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.20

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Puddle mask
    n_pud = nt.nodes.new("ShaderNodeTexNoise")
    n_pud.inputs["Scale"].default_value = 0.85
    n_pud.inputs["Detail"].default_value = 6.0
    n_pud.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_pud.inputs["Vector"])

    r_rough = nt.nodes.new("ShaderNodeValToRGB")
    r_rough.color_ramp.elements[0].position = 0.36
    r_rough.color_ramp.elements[0].color = (0.035, 0.035, 0.035, 1.0)  # glossy puddle mirror!
    r_rough.color_ramp.elements[1].position = 0.62
    r_rough.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)     # damp rock
    nt.links.new(n_pud.outputs["Fac"], r_rough.inputs["Fac"])
    nt.links.new(r_rough.outputs["Color"], bsdf.inputs["Roughness"])

    # Stone cracks bump (attenuated in puddles)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 2.6
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_rock_pillar_mat():
    m = bpy.data.materials.new("BasaltPillar")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.019, 0.032, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.12
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4.2
    n.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_cloak_mat():
    """Heavy dark indigo-charcoal anime warrior fabric with subtle Fresnel rim light."""
    m = bpy.data.materials.new("WarriorCloak")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.035, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.05
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 24.0
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_blade_steel():
    m = bpy.data.materials.new("SwordSteel")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.82, 0.88, 0.96, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.12
    return m


def make_reality_wall_mat():
    """Subtle dark cosmic veil right behind pillars — lets wet floor & moonlight stay visible."""
    m = bpy.data.materials.new("RealityWall")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Dark obsidian sheen with faint translucent falloff at bottom/edges so environment breathes!
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.008, 0.016, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Metallic"].default_value = 0.25

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    # Fade transparency slightly near sides (|x| > 2.4) so distant cliffs & moonlight sky show
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])
    mapr = nt.nodes.new("ShaderNodeMapRange")
    mapr.inputs["From Min"].default_value = 0.5
    mapr.inputs["From Max"].default_value = 5.5
    mapr.inputs["To Min"].default_value = 0.94
    mapr.inputs["To Max"].default_value = 0.18
    nt.links.new(abs_x.outputs["Value"], mapr.inputs["Value"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mapr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def make_slash_arc_mat():
    m = bpy.data.materials.new("SlashArcMat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    ru = nt.nodes.new("ShaderNodeValToRGB")
    ru.color_ramp.elements[0].position = 0.04
    ru.color_ramp.elements[0].color = (0, 0, 0, 1)
    eu = ru.color_ramp.elements.new(0.75)
    eu.color = (1, 1, 1, 1)
    ru.color_ramp.elements[-1].position = 0.99
    ru.color_ramp.elements[-1].color = (0, 0, 0, 1)
    nt.links.new(sep.outputs["X"], ru.inputs["Fac"])

    rv = nt.nodes.new("ShaderNodeValToRGB")
    rv.color_ramp.elements[0].position = 0.06
    rv.color_ramp.elements[0].color = (0, 0, 0, 1)
    ev = rv.color_ramp.elements.new(0.84)
    ev.color = (1, 1, 1, 1)
    rv.color_ramp.elements[-1].position = 1.0
    rv.color_ramp.elements[-1].color = (0.18, 0.18, 0.18, 1)
    nt.links.new(sep.outputs["Y"], rv.inputs["Fac"])

    col = nt.nodes.new("ShaderNodeValToRGB")
    col.color_ramp.elements[0].position = 0.12
    col.color_ramp.elements[0].color = (0.42, 0.06, 0.98, 1)
    ec = col.color_ramp.elements.new(0.56)
    ec.color = (0.06, 0.78, 1.0, 1)
    col.color_ramp.elements[-1].position = 0.88
    col.color_ramp.elements[-1].color = (0.98, 0.99, 1.0, 1)
    nt.links.new(sep.outputs["Y"], col.inputs["Fac"])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 20.0, 1.0)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(ru.outputs["Color"], m1.inputs[0])
    nt.links.new(rv.outputs["Color"], m1.inputs[1])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.82
    mr.inputs["To Min"].default_value = 0.25
    mr.inputs["To Max"].default_value = 1.4
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(mr.outputs["Result"], m2.inputs[1])

    cl = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(m2.outputs["Value"], cl.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 16.0
    nt.links.new(col.outputs["Color"], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cl.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return m


def make_universe_backdrop_mat():
    m = bpy.data.materials.new("UniverseCosmos")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.40
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.56
    n1.inputs["Distortion"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    r1 = nt.nodes.new("ShaderNodeValToRGB")
    r1.color_ramp.elements[0].position = 0.42
    r1.color_ramp.elements[0].color = (0.001, 0.001, 0.005, 1)
    e1 = r1.color_ramp.elements.new(0.60)
    e1.color = (0.06, 0.016, 0.20, 1)
    e2 = r1.color_ramp.elements.new(0.76)
    e2.color = (0.02, 0.14, 0.36, 1)
    r1.color_ramp.elements[-1].position = 0.90
    r1.color_ramp.elements[-1].color = (0.42, 0.05, 0.28, 1)
    nt.links.new(n1.outputs["Fac"], r1.inputs["Fac"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 20.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    sr = nt.nodes.new("ShaderNodeValToRGB")
    sr.color_ramp.elements[0].position = 0.0
    sr.color_ramp.elements[0].color = (1.0, 0.96, 0.92, 1)
    sr.color_ramp.elements[1].position = 0.030
    sr.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs["Distance"], sr.inputs["Fac"])

    sm = nt.nodes.new("ShaderNodeVectorMath")
    sm.operation = "SCALE"
    sm.inputs["Scale"].default_value = 14.0
    nt.links.new(sr.outputs["Color"], sm.inputs[0])

    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(r1.outputs["Color"], add.inputs[0])
    nt.links.new(sm.outputs["Vector"], add.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.6
    nt.links.new(add.outputs["Vector"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_soft_galaxy_halo_mat():
    """Soft dusty cosmic corona glow behind the giant eye (replaces solid marble torus)."""
    m = bpy.data.materials.new("GalaxyHalo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Ring radial distance via length
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(mp.outputs["Vector"], ln.inputs[0])

    # Bell curve around r=0.58
    ring_r = nt.nodes.new("ShaderNodeValToRGB")
    ring_r.color_ramp.elements[0].position = 0.25
    ring_r.color_ramp.elements[0].color = (0, 0, 0, 1)
    er = ring_r.color_ramp.elements.new(0.56)
    er.color = (1, 1, 1, 1)
    ring_r.color_ramp.elements[-1].position = 0.92
    ring_r.color_ramp.elements[-1].color = (0, 0, 0, 1)
    nt.links.new(ln.outputs["Value"], ring_r.inputs["Fac"])

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 5.5
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Distortion"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    col = nt.nodes.new("ShaderNodeValToRGB")
    col.color_ramp.elements[0].position = 0.30
    col.color_ramp.elements[0].color = (0.18, 0.05, 0.52, 1)
    ec = col.color_ramp.elements.new(0.58)
    ec.color = (0.85, 0.16, 0.35, 1)
    col.color_ramp.elements[-1].position = 0.82
    col.color_ramp.elements[-1].color = (1.0, 0.58, 0.18, 1)
    nt.links.new(n.outputs["Fac"], col.inputs["Fac"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(ring_r.outputs["Color"], mul.inputs[0])
    nt.links.new(n.outputs["Fac"], mul.inputs[1])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.08
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 0.75
    nt.links.new(mul.outputs["Value"], mr.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 3.2
    nt.links.new(col.outputs["Color"], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return m


def make_ultra_detailed_iris_mat():
    """
    Movie-grade Eldritch Cosmic Iris:
      - Polar-radial fibrous energy filaments radiating from center
      - Deep infinite black-hole vertical slit pupil
      - Blazing gold photon corona hugging the slit
      - Rich fibrous amber -> blood crimson -> dark void limbal ring
    """
    m = bpy.data.materials.new("UltraCosmicIris")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Polar angle atan2(z, x) for radial iris fibers!
    atan = nt.nodes.new("ShaderNodeMath")
    atan.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Z"], atan.inputs[0])
    nt.links.new(sep.outputs["X"], atan.inputs[1])

    # Radial distance r = sqrt(x^2 + z^2)
    comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb_xz.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb_xz.inputs["Y"])
    rad = nt.nodes.new("ShaderNodeVectorMath")
    rad.operation = "LENGTH"
    nt.links.new(comb_xz.outputs["Vector"], rad.inputs[0])

    # Build polar vector (angle*high_scale, rad*low_scale, 0) -> stretched fibrous strands!
    ang_sc = nt.nodes.new("ShaderNodeMath")
    ang_sc.operation = "MULTIPLY"
    nt.links.new(atan.outputs["Value"], ang_sc.inputs[0])
    ang_sc.inputs[1].default_value = 9.5

    rad_sc = nt.nodes.new("ShaderNodeMath")
    rad_sc.operation = "MULTIPLY"
    nt.links.new(rad.outputs["Value"], rad_sc.inputs[0])
    rad_sc.inputs[1].default_value = 1.6

    pvec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(ang_sc.outputs["Value"], pvec.inputs["X"])
    nt.links.new(rad_sc.outputs["Value"], pvec.inputs["Y"])

    # Primary radial fibers
    nf1 = nt.nodes.new("ShaderNodeTexNoise")
    nf1.inputs["Scale"].default_value = 3.6
    nf1.inputs["Detail"].default_value = 12.0
    nf1.inputs["Roughness"].default_value = 0.65
    nf1.inputs["Distortion"].default_value = 0.45
    nt.links.new(pvec.outputs["Vector"], nf1.inputs["Vector"])

    # Secondary fine cosmic veins
    nf2 = nt.nodes.new("ShaderNodeTexNoise")
    nf2.inputs["Scale"].default_value = 11.0
    nf2.inputs["Detail"].default_value = 8.0
    nf2.inputs["Roughness"].default_value = 0.7
    nt.links.new(pvec.outputs["Vector"], nf2.inputs["Vector"])

    fmix = nt.nodes.new("ShaderNodeMath")
    fmix.operation = "MULTIPLY"
    nt.links.new(nf1.outputs["Fac"], fmix.inputs[0])
    nt.links.new(nf2.outputs["Fac"], fmix.inputs[1])

    # Sharp black-hole vertical slit mask
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])

    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], abs_z.inputs[0])

    sq_z = nt.nodes.new("ShaderNodeMath")
    sq_z.operation = "POWER"
    nt.links.new(abs_z.outputs["Value"], sq_z.inputs[0])
    sq_z.inputs[1].default_value = 2.1

    slit_taper = nt.nodes.new("ShaderNodeMath")
    slit_taper.operation = "MULTIPLY"
    nt.links.new(sq_z.outputs["Value"], slit_taper.inputs[0])
    slit_taper.inputs[1].default_value = 0.24

    slit_d = nt.nodes.new("ShaderNodeMath")
    slit_d.operation = "ADD"
    nt.links.new(abs_x.outputs["Value"], slit_d.inputs[0])
    nt.links.new(slit_taper.outputs["Value"], slit_d.inputs[1])

    # Combine fibrous intensity with radial iris gradient (dark limbal outer ring!)
    rad_fall = nt.nodes.new("ShaderNodeValToRGB")
    rad_fall.color_ramp.elements[0].position = 0.14
    rad_fall.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ef = rad_fall.color_ramp.elements.new(0.68)
    ef.color = (0.72, 0.72, 0.72, 1.0)
    rad_fall.color_ramp.elements[-1].position = 0.96
    rad_fall.color_ramp.elements[-1].color = (0.04, 0.04, 0.04, 1.0)
    nt.links.new(rad.outputs["Value"], rad_fall.inputs["Fac"])

    fiber_boost = nt.nodes.new("ShaderNodeMapRange")
    fiber_boost.inputs["From Min"].default_value = 0.12
    fiber_boost.inputs["From Max"].default_value = 0.56
    fiber_boost.inputs["To Min"].default_value = 0.18
    fiber_boost.inputs["To Max"].default_value = 1.65
    nt.links.new(fmix.outputs["Value"], fiber_boost.inputs["Value"])

    # Iris fiery cosmic color palette driven by radial fibers
    iris_col = nt.nodes.new("ShaderNodeValToRGB")
    iris_col.color_ramp.elements[0].position = 0.14
    iris_col.color_ramp.elements[0].color = (0.16, 0.01, 0.04, 1.0)  # dark wine void
    ic1 = iris_col.color_ramp.elements.new(0.36)
    ic1.color = (0.78, 0.05, 0.06, 1.0)                              # deep blood crimson
    ic2 = iris_col.color_ramp.elements.new(0.62)
    ic2.color = (1.0, 0.28, 0.03, 1.0)                               # molten solar orange
    iris_col.color_ramp.elements[-1].position = 0.88
    iris_col.color_ramp.elements[-1].color = (1.0, 0.82, 0.22, 1.0)  # blazing gold filaments
    nt.links.new(fiber_boost.outputs["Result"], iris_col.inputs["Fac"])

    # Apply dark outer limbal vignette
    iris_dark = nt.nodes.new("ShaderNodeVectorMath")
    iris_dark.operation = "MULTIPLY"
    nt.links.new(iris_col.outputs["Color"], iris_dark.inputs[0])
    nt.links.new(rad_fall.outputs["Color"], iris_dark.inputs[1])

    # Crisp slit pupil mask (0 inside black hole slit, blazing gold photon corona right on rim!)
    slit_mask = nt.nodes.new("ShaderNodeValToRGB")
    slit_mask.color_ramp.elements[0].position = 0.10
    slit_mask.color_ramp.elements[0].color = (0, 0, 0, 1)
    slit_mask.color_ramp.elements[1].position = 0.145
    slit_mask.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(slit_d.outputs["Value"], slit_mask.inputs["Fac"])

    corona = nt.nodes.new("ShaderNodeValToRGB")
    corona.color_ramp.elements[0].position = 0.095
    corona.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr1 = corona.color_ramp.elements.new(0.135)
    cr1.color = (1.0, 0.90, 0.42, 1)  # blazing gold photon ring!
    corona.color_ramp.elements[-1].position = 0.22
    corona.color_ramp.elements[-1].color = (0, 0, 0, 1)
    nt.links.new(slit_d.outputs["Value"], corona.inputs["Fac"])

    masked = nt.nodes.new("ShaderNodeVectorMath")
    masked.operation = "MULTIPLY"
    nt.links.new(iris_dark.outputs["Vector"], masked.inputs[0])
    nt.links.new(slit_mask.outputs["Color"], masked.inputs[1])

    final_col = nt.nodes.new("ShaderNodeVectorMath")
    final_col.operation = "ADD"
    nt.links.new(masked.outputs["Vector"], final_col.inputs[0])
    nt.links.new(corona.outputs["Color"], final_col.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 3.6
    nt.links.new(final_col.outputs["Vector"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_cornea_glass_mat():
    """Physical wet glass cornea catching sharp cyan/violet rift reflections."""
    m = bpy.data.materials.new("WetCornea")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.45
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 1.0
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 1.0
    return m


def make_obsidian_armor_mat():
    """Heavy carved abyssal brow plates with subtle crimson rim glow."""
    m = bpy.data.materials.new("ObsidianArmor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.006, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.48
    bsdf.inputs["Roughness"].default_value = 0.40

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 6.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.55
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.94
    ramp.color_ramp.elements[1].color = (0.55, 0.06, 0.16, 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.8
    return m


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------
def build_environment():
    """Wet reflective cracked basalt floor + distant jagged monolithic pillars."""
    bpy.ops.mesh.primitive_plane_add(size=42.0, location=(0.0, 2.0, -2.05))
    floor = bpy.context.active_object
    floor.name = "WetBasaltFloor"
    floor.data.materials.append(make_wet_basalt_floor_mat())

    pmat = make_rock_pillar_mat()
    pillar_specs = [
        ((-3.8, 3.2, -0.2), (0.85, 0.95, 3.8), (0.04, 0.08, 0.25)),
        ((3.9,  3.8,  0.1), (0.95, 1.05, 4.4), (-0.05, -0.10, -0.35)),
        ((-5.4, 7.5,  0.9), (1.35, 1.25, 5.8), (0.02, 0.05, 0.12)),
        ((5.6,  8.0,  1.2), (1.45, 1.35, 6.2), (-0.03, -0.06, -0.18)),
        ((-2.4, -1.6, -1.45),(0.45, 0.45, 0.85),(0.12, 0.18, 0.4)),
        ((2.7,  -0.9, -1.55),(0.55, 0.48, 0.72),(-0.08, -0.12, -0.3)),
    ]
    for loc, scl, rot in pillar_specs:
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=1.0, radius2=0.58, depth=2.0, location=loc, rotation=rot)
        p = bpy.context.active_object
        p.scale = scl
        p.data.materials.append(pmat)


def build_cloaked_swordsman_and_katana():
    """
    Rear 3/4 dark cloaked warrior silhouette physically gripping the katana hilt!
    Parenting hierarchy:
      WarriorRoot (standing on floor z=-2.05) -> Hood/Shoulders/Cloak/ArmPivot -> HandGrip -> SwordRoot
    """
    wroot = bpy.data.objects.new("WarriorRoot", None)
    bpy.context.collection.objects.link(wroot)
    wroot.location = (-0.82, -3.55, -2.05)

    cmat = make_cloak_mat()

    # Flowing tattered lower cloak (tapered wide skirt sweeping back slightly left)
    bm = bmesh.new()
    rings = []
    segs = 20
    for iz, z in enumerate([0.0, 0.45, 0.92, 1.38]):
        r_x = [0.68, 0.50, 0.36, 0.30][iz]
        r_y = [0.46, 0.32, 0.24, 0.20][iz]
        shift_x = [-0.22, -0.12, -0.04, 0.0][iz]
        shift_y = [-0.18, -0.09, -0.03, 0.0][iz]
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            wave = (0.06 * math.sin(a * 5.0 + z * 2.2)) if iz < 2 else 0.0
            v = bm.verts.new((shift_x + (r_x + wave) * math.cos(a), shift_y + (r_y + wave) * math.sin(a), z))
            ring.append(v)
        rings.append(ring)
    for iz in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([rings[iz][k], rings[iz][kn], rings[iz + 1][kn], rings[iz + 1][k]])
    bm.faces.new(rings[-1])
    me = bpy.data.meshes.new("WarriorCloakMesh")
    bm.to_mesh(me)
    bm.free()
    cloak = bpy.data.objects.new("WarriorCloak", me)
    bpy.context.collection.objects.link(cloak)
    cloak.data.materials.append(cmat)
    smooth(cloak)
    cloak.parent = wroot

    # Broad armored shoulder mantle / scarf wrap
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=(0.0, 0.02, 1.36))
    sh = bpy.context.active_object
    sh.scale = (0.44, 0.24, 0.16)
    sh.data.materials.append(cmat)
    smooth(sh)
    sh.parent = wroot

    # Pointed anime hood / head silhouette (rear 3/4 view)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.19, location=(0.0, 0.03, 1.62))
    head = bpy.context.active_object
    head.scale = (0.95, 1.05, 1.12)
    head.data.materials.append(cmat)
    smooth(head)
    head.parent = wroot

    # Flowing wind-blown crimson scarf tail sweeping left!
    scarf_mat = make_cloak_mat()
    scarf_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.36, 0.03, 0.06, 1.0)
    sc_curve = bpy.data.curves.new("ScarfCurve", type="CURVE")
    sc_curve.dimensions = "3D"
    sc_curve.bevel_depth = 0.055
    sc_curve.extrude = 0.045
    sp = sc_curve.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [Vector((-0.08, -0.04, 1.46)), Vector((-0.55, -0.18, 1.40)), Vector((-1.08, -0.25, 1.18))]
    for i, pt in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
        bp.radius = [1.0, 0.85, 0.35][i]
    scarf = bpy.data.objects.new("ScarfTail", sc_curve)
    bpy.context.collection.objects.link(scarf)
    scarf.data.materials.append(scarf_mat)
    scarf.parent = wroot

    # Right arm pivot at shoulder -> forearm/gauntlet -> SwordRoot physically gripped in hand!
    arm_pivot = bpy.data.objects.new("ArmPivot", None)
    bpy.context.collection.objects.link(arm_pivot)
    arm_pivot.location = (0.30, 0.08, 1.38)
    arm_pivot.parent = wroot

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.075, depth=0.72, location=(0.30, 0.14, -0.10), rotation=(math.radians(72), math.radians(-10), math.radians(-58)))
    arm = bpy.context.active_object
    arm.data.materials.append(cmat)
    smooth(arm)
    arm.parent = arm_pivot

    # Gloved gauntlet hand gripping the sword hilt
    hand_pos = Vector((0.58, 0.28, -0.18))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=hand_pos)
    hand = bpy.context.active_object
    hand.scale = (1.1, 0.9, 1.0)
    hand.data.materials.append(cmat)
    smooth(hand)
    hand.parent = arm_pivot

    # SwordRoot parented RIGHT inside the hand grip!
    sword = bpy.data.objects.new("SwordRoot", None)
    bpy.context.collection.objects.link(sword)
    sword.location = hand_pos
    sword.parent = arm_pivot

    # Curved katana blade extending forward/upward from grip (+Z)
    bm_b = bmesh.new()
    segs_b = 26
    rings_b = []
    for i in range(segs_b + 1):
        t = i / segs_b
        z = 0.28 + t * 2.55
        cx = -0.22 * (t ** 2.1)
        w = 0.085 * (1.0 - 0.16 * t)
        if t > 0.84:
            w *= max(0.05, 1.0 - (t - 0.84) / 0.16)
        th = 0.019 * (1.0 - 0.45 * t)
        rings_b.append([
            bm_b.verts.new((cx - w * 0.55, 0.0, z)),
            bm_b.verts.new((cx - w * 0.08, -th, z)),
            bm_b.verts.new((cx + w * 0.65, 0.0, z)),
            bm_b.verts.new((cx - w * 0.08, th, z)),
        ])
    for i in range(segs_b):
        for j in range(4):
            jn = (j + 1) % 4
            bm_b.faces.new([rings_b[i][j], rings_b[i][jn], rings_b[i + 1][jn], rings_b[i + 1][j]])
    bm_b.faces.new(rings_b[0][::-1])
    bm_b.faces.new(rings_b[-1])
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    me_b = bpy.data.meshes.new("KatanaBlade")
    bm_b.to_mesh(me_b)
    bm_b.free()
    blade = bpy.data.objects.new("KatanaBlade", me_b)
    bpy.context.collection.objects.link(blade)
    blade.data.materials.append(make_blade_steel())
    blade.parent = sword

    # Glowing cyan edge filament
    bm_e = bmesh.new()
    prev = None
    for i in range(segs_b + 1):
        t = i / segs_b
        z = 0.28 + t * 2.52
        cx = -0.22 * (t ** 2.1)
        w = 0.085 * (1.0 - 0.16 * t)
        if t > 0.84:
            w *= max(0.05, 1.0 - (t - 0.84) / 0.16)
        v1 = bm_e.verts.new((cx + w * 0.62, -0.005, z))
        v2 = bm_e.verts.new((cx + w * 0.67, 0.005, z))
        if prev:
            bm_e.faces.new([prev[0], prev[1], v2, v1])
        prev = (v1, v2)
    me_e = bpy.data.meshes.new("BladeEdgeGlow")
    bm_e.to_mesh(me_e)
    bm_e.free()
    edge = bpy.data.objects.new("BladeEdgeGlow", me_e)
    bpy.context.collection.objects.link(edge)
    edge.data.materials.append(make_emission_mat("BladeEdgeMat", (0.18, 0.86, 1.0), 12.0))
    edge.parent = sword

    # Tsuba guard + wrapped hilt centered right at hand origin (0,0,0)!
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.14, depth=0.026, location=(0, 0, 0.27))
    tsuba = bpy.context.active_object
    tsuba.scale = (1.15, 0.85, 1.0)
    tsuba.data.materials.append(make_emission_mat("TsubaBrass", (0.55, 0.40, 0.16), 0.6))
    tsuba.parent = sword

    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.044, depth=0.68, location=(0, 0, -0.07))
    hilt = bpy.context.active_object
    hilt.data.materials.append(cmat)
    hilt.parent = sword

    return wroot, arm_pivot, sword


def build_slash_arc():
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UV")
    segs = 56
    a0, a1 = math.radians(-135), math.radians(38)
    ri_base, ro = 1.22, 2.22
    rows = []
    for i in range(segs + 1):
        u = i / segs
        ang = a0 + (a1 - a0) * u
        ws = math.sin(u * math.pi) ** 0.48
        ri = ro - (ro - ri_base) * ws
        y_off = math.sin(u * math.pi) * 0.22
        rows.append((
            bm.verts.new((math.cos(ang) * ri, y_off, math.sin(ang) * ri)),
            bm.verts.new((math.cos(ang) * ro, y_off - 0.14, math.sin(ang) * ro)),
            u,
        ))
    for i in range(segs):
        va0, va1, u0 = rows[i]
        vb0, vb1, u1 = rows[i + 1]
        f = bm.faces.new([va0, vb0, vb1, va1])
        for loop, uv in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            loop[uv_layer].uv = uv
    me = bpy.data.meshes.new("SlashArc")
    bm.to_mesh(me)
    bm.free()
    arc = bpy.data.objects.new("SlashArc", me)
    bpy.context.collection.objects.link(arc)
    arc.data.materials.append(make_slash_arc_mat())
    return arc


def build_rift_curtain():
    wall_mat = make_reality_wall_mat()
    edge_mat = make_emission_mat("RiftEdgePlasma", (0.50, 0.20, 1.0), 14.0)
    core_mat = make_emission_mat("RiftEdgeCore", (0.96, 0.98, 1.0), 26.0)

    rng = random.Random(29)
    z_pts = [(-6.5 + i * 14.0 / 34.0) for i in range(35)]
    jag = []
    for i, z in enumerate(z_pts):
        t = (i / 34.0) - 0.5
        base_x = -0.22 * t + 0.14 * math.sin(z * 1.2)
        jit = rng.uniform(-0.20, 0.20) * (1.0 - abs(t) * 1.35)
        if i in (0, 34):
            jit = 0.0
        jag.append((base_x + jit, z))

    wings, gl_objs = [], []
    for side in (-1, 1):
        bm = bmesh.new()
        outer_x = -12.0 if side == -1 else 12.0
        prev = None
        for jx, jz in jag:
            vi = bm.verts.new((jx, -0.05 * side, jz))
            vo = bm.verts.new((outer_x, 0.0, jz))
            if prev:
                bm.faces.new([prev[1], prev[0], vi, vo] if side == -1 else [prev[0], prev[1], vo, vi])
            prev = (vi, vo)
        me = bpy.data.meshes.new(f"RiftWing_{side}")
        bm.to_mesh(me)
        bm.free()
        w = bpy.data.objects.new(f"RiftWing_{side}", me)
        bpy.context.collection.objects.link(w)
        w.data.materials.append(wall_mat)

        for name, mat, width, yoff in [
            (f"RiftGlow_{side}", edge_mat, 0.095, -0.02),
            (f"RiftCore_{side}", core_mat, 0.028, -0.045),
        ]:
            b = bmesh.new()
            pr = None
            for idx, (jx, jz) in enumerate(jag):
                tt = idx / 34.0
                lip = width * (math.sin(tt * math.pi) ** 0.45)
                v0 = b.verts.new((jx - side * 0.008, -0.06 * side + yoff, jz))
                v1 = b.verts.new((jx + side * lip, -0.06 * side + yoff + 0.01, jz))
                if pr:
                    b.faces.new([pr[0], pr[1], v1, v0])
                pr = (v0, v1)
            m = bpy.data.meshes.new(name)
            b.to_mesh(m)
            b.free()
            o = bpy.data.objects.new(name, m)
            bpy.context.collection.objects.link(o)
            o.data.materials.append(mat)
            o.parent = w
            gl_objs.append(o)
        wings.append(w)

    rgrp = bpy.data.objects.new("RiftGroup", None)
    bpy.context.collection.objects.link(rgrp)
    rgrp.location = (0.0, 0.85, 0.45)
    rgrp.rotation_euler = (0.0, math.radians(-14.0), 0.0)
    for w in wings:
        w.parent = rgrp
    return rgrp, wings[0], wings[1], gl_objs


def build_universe_and_ultra_eye():
    uni = bpy.data.objects.new("UniverseRoot", None)
    bpy.context.collection.objects.link(uni)

    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 9.2, 0.55), rotation=(math.radians(90), 0, 0))
    cosmos = bpy.context.active_object
    cosmos.data.materials.append(make_universe_backdrop_mat())
    cosmos.parent = uni

    # Soft dusty galaxy corona halo plane behind eye (no solid donut!)
    bpy.ops.mesh.primitive_plane_add(size=9.5, location=(0.0, 6.4, 0.55), rotation=(math.radians(90), math.radians(-18), 0))
    halo = bpy.context.active_object
    halo.scale = (1.18, 0.82, 1.0)
    halo.data.materials.append(make_soft_galaxy_halo_mat())
    halo.parent = uni

    # Crisp parallax star spheres
    rng = random.Random(404)
    smats = [
        make_emission_mat("SW", (0.95, 0.97, 1.0), 10.0),
        make_emission_mat("SC", (0.35, 0.85, 1.0), 12.0),
        make_emission_mat("SA", (1.0, 0.65, 0.25), 10.0),
    ]
    for _ in range(90):
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1, radius=rng.uniform(0.012, 0.032),
            location=(rng.uniform(-5.5, 5.5), rng.uniform(3.0, 8.6), rng.uniform(-2.2, 5.2))
        )
        st = bpy.context.active_object
        st.data.materials.append(rng.choice(smats))
        st.parent = uni

    # --- 1 COLOSSAL ULTRA-DETAILED COSMIC EYE ---
    eye_root = bpy.data.objects.new("CosmicEyeEntity", None)
    bpy.context.collection.objects.link(eye_root)
    eye_root.location = (0.0, 5.1, 0.52)
    eye_root.parent = uni

    # Inner polar-fibrous iris sphere
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=(0.0, 0.0, 0.0))
    iris = bpy.context.active_object
    iris.scale = (1.38, 0.42, 0.92)
    iris.data.materials.append(make_ultra_detailed_iris_mat())
    smooth(iris)
    iris.parent = eye_root

    # Outer glossy wet glass cornea dome catching cyan/violet reflections!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=(0.0, -0.10, 0.0))
    cornea = bpy.context.active_object
    cornea.scale = (1.40, 0.48, 0.94)
    cornea.data.materials.append(make_cornea_glass_mat())
    smooth(cornea)
    cornea.parent = eye_root

    # Sculpted heavy obsidian brow / eyelid armor plates wrapping top & bottom!
    armor_mat = make_obsidian_armor_mat()
    lids = []
    for side_z, sgn in [("UpperLid", 1.0), ("LowerLid", -1.0)]:
        curve = bpy.data.curves.new(side_z, type="CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.28
        curve.bevel_resolution = 5
        sp = curve.splines.new("BEZIER")
        sp.bezier_points.add(2)
        pts = [
            Vector((-1.95, -0.18, sgn * 0.16)),
            Vector((0.0, -0.52, sgn * 0.88)),
            Vector((1.95, -0.18, sgn * 0.16)),
        ]
        for i, pt in enumerate(pts):
            bp = sp.bezier_points[i]
            bp.co = pt
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
            bp.radius = [0.42, 1.15, 0.42][i]
        lid = bpy.data.objects.new(side_z, curve)
        bpy.context.collection.objects.link(lid)
        lid.data.materials.append(armor_mat)
        lid.parent = eye_root
        lids.append(lid)

    # Massive asymmetric jagged eldritch horn-crown fused seamlessly into brow corners
    horn_specs = [
        ((-1.42, 0.05, 0.58), (-0.55, -0.15, 0.95), (-0.32, -0.35, 2.35), 0.34),
        ((1.48,  0.08, 0.55), (0.62,  -0.12, 1.05), (0.45,  -0.30, 2.55), 0.38),
        ((-1.78, -0.05, 0.12),(-0.78, -0.10, 0.35), (-1.70, -0.25, 1.05), 0.26),
        ((1.78,  -0.05, 0.12),(0.82,  -0.10, 0.38), (1.78,  -0.25, 1.12), 0.28),
        ((-1.32, 0.02, -0.58),(-0.55, -0.25, -0.65),(-1.12, -0.50, -1.78),0.26),
        ((1.35,  0.02, -0.56),(0.60,  -0.25, -0.70),(1.22,  -0.50, -1.85),0.28),
    ]
    for sl, mo, to, br in horn_specs:
        c = bpy.data.curves.new("CrownHorn", type="CURVE")
        c.dimensions = "3D"
        c.bevel_depth = br
        c.bevel_resolution = 4
        sp = c.splines.new("BEZIER")
        sp.bezier_points.add(2)
        for i, pt in enumerate((Vector(sl), Vector(sl) + Vector(mo), Vector(sl) + Vector(to))):
            bp = sp.bezier_points[i]
            bp.co = pt
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
            bp.radius = [1.0, 0.56, 0.05][i]
        ho = bpy.data.objects.new("CrownHorn", c)
        bpy.context.collection.objects.link(ho)
        ho.data.materials.append(armor_mat)
        ho.parent = eye_root

    return uni, eye_root, lids


def build_sparks():
    rng = random.Random(66)
    mats = [
        make_emission_mat("SpC", (0.22, 0.86, 1.0), 16.0),
        make_emission_mat("SpV", (0.72, 0.22, 1.0), 14.0),
        make_emission_mat("SpG", (1.0, 0.54, 0.16), 14.0),
    ]
    sparks = []
    for _ in range(55):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.008, 0.018))
        s = bpy.context.active_object
        s.scale = (0.45, 0.55, rng.uniform(2.5, 5.2))
        s.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.8, 0.8), rng.uniform(0, 6.28))
        s.data.materials.append(rng.choice(mats))
        base = Vector((rng.uniform(-2.1, 2.1), rng.uniform(-2.8, 0.4), rng.uniform(-1.6, 3.0)))
        vel = Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.7, -0.15), rng.uniform(-0.4, 0.8)))
        sparks.append((s, base, vel))
    return sparks


def build_lights():
    # Crisp moonlight/cyan rim behind swordsman & pillars
    bpy.ops.object.light_add(type="AREA", location=(-3.2, -2.5, 3.2))
    l1 = bpy.context.active_object
    l1.data.energy = 560.0
    l1.data.color = (0.42, 0.82, 1.0)
    l1.data.size = 2.8
    l1.rotation_euler = (math.radians(58), 0, math.radians(-38))

    # Cosmic violet rift spill washing across wet basalt floor & warrior cloak!
    bpy.ops.object.light_add(type="AREA", location=(0.0, 1.4, 0.55))
    l2 = bpy.context.active_object
    l2.data.energy = 420.0
    l2.data.color = (0.60, 0.24, 1.0)
    l2.data.size = 2.5
    l2.rotation_euler = (math.radians(96), 0, 0)
    l2.visible_glossy = False
    l2.visible_transmission = False

    # Warm crimson/gold eye spill (hide direct specular dot inside pupil!)
    bpy.ops.object.light_add(type="POINT", location=(0.0, 3.4, 0.55))
    l3 = bpy.context.active_object
    l3.data.energy = 260.0
    l3.data.color = (1.0, 0.34, 0.06)
    l3.data.shadow_soft_size = 0.6
    l3.visible_glossy = False
    l3.visible_transmission = False

    return l1, l2, l3


def build_camera():
    bpy.ops.object.camera_add(location=(0.15, -7.25, -0.42))
    cam = bpy.context.active_object
    cam.data.lens = 34.0
    cam.data.clip_end = 100.0
    cam.rotation_euler = (math.radians(96.5), 0, 0)
    bpy.context.scene.camera = cam
    return cam


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def apply_frame_state(frame, wroot, arm_pivot, sword, arc, wing_l, wing_r, gl_objs, uni, eye_root, lids, sparks, cam, l2, l3):
    t = (frame - 1) / 119.0

    # 1. Warrior arm & sword swing across center of frame!
    if t < 0.18:
        p = smoothstep(0.0, 0.18, t)
        arm_pivot.rotation_euler = (math.radians(8), math.radians(-22 + 12 * p), math.radians(24))
        sword.rotation_euler = (math.radians(-12), math.radians(42 + 8 * p), math.radians(10))
    elif t < 0.42:
        p = smoothstep(0.18, 0.38, t)
        arm_pivot.rotation_euler = (math.radians(10 - 16 * p), math.radians(-10 + 48 * p), math.radians(24 - 64 * p))
        sword.rotation_euler = (math.radians(-8 + 20 * p), math.radians(50 - 108 * p), math.radians(10 - 22 * p))
    else:
        # Follow-through stance holding glowing blade low-right watching the rift tear open!
        p = smoothstep(0.42, 0.70, t)
        arm_pivot.rotation_euler = (math.radians(-6 - 4 * p), math.radians(38 + 4 * p), math.radians(-40))
        sword.rotation_euler = (math.radians(12), math.radians(-58 - 6 * p), math.radians(-12))

    # 2. Crescent energy slash trail
    if 0.18 <= t <= 0.46:
        arc.hide_render = False
        p = smoothstep(0.18, 0.32, t)
        fade = 1.0 - smoothstep(0.30, 0.46, t)
        arc.location = (-0.05 + 0.15 * p, -2.15, 0.25)
        arc.scale = (0.85 + 0.35 * p, 1.0, 0.85 + 0.35 * p)
        arc.rotation_euler = (math.radians(6), math.radians(-28 + 40 * p), math.radians(-6))
        for n in arc.data.materials[0].node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs["Strength"].default_value = 18.0 * fade
    else:
        arc.hide_render = True

    # 3. Rift curtain & entire Universe pocket: COMPLETELY HIDDEN before blade strikes (t < 0.28)!
    rift_vis = (t >= 0.28)
    for g in gl_objs:
        g.hide_render = not rift_vis
    for obj in uni.children_recursive:
        obj.hide_render = not rift_vis
    if t < 0.28:
        wing_l.location.x = 0.02
        wing_r.location.x = -0.02
        wing_l.hide_render = True
        wing_r.hide_render = True
    else:
        wing_l.hide_render = False
        wing_r.hide_render = False
        if t < 0.46:
            p = smoothstep(0.28, 0.46, t)
            open_x = 0.06 + 0.36 * p
        else:
            p = smoothstep(0.46, 0.90, t)
            open_x = 0.42 + 1.55 * p
        wing_l.location.x = -open_x
        wing_r.location.x = open_x

    # 4. Ultra-detailed cosmic eye looms closer & eyelids slowly part open!
    loom = smoothstep(0.42, 0.98, t)
    eye_root.location = (0.0, 5.6 - 1.55 * loom, 0.52 + 0.05 * math.sin(t * 10.0))
    eye_open = smoothstep(0.50, 0.78, t)
    lids[0].location.z = 0.0 - 0.58 * (1.0 - eye_open)
    lids[1].location.z = 0.0 + 0.58 * (1.0 - eye_open)

    # 5. Sparks
    for s, base, vel in sparks:
        dt = max(0.0, t - 0.19)
        s.location = base + vel * (dt * 2.0)
        s.hide_render = (t < 0.19)

    # 6. Camera push past the warrior's shoulder into the giant staring cosmic eye!
    shake = 0.0
    if 0.22 <= t <= 0.48:
        shake = 0.08 * math.sin(t * 95.0) * (1.0 - smoothstep(0.32, 0.48, t))
    cam_y = -7.25 + 2.35 * smoothstep(0.38, 1.0, t)
    cam_x = 0.18 - 0.12 * smoothstep(0.38, 1.0, t) + shake
    cam_z = -0.42 + 0.55 * smoothstep(0.38, 1.0, t) + shake * 0.5
    cam.location = (cam_x, cam_y, cam_z)
    cam.rotation_euler = (math.radians(96.5 - 5.5 * smoothstep(0.38, 1.0, t)), math.radians(shake * 5.0), 0.0)

    l2.data.energy = 0.0 if not rift_vis else (160.0 + 480.0 * smoothstep(0.30, 0.85, t))
    l3.data.energy = 30.0 + 320.0 * eye_open


def main():
    args = parse_args()
    res_w, res_h = [int(x) for x in args.res.lower().split("x")]
    os.makedirs(args.out, exist_ok=True)

    clear_scene()
    setup_render(res_w, res_h, args.samples, args.gpu)

    build_environment()
    wroot, arm_pivot, sword = build_cloaked_swordsman_and_katana()
    arc = build_slash_arc()
    rgrp, wing_l, wing_r, gl_objs = build_rift_curtain()
    uni, eye_root, lids = build_universe_and_ultra_eye()
    sparks = build_sparks()
    l1, l2, l3 = build_lights()
    cam = build_camera()

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 120

    if args.mode == "sheet":
        beats = [
            (12, "01_POISE"),
            (30, "02_SLASH_ARC"),
            (48, "03_CRACK_TEAR"),
            (72, "04_UNIVERSE_OPEN"),
            (92, "05_EYE_REVEAL"),
            (116, "06_CLIMAX_PUSH"),
        ]
        for fnum, label in beats:
            apply_frame_state(fnum, wroot, arm_pivot, sword, arc, wing_l, wing_r, gl_objs, uni, eye_root, lids, sparks, cam, l2, l3)
            out_p = os.path.join(args.out, f"{label}.png")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print(f"[BEAT] {label} (f{fnum:03d}) -> {out_p}", flush=True)
    else:
        for fnum in range(args.start, args.end + 1):
            apply_frame_state(fnum, wroot, arm_pivot, sword, arc, wing_l, wing_r, gl_objs, uni, eye_root, lids, sparks, cam, l2, l3)
            out_p = os.path.join(args.out, f"f_{fnum:04d}.png")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print(f"[FRAME] {fnum:04d}/{args.end:04d}", flush=True)


if __name__ == "__main__":
    main()
