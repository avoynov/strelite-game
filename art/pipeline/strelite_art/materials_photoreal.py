"""Materials for the "photoreal" style (style В).

Everything is authored at real-world scale (object coordinates are metres) and
values follow measured references (physicallybased.info): albedo of paint, soil
and rubber, dielectric F0 0.04, metals as metallic=1 with measured base colour.

Painted parts age in layers, the way a real object does:
  steel -> red-oxide primer -> matt paint (tone differs slightly per panel)
  -> chipped edges (primer, then bare metal on the most exposed ones)
  -> rust streaks running down vertical faces
  -> dust on upward faces, in cavities and near the ground.
Masks are geometry driven (edges via the Bevel node, cavities via AO, "up" via
the world normal), so no UVs and no texture files are needed. Photo textures can
later be mixed in per material through `PHOTO_TEXTURES`.
"""
import os

import bpy

from .materials import srgb

# Reference object whose space the 3D patterns of the rotating parts live in (the
# gun), so wear does not swim when the gun turns. Set by the model.
_ref = {"obj": None}
# Set True by the exporter: round the edges in the shading normal (Bevel node), so the
# baked normal map carries the chamfers and the game mesh can stay un-bevelled.
OPTIONS = {"bevel_normal": False}
# name -> image path for stencil decals (white paint through a stencil).
_decals = {}

DUST = (0.62, 0.53, 0.40)       # sRGB, dry soil dust; matches the terrain
PRIMER = (0.42, 0.17, 0.12)     # red-oxide primer
RUST = (0.33, 0.16, 0.08)
BARE_STEEL = (0.56, 0.57, 0.58)

# name: (builder, kwargs)
OLIVE = (0.34, 0.35, 0.24)      # FS 34087 olive drab
GREEN_4BO = (0.30, 0.37, 0.21)  # Soviet 4BO protective green
SAND = (0.58, 0.52, 0.38)       # military beige / sand
GREEN_DARK = (0.12, 0.27, 0.11)  # forest green (howitzer level 3)
ENEMY_GREY = (0.14, 0.16, 0.18)  # the attackers' slate (parallel-world faction, see models/faction.py)
SPEC = {
    "paint_olive":   ("painted", dict(color=OLIVE, rough=0.62)),
    "paint_olive_worn": ("painted", dict(color=OLIVE, rough=0.6, wear=1.8, dust=1.3)),
    "paint_barrel":  ("painted", dict(color=OLIVE, rough=0.58, wear=0.7, dust=0.6)),
    "paint_soot":    ("painted", dict(color=OLIVE, rough=0.7, wear=1.5, dust=0.4, soot=1.0)),
    "paint_red":     ("painted", dict(color=(0.62, 0.10, 0.09), rough=0.5, wear=1.2, dust=0.5)),
    "paint_white":   ("painted", dict(color=(0.80, 0.79, 0.74), rough=0.5, wear=1.2, dust=0.5)),
    "paint_yellow":  ("painted", dict(color=(0.80, 0.62, 0.10), rough=0.5, wear=0.6, dust=0.5)),
    "paint_shell":   ("painted", dict(color=(0.27, 0.30, 0.19), rough=0.42, wear=0.4, dust=0.5)),
    "paint_shell_dark": ("painted", dict(color=(0.10, 0.11, 0.08), rough=0.4, wear=0.3, dust=0.3)),  # ZIS-3 L3+
    "paint_crate":   ("painted", dict(color=(0.30, 0.32, 0.21), rough=0.7, wear=1.6, dust=1.0,
                                      primer=(0.60, 0.46, 0.29), bare=None)),
    "gunmetal":      ("metal", dict(color=(0.17, 0.17, 0.18), rough=0.36, dust=0.5)),
    "steel_worn":    ("metal", dict(color=(0.42, 0.41, 0.40), rough=0.42, dust=1.2, rust=0.5)),
    "chrome":        ("metal", dict(color=(0.86, 0.87, 0.88), rough=0.10, dust=0.15)),
    "copper":        ("metal", dict(color=(0.86, 0.52, 0.36), rough=0.3, dust=0.3)),
    "rubber":        ("plain", dict(color=(0.045, 0.045, 0.045), rough=0.78, dust=1.4)),
    "rubber_black":  ("plain", dict(color=(0.03, 0.03, 0.03), rough=0.72, dust=0.25)),   # clean black tyres
    "hose":          ("plain", dict(color=(0.03, 0.03, 0.03), rough=0.45, dust=0.6)),
    "glass":         ("plain", dict(color=(0.02, 0.03, 0.03), rough=0.04, dust=0.3)),
    "wood":          ("wood", dict(color=(0.63, 0.48, 0.30))),
    "rope":          ("plain", dict(color=(0.55, 0.47, 0.33), rough=0.95, dust=0.6)),
    "stone":         ("stone", {}),
    # --- buildings (models/hq.py, lab.py): dressed and pale stone, roof slate, verdigris copper
    "stone_dressed": ("stone", dict(light=(0.56, 0.52, 0.46), dark=(0.44, 0.41, 0.37))),
    "stone_pale":    ("stone", dict(light=(0.74, 0.71, 0.64), dark=(0.63, 0.60, 0.54))),
    # damage states (damage.py): burnt timber and ash/soot on the ground of a wreck
    "timber_charred": ("timber", dict(light=(0.085, 0.07, 0.06), dark=(0.025, 0.02, 0.018), rough=0.92, weather=0.1,
                                      dust=0.35, checks=1.6)),
    "stone_soot":    ("stone", dict(light=(0.17, 0.16, 0.15), dark=(0.07, 0.066, 0.06))),   # scorched masonry
    "ash":           ("plain", dict(color=(0.075, 0.07, 0.065), rough=0.95, dust=0.5)),
    "slate":         ("plain", dict(color=(0.11, 0.12, 0.13), rough=0.55, dust=0.35)),
    "verdigris":     ("plain", dict(color=(0.30, 0.50, 0.42), rough=0.6, dust=0.3)),
    "plaster":       ("plain", dict(color=(0.62, 0.58, 0.50), rough=0.85, dust=0.6)),
    "dirt":          ("dirt", {}),
    "grass":         ("grass", {}),
    "bore":          ("bore", {}),
    # --- field fortifications
    "dirt_fill":     ("dirt", dict(masks=False)),
    "burlap":        ("cloth", dict(color=(0.64, 0.56, 0.40), alt=(0.40, 0.43, 0.30))),
    "flag":          ("cloth", dict(color=(0.74, 0.07, 0.09), dust=0.0, translucent=0.35, wrinkle=6.0)),
    "geotextile":    ("geotextile", {}),
    "concrete":      ("concrete", {}),
    "log":           ("log", {}),
    "camo_net":      ("camo_net", {}),
    "screen":        ("screen", {}),
    # --- Soviet protective green 4BO (ZIS-3 type)
    # military beige (sand) for the ZIS-3 prototype level (user 2026-11-22), near DUST in tone
    "paint_sand":      ("painted", dict(color=SAND, rough=0.6, wear=1.2)),
    "paint_sand_worn": ("painted", dict(color=SAND, rough=0.62, wear=1.9, dust=1.3)),
    "paint_sand_barrel": ("painted", dict(color=SAND, rough=0.55, wear=0.8, dust=0.6)),
    "paint_sand_soot": ("painted", dict(color=SAND, rough=0.7, wear=1.5, dust=0.4, soot=1.0)),
    # dark green for the howitzer level 3 (user 2026-11-22)
    "paint_green_dark": ("painted", dict(color=GREEN_DARK, rough=0.55, wear=0.6, dust=0.25)),
    "paint_green_dark_barrel": ("painted", dict(color=GREEN_DARK, rough=0.55, wear=0.7, dust=0.5)),
    "paint_4bo":      ("painted", dict(color=GREEN_4BO, rough=0.6, wear=1.2)),
    "paint_4bo_worn": ("painted", dict(color=GREEN_4BO, rough=0.6, wear=1.9, dust=1.3)),
    "paint_4bo_barrel": ("painted", dict(color=GREEN_4BO, rough=0.55, wear=0.8, dust=0.6)),
    "paint_4bo_soot": ("painted", dict(color=GREEN_4BO, rough=0.7, wear=1.5, dust=0.4, soot=1.0)),
    "brass":         ("metal", dict(color=(0.80, 0.66, 0.34), rough=0.28, dust=0.3)),
    # --- enemy vehicles and troops: dark grey, so they read on the pale road and the meadow
    "paint_enemy":      ("painted", dict(color=ENEMY_GREY, rough=0.55, wear=0.9, dust=0.5)),
    "paint_faction_red": ("painted", dict(color=(0.40, 0.05, 0.04), rough=0.5, wear=1.0, dust=0.5)),
    "paint_camo":    ("painted", dict(color=GREEN_4BO, rough=0.62, wear=1.0, dust=0.8,
                                      camo=((0.52, 0.42, 0.24), (0.06, 0.07, 0.05)))),
    "paint_steel":   ("painted", dict(color=(0.30, 0.33, 0.35), rough=0.42, wear=0.8, dust=0.5)),
    "paint_blue":    ("painted", dict(color=(0.08, 0.16, 0.42), rough=0.45, wear=0.6, dust=0.3)),
    "paint_enemy_worn": ("painted", dict(color=ENEMY_GREY, rough=0.58, wear=1.6, dust=0.8)),
    "track_steel":   ("metal", dict(color=(0.20, 0.19, 0.18), rough=0.55, dust=0.9, rust=0.7)),
    "canvas":        ("cloth", dict(color=(0.27, 0.27, 0.22), alt=(0.23, 0.24, 0.20), dust=0.5, wrinkle=5.0)),
    # doped envelope fabric of the airship (slate dope over linen), two batches for the gores
    "canvas_doped":      ("cloth", dict(color=(0.36, 0.37, 0.36), dust=0.25, wrinkle=3.0)),
    "canvas_doped_dark": ("cloth", dict(color=(0.29, 0.30, 0.30), dust=0.25, wrinkle=3.0)),
    "uniform":       ("cloth", dict(color=(0.20, 0.21, 0.20), alt=(0.17, 0.18, 0.17), dust=0.4, wrinkle=9.0)),
    # people: lighter tunic over darker breeches, so the figure reads top-down (value hierarchy)
    "tunic_slate":   ("cloth", dict(color=(0.27, 0.285, 0.28), alt=(0.24, 0.25, 0.245), dust=0.35, wrinkle=9.0)),
    "tunic_olive":   ("cloth", dict(color=(0.22, 0.25, 0.09), alt=(0.19, 0.22, 0.08), dust=0.35, wrinkle=9.0)),  # defenders
    "cloth_blue":    ("cloth", dict(color=(0.06, 0.12, 0.30), alt=(0.05, 0.10, 0.26), dust=0.3, wrinkle=7.0)),  # defender scarf
    "breeches_dark": ("cloth", dict(color=(0.14, 0.145, 0.14), alt=(0.12, 0.125, 0.12), dust=0.5, wrinkle=9.0)),
    "webbing_pale":  ("plain", dict(color=(0.40, 0.37, 0.29), rough=0.8, dust=0.6)),
    "boot_sole":     ("plain", dict(color=(0.055, 0.045, 0.04), rough=0.7, dust=0.35)),
    "webbing":       ("plain", dict(color=(0.22, 0.22, 0.19), rough=0.8, dust=0.8)),
    "skin":          ("plain", dict(color=(0.66, 0.47, 0.37), rough=0.55, dust=0.2, sss=0.2)),
    "boot":          ("plain", dict(color=(0.07, 0.065, 0.06), rough=0.6, dust=1.2)),
    # --- people (human.py): skin tones, gloves, oxblood scarf of the Iron Concord
    "skin_fair":     ("plain", dict(color=(0.72, 0.53, 0.43), rough=0.5, dust=0.2, sss=0.2)),
    "skin_olive":    ("plain", dict(color=(0.55, 0.38, 0.27), rough=0.52, dust=0.2, sss=0.2)),
    "skin_dark":     ("plain", dict(color=(0.33, 0.21, 0.14), rough=0.5, dust=0.2, sss=0.15)),
    "eye_white":     ("plain", dict(color=(0.60, 0.56, 0.50), rough=0.12, dust=0.0)),
    "eye_iris":      ("plain", dict(color=(0.035, 0.025, 0.018), rough=0.08, dust=0.0)),
    "hair":          ("plain", dict(color=(0.06, 0.045, 0.035), rough=0.7, dust=0.3)),
    "tyre":          ("plain", dict(color=(0.05, 0.05, 0.05), rough=0.8, dust=0.55)),
    "boot_leather":  ("plain", dict(color=(0.05, 0.04, 0.034), rough=0.45, dust=0.15)),
    "glove":         ("plain", dict(color=(0.16, 0.11, 0.07), rough=0.66, dust=0.6)),
    # --- the Войвода (models/voivode.py): hajduk commander of the defenders, battle-worn
    "cloth_navy":    ("worn_cloth", dict(color=(0.02, 0.028, 0.085), alt=(0.026, 0.036, 0.1), dust=0.45, grime=0.6,
                                         mud=0.7, soot=0.3, wrinkle=6.0)),                          # coat, cape
    "cloth_slateblue": ("worn_cloth", dict(color=(0.09, 0.11, 0.16), dust=0.8, grime=0.5, mud=0.0, soot=0.2)),  # hood
    "shirt_black":   ("worn_cloth", dict(color=(0.022, 0.021, 0.022), emb=(0.11, 0.105, 0.1), emb_scale=34.0,
                                         dust=0.6, grime=0.4, mud=0.3, soot=0.2, threadbare=0.3)),     # embroidered shirt
    "vest_green":    ("worn_cloth", dict(color=(0.05, 0.11, 0.055), emb=(0.02, 0.04, 0.02), emb_scale=30.0,
                                         dust=0.6, grime=0.6, mud=0.0, soot=0.3)),                      # елек
    "wool_grey":     ("worn_cloth", dict(color=(0.08, 0.075, 0.07), dust=1.0, grime=0.6, mud=1.0, soot=0.1,
                                         wrinkle=14.0)),                                                # навои, socks
    "wool_white":    ("worn_cloth", dict(color=(0.42, 0.38, 0.32), dust=1.0, grime=0.8, mud=1.0, soot=0.2)),
    "linen_bandage": ("worn_cloth", dict(color=(0.55, 0.5, 0.42), dust=0.8, grime=0.9, mud=0.0, soot=0.4,
                                         wrinkle=20.0)),                                                # field dressing
    "leather_red":   ("worn_leather", dict(color=(0.24, 0.09, 0.05), rough=0.55, dust=0.6, cracks=0.8)),  # belt, pouches
    "leather_brown": ("worn_leather", dict(color=(0.2, 0.12, 0.065), rough=0.6, dust=0.8, cracks=0.7)),  # bandoliers, opanci
    "glove_worn":    ("worn_leather", dict(color=(0.17, 0.1, 0.06), rough=0.62, dust=0.6, cracks=0.5, mud=0.2)),
    "gold_embroidery": ("embroidery", dict(ground=(0.022, 0.03, 0.085), thread=(1.0, 0.76, 0.32), cover=0.9, scale=70.0,
                                           dust=0.2, grime=0.3, tarnish=0.35, rough=0.26)),     # borders
    "gold_fringe":   ("worn_metal", dict(color=(1.0, 0.77, 0.34), rough=0.28, tarnish=0.3, dust=0.2, dents=0.0,
                                         scratches=0.0)),                                              # bullion fringe
    "gold_couched":  ("embroidery", dict(ground=(0.03, 0.06, 0.2), thread=(1.0, 0.78, 0.35), cover=1.0, scale=80.0,
                                           dust=0.2, grime=0.3, tarnish=0.3, rough=0.26)),
    "cloth_royal":   ("worn_cloth", dict(color=(0.04, 0.085, 0.27), dust=0.7, grime=0.5, mud=0.3, soot=0.2)),  # shield field
    "cloth_patch":   ("worn_cloth", dict(color=(0.07, 0.065, 0.06), dust=0.8, grime=0.7, mud=0.5, soot=0.2)),  # sewn patch
    "stubble":       ("plain", dict(color=(0.42, 0.31, 0.25), rough=0.7, dust=0.05)),                  # beard shadow
    "brass_worn":    ("worn_metal", dict(color=(0.98, 0.76, 0.35), rough=0.2, tarnish=0.42, dust=0.15)),   # armour
    "steel_worn_b":  ("worn_metal", dict(color=(0.3, 0.3, 0.31), rough=0.35, tarnish=0.5, dust=0.4)),
    "skin_battle":   ("battle_skin", dict(color=(0.80, 0.61, 0.51), rough=0.48, grime=0.28)),
    "lambswool_black": ("plain", dict(color=(0.03, 0.028, 0.027), rough=0.9, dust=0.5)),                # kalpak
    "leaf_green":    ("plain", dict(color=(0.07, 0.15, 0.04), rough=0.5, dust=0.1)),                    # sprig
    "walnut_worn":   ("timber", dict(light=(0.26, 0.12, 0.05), dark=(0.1, 0.045, 0.02), rough=0.38, weather=0.35,
                                     dust=0.5, checks=0.4)),                                           # rifle stock
    "cloth_oxblood": ("cloth", dict(color=(0.38, 0.07, 0.05), alt=(0.32, 0.06, 0.045), dust=0.3, wrinkle=7.0)),
    # --- siege engines: one material set per upgrade level
    "timber_raw":    ("timber", dict(light=(0.54, 0.45, 0.34), dark=(0.31, 0.24, 0.17), rough=0.85,
                                     weather=0.55, dust=0.8)),
    "timber_oak":    ("timber", dict(light=(0.34, 0.21, 0.11), dark=(0.17, 0.10, 0.05), rough=0.5,
                                     weather=0.1, dust=0.45, checks=0.4)),
    "timber_tarred": ("timber", dict(light=(0.50, 0.33, 0.19), dark=(0.27, 0.15, 0.07), rough=0.7,
                                     weather=0.35, dust=0.6, checks=0.7)),
    "timber_red":    ("timber", dict(light=(0.52, 0.12, 0.08), dark=(0.30, 0.06, 0.04), rough=0.6,
                                     weather=0.3, dust=0.5, checks=0.5)),
    "timber_varnish": ("timber", dict(light=(0.30, 0.13, 0.05), dark=(0.13, 0.05, 0.02), rough=0.14,
                                      weather=0.04, dust=0.2, checks=0.15)),   # dark lacquered wood (greek fire 2)
    "timber_honey":  ("timber", dict(light=(0.62, 0.40, 0.18), dark=(0.38, 0.22, 0.09), rough=0.42,
                                     weather=0.08, dust=0.35, checks=0.3)),
    "iron_black":    ("metal", dict(color=(0.06, 0.06, 0.065), rough=0.32, dust=0.4, rust=0.1)),
    "bronze_old":    ("metal", dict(color=(0.78, 0.50, 0.28), rough=0.34, dust=0.25, rust=0.0)),
    "iron_forged":   ("metal", dict(color=(0.10, 0.10, 0.10), rough=0.48, dust=0.6, rust=0.35)),
    "iron_worn":     ("metal", dict(color=(0.22, 0.20, 0.19), rough=0.62, dust=1.1, rust=0.75)),
    "iron_clean":    ("metal", dict(color=(0.6, 0.6, 0.61), rough=0.26, dust=0.4, rust=0.28)),   # mostly clean, traces in places
    "silver":        ("metal", dict(color=(0.95, 0.95, 0.94), rough=0.17, dust=0.12)),
    "black_gloss":   ("plain", dict(color=(0.006, 0.006, 0.007), rough=0.14, dust=0.08)),   # harpoon 5: lacquered black
    "tar":           ("plain", dict(color=(0.013, 0.009, 0.005), rough=0.05, dust=0.0)),     # fresh liquid tar
    "tar_dull":      ("plain", dict(color=(0.035, 0.026, 0.017), rough=0.55, dust=0.35)),    # dried tar stain
    "silver_satin":  ("metal", dict(color=(0.86, 0.87, 0.88), rough=0.32, dust=0.15)),
    # gun levels VII, art thread A (user 2026-12-01: VII shinier and dearer than VI's silver)
    "a7_platinum":     ("metal", dict(color=(0.93, 0.94, 0.95), rough=0.05, dust=0.03)),   # mirror-polished platinum
    "a7_platinum_bone": ("metal", dict(color=(0.92, 0.93, 0.94), rough=0.15, dust=0.05)),   # polished platinum cast of bone, soft enough to show its form
    "mirror_bronze": ("metal", dict(color=(0.90, 0.66, 0.42), rough=0.05, dust=0.08)),   # polished speculum
    "mirror_silver": ("metal", dict(color=(0.96, 0.96, 0.95), rough=0.02, dust=0.03)),   # silvered glass
    "gold_trim":     ("metal", dict(color=(1.0, 0.77, 0.40), rough=0.24, dust=0.1)),
    "gold_coins":    ("metal", dict(color=(1.0, 0.80, 0.36), rough=0.5, dust=0.0)),   # treasury hoard, no dust
    "hemp":          ("plain", dict(color=(0.60, 0.50, 0.34), rough=0.95, dust=0.6)),
    "ember":         ("ember", {}),
    "arc_glow":      ("arc", {}),
    "enamel_white":  ("painted", dict(color=(0.82, 0.81, 0.77), rough=0.3, wear=0.5, dust=0.3)),
    "porcelain":     ("plain", dict(color=(0.86, 0.84, 0.78), rough=0.15, dust=0.3)),
    "clay":          ("plain", dict(color=(0.60, 0.34, 0.20), rough=0.8, dust=0.9)),
    "leather":       ("plain", dict(color=(0.30, 0.18, 0.10), rough=0.62, dust=0.6)),
    "steel_cable":   ("metal", dict(color=(0.70, 0.71, 0.72), rough=0.3, dust=0.2)),
    # шеметофар and ракети (2026-11-22)
    "lamp_glow":     ("lamp", {}),
    "leather_pale":  ("plain", dict(color=(0.80, 0.64, 0.44), rough=0.6, dust=0.4)),
    "lens_glass":    ("plain", dict(color=(0.55, 0.66, 0.70), rough=0.05, dust=0.2)),
    "glass_red":     ("plain", dict(color=(0.45, 0.04, 0.03), rough=0.06, dust=0.1)),
    "glass_amber":   ("plain", dict(color=(0.70, 0.38, 0.04), rough=0.06, dust=0.1)),
    "glass_blue":    ("plain", dict(color=(0.05, 0.14, 0.45), rough=0.06, dust=0.1)),
    "paper_red":     ("plain", dict(color=(0.55, 0.09, 0.07), rough=0.8, dust=0.4)),
    "paper_ochre":   ("plain", dict(color=(0.72, 0.52, 0.18), rough=0.8, dust=0.4)),
    "paper_blue":    ("plain", dict(color=(0.10, 0.20, 0.45), rough=0.8, dust=0.4)),
    "paper_green":   ("plain", dict(color=(0.12, 0.36, 0.17), rough=0.8, dust=0.4)),
    "paper_cream":   ("plain", dict(color=(0.78, 0.72, 0.58), rough=0.85, dust=0.5)),
    "bamboo":        ("plain", dict(color=(0.66, 0.58, 0.36), rough=0.5, dust=0.5)),
    "wicker":        ("plain", dict(color=(0.58, 0.45, 0.27), rough=0.9, dust=0.6)),
    "horsehair_brown": ("plain", dict(color=(0.22, 0.12, 0.06), rough=0.65, dust=0.2)),
    "horsehair_white": ("plain", dict(color=(0.84, 0.82, 0.76), rough=0.6, dust=0.15)),
    # real see-through glass (Дяволско стъкло lenses and crystals)
    "glass_green":   ("glass", dict(color=(0.74, 0.88, 0.78), rough=0.03)),        # old bottle-green lens
    "glass_clear":   ("glass", dict(color=(0.80, 0.90, 0.93), rough=0.015)),
    "glass_spirit":  ("glass", dict(color=(0.96, 0.84, 0.55), rough=0.015)),       # lens filled with spirit
    "quartz":        ("glass", dict(color=(0.92, 0.93, 0.97), rough=0.04, ior=1.54)),
    "crystal":       ("glass", dict(color=(0.90, 0.93, 1.0), rough=0.005, ior=1.65)),
    "crystal_violet": ("glass", dict(color=(0.80, 0.62, 0.98), rough=0.01, ior=1.6)),   # amethyst
    "horn":          ("plain", dict(color=(0.27, 0.21, 0.15), rough=0.38, dust=0.3)),
    "stone_red":     ("stone", dict(light=(0.60, 0.37, 0.26), dark=(0.45, 0.27, 0.19), soil=0.3)),   # Belogradchik
    "stone_white":   ("stone", dict(light=(0.66, 0.63, 0.57), dark=(0.54, 0.51, 0.46), soil=0.3)),
    "serpent_skin":  ("scales", dict(color=(0.075, 0.1, 0.075), belly=(0.5, 0.46, 0.34))),     # душевадица 6: sea serpent
    "ivory":         ("plain", dict(color=(0.80, 0.75, 0.62), rough=0.38, dust=0.2)),
    "flesh_dark":    ("plain", dict(color=(0.30, 0.05, 0.05), rough=0.3, dust=0.0)),
    "stone_jet":     ("stone", dict(light=(0.022, 0.021, 0.024), dark=(0.012, 0.011, 0.013), soil=0.0, rough=0.42)),  # душевадица 5-7: jet black, faint sheen
    "stone_black":   ("stone", dict(light=(0.15, 0.145, 0.16), dark=(0.08, 0.075, 0.09), soil=0.1)),   # душевадица 5
    "stone_dark":    ("stone", dict(light=(0.30, 0.29, 0.31), dark=(0.19, 0.18, 0.20), soil=0.15)),
    "rune_glow":     ("glow", dict(color=(1.0, 0.36, 0.08), strength=28.0)),     # devilish ember runes
    "rune_gold":     ("glow", dict(color=(1.0, 0.72, 0.30), strength=22.0)),
    "soul_smoke":    ("glow", dict(color=(0.72, 0.86, 0.95), strength=4.0)),        # pale captured smoke
    "c_imp_skin":    ("plain", dict(color=(0.16, 0.045, 0.03), rough=0.42, dust=0.15, sss=0.15)),   # thread C: imps, oxblood-black
    "c_fur_dark":    ("plain", dict(color=(0.05, 0.04, 0.035), rough=0.85, dust=0.3)),             # thread C: karakonjul's shag
    "c_soul_figure": ("glow", dict(color=(0.62, 0.86, 1.0), strength=3.2)),                       # thread C: samodivi, souls
    "soul_core":     ("glow", dict(color=(0.42, 0.7, 0.95), strength=2.2)),          # souls seen through bone ribs
    # art B, levels 6-7 (b67_ prefix): the bat of the rockets
    "b67_fur":       ("plain", dict(color=(0.016, 0.014, 0.015), rough=0.78, dust=0.05)),   # velvet black fur
    "b67_membrane":  ("plain", dict(color=(0.022, 0.015, 0.017), rough=0.72, dust=0.05)),   # wing skin, matte
    "b67_soul_veil": ("veil", dict(color=(0.42, 0.7, 0.95), strength=1.6, alpha=0.28)),     # ghost wing skin (7)
    "b67_bone_gloss": ("bonegloss", dict(color=(0.86, 0.81, 0.70), vein=(0.62, 0.55, 0.45), rough=0.16)),  # lacquered bone (7)
    "b67_platinum":  ("metal", dict(color=(0.80, 0.81, 0.83), rough=0.1, dust=0.05)),
    "b67_bone_pearl": ("bonegloss", dict(color=(0.93, 0.89, 0.80), vein=(0.78, 0.70, 0.58), rough=0.1,
                                         metallic=0.75)),   # 7: polished pearl bone, shinier than 6's silver
    "b67_lamia_skin": ("scales", dict(color=(0.016, 0.016, 0.02), belly=(0.55, 0.56, 0.58), rough=0.22, size=42.0)),
    "crystal_core":  ("glow", dict(color=(1.0, 0.62, 0.32), strength=14.0)),
    "bee_blue":      ("glow", dict(color=(0.28, 0.62, 1.0), strength=9.0)),          # steel bees L3: glowing blue
    "magic_violet":  ("glow", dict(color=(0.7, 0.4, 1.0), strength=22.0)),            # maidens' magic (L5)
    "spark":         ("glow", dict(color=(1.0, 0.62, 0.22), strength=40.0)),           # steel bees L3 sparks
    "bee_amber":     ("glow", dict(color=(1.0, 0.4, 0.04), strength=16.0)),           # bees L4 A: glowing honey
    "bee_garnet":    ("glow", dict(color=(1.0, 0.03, 0.05), strength=14.0)),           # bees L5 A: glowing garnet
    "bee_sun":       ("glow", dict(color=(1.0, 0.8, 0.42), strength=15.0)),            # bees L4 B: sunlight
    "bee_violet":    ("glow", dict(color=(0.6, 0.22, 1.0), strength=14.0)),            # bees L5 B
    "garnet":        ("plain", dict(color=(0.32, 0.01, 0.03), rough=0.06, dust=0.05)),
    "lapis":         ("plain", dict(color=(0.03, 0.06, 0.24), rough=0.15, dust=0.08)),  # deep blue enamel
    # steel bees L1-3 (user 2026-11-24): real stone, flint, obsidian
    "granite_grey":  ("granite", dict(light=(0.53, 0.53, 0.51), dark=(0.39, 0.39, 0.38), grain=150)),
    "granite_dark":  ("granite", dict(light=(0.44, 0.44, 0.43), dark=(0.3, 0.3, 0.3), grain=110)),
    "flint_white":   ("flint", dict(color=(0.8, 0.79, 0.75), alt=(0.6, 0.61, 0.6), rough=0.32, sss=0.12)),
    "basalt_black":  ("flint", dict(color=(0.035, 0.035, 0.037), alt=(0.07, 0.07, 0.07), rough=0.38, speck=True)),
    "c_platinum":    ("metal", dict(color=(0.84, 0.84, 0.82), rough=0.07, dust=0.04)),      # thread C VII: platinum
    "c_samodiva":    ("glow", dict(color=(0.3, 0.68, 1.0), strength=5.0, alpha=0.58)),                        # bees VII: samodivi
    "c_soul_bee":    ("glow", dict(color=(0.22, 0.62, 1.0), strength=6.0)),                       # bees VII: soul bees
    "c_linen_violet": ("cloth", dict(color=(0.30, 0.1, 0.46), alt=(0.24, 0.07, 0.38), dust=0.08, wrinkle=6.0)),  # bees VII
    "c_herb":        ("plain", dict(color=(0.11, 0.2, 0.05), rough=0.6, dust=0.1)),                 # bees VI wreaths
    "c_bone_polished": ("plain", dict(color=(0.84, 0.78, 0.64), rough=0.12, dust=0.04, sss=0.12)),  # VII lacquered bone
    "obsidian":      ("flint", dict(color=(0.006, 0.006, 0.008), alt=(0.025, 0.024, 0.03), rough=0.03, coat=1.0)),
    "b67_horse_eye": ("plain", dict(color=(0.022, 0.012, 0.008), rough=0.03, dust=0.0)),   # tarkan 6-7: a living dark-brown eye
    "b67_gold_mirror": ("metal", dict(color=(1.0, 0.77, 0.40), rough=0.1, dust=0.03)),   # tarkan 7: polished gold horse
    "b67_red_lacquer": ("plain", dict(color=(0.42, 0.012, 0.016), rough=0.12, dust=0.05)),   # rockets 7: red-lacquered warheads (user 2026-12-01)
    "b67_obsidian_slab": ("flint", dict(color=(0.006, 0.006, 0.008), alt=(0.025, 0.024, 0.03), rough=0.22, coat=0.35)),  # 7: obsidian for big flat floors (a mirror floor shows the sky)
    "steel_polished": ("metal", dict(color=(0.56, 0.57, 0.59), rough=0.2, dust=0.25)),
    "linen_white":   ("cloth", dict(color=(0.8, 0.77, 0.7), alt=(0.74, 0.71, 0.64), dust=0.1, wrinkle=6.0)),
    "hair_brown":    ("plain", dict(color=(0.09, 0.05, 0.025), rough=0.45, dust=0.1)),
    "steel_dark":    ("metal", dict(color=(0.085, 0.09, 0.105), rough=0.2, dust=0.2)),   # dark polished steel
    "mirror":        ("metal", dict(color=(0.36, 0.38, 0.40), rough=0.05, dust=0.12)),
    "mirror_bronze": ("metal", dict(color=(0.42, 0.28, 0.15), rough=0.14, dust=0.3)),
    # dark royal city (HQ/lab 6-11 dark variant, 2026-12-01): charcoal marble, sooty roofs, oxblood brick
    "stone_dk_marble": ("stone", dict(light=(0.155, 0.15, 0.16), dark=(0.095, 0.09, 0.10), soil=0.15, rough=0.5)),
    "stone_dk_pale": ("stone", dict(light=(0.21, 0.20, 0.205), dark=(0.14, 0.135, 0.14), soil=0.2)),
    "stone_dk_brick": ("stone", dict(light=(0.30, 0.13, 0.10), dark=(0.21, 0.09, 0.07), soil=0.2)),
    # ground by HQ tier (thread "Create HQ and lab 10-11 art", 2026-12-01): prefix gt_
    "gt_marble_polished": ("stone", dict(light=(0.80, 0.78, 0.74), dark=(0.70, 0.68, 0.64), soil=0.1, rough=0.35)),
    "gt_basalt":     ("stone", dict(light=(0.27, 0.26, 0.28), dark=(0.17, 0.165, 0.18), soil=0.1, rough=0.6)),
    "gt_limestone":  ("stone", dict(light=(0.50, 0.46, 0.38), dark=(0.40, 0.37, 0.30), soil=0.4)),
    "gt_marble_green": ("stone", dict(light=(0.40, 0.48, 0.41), dark=(0.32, 0.39, 0.33), soil=0.1, rough=0.4)),  # verde antico
    "gt_ashlar":     ("gt_ashlar", dict(light=(0.55, 0.51, 0.44), dark=(0.49, 0.46, 0.40), warm=(0.58, 0.50, 0.39))),
    "gt_quadra":     ("gt_ashlar", dict(light=(0.70, 0.68, 0.62), dark=(0.64, 0.62, 0.56), warm=(0.70, 0.65, 0.55), rough=0.85)),  # Pliska white limestone
    "gt_quadra_old": ("gt_ashlar", dict(light=(0.66, 0.63, 0.56), dark=(0.61, 0.58, 0.51), warm=(0.67, 0.61, 0.51), rough=0.88)),  # the motif: a shade older
    "gt_brick_road": ("gt_ashlar", dict(light=(0.45, 0.32, 0.26), dark=(0.38, 0.27, 0.22), warm=(0.48, 0.35, 0.27), rough=0.9)),
    "gt_lime_white": ("gt_ashlar", dict(light=(0.80, 0.78, 0.72), dark=(0.74, 0.72, 0.66), warm=(0.80, 0.75, 0.66), rough=0.7)),
    "gt_red_mortar": ("plain", dict(color=(0.56, 0.36, 0.30), rough=0.95, dust=0.15)),     # lime + crushed brick
    "gt_white_mortar": ("plain", dict(color=(0.62, 0.60, 0.55), rough=0.95, dust=0.4)),
    "gt_carved":     ("plain", dict(color=(0.30, 0.28, 0.24), rough=0.95, dust=0.2)),     # shadow of a cut line
    "gt_marble_white": ("gt_marble", dict(base=(0.60, 0.59, 0.56), vein=(0.40, 0.40, 0.41), vein2=(0.50, 0.49, 0.48))),
    "gt_marble_bardiglio": ("gt_marble", dict(base=(0.53, 0.53, 0.53), vein=(0.40, 0.40, 0.42), scale=0.2)),
    "gt_marble_ivory": ("stone", dict(light=(0.58, 0.55, 0.48), dark=(0.48, 0.45, 0.39), soil=0.1, rough=0.4)),
    "gt_granite":    ("gt_ashlar", dict(light=(0.35, 0.35, 0.36), dark=(0.29, 0.29, 0.30), warm=(0.35, 0.34, 0.33), rough=0.6)),  # tier 5: grey-black granite quadras
    "gt_granite_old": ("gt_ashlar", dict(light=(0.32, 0.32, 0.33), dark=(0.27, 0.27, 0.28), warm=(0.32, 0.31, 0.30), rough=0.62)),
    "gt_amethyst":   ("stone", dict(light=(0.66, 0.58, 0.76), dark=(0.58, 0.50, 0.68), soil=0.0, rough=0.35)),  # violet of HQ 9-11 and bees
    "gt_gold_mortar": ("plain", dict(color=(0.52, 0.42, 0.24), rough=0.5, dust=0.1)),      # gilded joints
    "gt_gold_inlay": ("stone", dict(light=(0.86, 0.63, 0.26), dark=(0.70, 0.50, 0.19), soil=0.0, rough=0.3)),  # reads gold from any angle
    "gt_marble_grey": ("stone", dict(light=(0.47, 0.46, 0.45), dark=(0.37, 0.36, 0.36), soil=0.1, rough=0.45)),
    "gt_ash_stone":  ("stone", dict(light=(0.62, 0.57, 0.47), dark=(0.50, 0.46, 0.38), soil=0.2)),
    "gt_violet_joint": ("glow", dict(color=(0.6, 0.35, 1.0), strength=1.6)),      # faint, still glow in joints
    "gt_violet_rune": ("glow", dict(color=(0.7, 0.45, 1.0), strength=4.0)),
}


def set_reference(obj):
    _ref["obj"] = obj


def stamp(scene):
    """Write the pattern space into every mesh as vertex attributes:
      pcoord  position in metres in pattern space (gun space for parts under the
              reference object, world space for everything static),
      ocoord  position in the object's own space (wood grain, log rings, nets),
      rnd     one random number per object (tone differs from panel to panel).
    Materials read only these, never the object itself, so they give the same
    result when parts are joined and baked to textures for the game.
    Call once after the model is built, with the gun at yaw 0. Curves (hoses)
    are converted to meshes on the way. Terrain objects are skipped."""
    import random

    import numpy as np
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in [o for o in scene.objects if o.type == "CURVE"]:
        me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        new = bpy.data.objects.new(obj.name, me)
        for coll in obj.users_collection:
            coll.objects.link(new)
        new.parent = obj.parent
        new.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
        new.matrix_basis = obj.matrix_basis.copy()
        for poly in me.polygons:
            poly.use_smooth = True
        bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()
    ref = _ref["obj"]
    gun = set()
    if ref is not None:
        stack = [ref]
        while stack:
            o = stack.pop()
            gun.add(o)
            stack.extend(o.children)
        ref_inv = ref.matrix_world.inverted()
    rng = random.Random(20261116)
    for obj in sorted(scene.objects, key=lambda o: o.name):
        if obj.type != "MESH" or obj.get("terrain"):
            continue
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        me = obj.data
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        m = np.array((ref_inv @ obj.matrix_world) if obj in gun else obj.matrix_world, np.float32)
        pc = co @ m[:3, :3].T + m[:3, 3]

        def put(name, kind, key, values):
            a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
            a.data.foreach_set(key, values)
        put("pcoord", "FLOAT_VECTOR", "vector", pc.ravel())
        put("ocoord", "FLOAT_VECTOR", "vector", co.ravel())
        put("rnd", "FLOAT", "value", np.full(n, rng.random(), np.float32))


def register_decal(name, image_path):
    _decals[name] = image_path


def rgb(c):
    return srgb(*c)


class Graph:
    """Tiny helper so node graphs read like formulas."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.N, self.L = self.nt.nodes, self.nt.links

    def node(self, kind, **props):
        n = self.N.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def set(self, sock, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.L.new(value, sock)
        elif isinstance(value, (int, float)):
            sock.default_value = value
        else:
            sock.default_value = tuple(value) if len(value) == 4 or sock.type == "VECTOR" \
                else (*value, 1.0)

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if c is not None:
            self.set(n.inputs[2], c)
        return n.outputs[0]

    def ramp(self, value, lo, hi):
        """Smooth 0..1 step between lo and hi (works for lo > hi too)."""
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.set(n.inputs["Value"], value)
        n.inputs["From Min"].default_value = lo
        n.inputs["From Max"].default_value = hi
        return n.outputs["Result"]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.set(n.inputs["Factor"], fac)
        self.set(n.inputs["A"], a)
        self.set(n.inputs["B"], b)
        return n.outputs["Result"]

    def mixf(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.set(n.inputs["Factor"], fac)
        self.set(n.inputs["A"], a)
        self.set(n.inputs["B"], b)
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=4.0, rough=0.55, distortion=0.0):
        n = self.node("ShaderNodeTexNoise")
        self.L.new(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distortion
        return n.outputs["Fac"]

    def scale_vec(self, vec, s):
        n = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
        self.L.new(vec, n.inputs[0])
        n.inputs[1].default_value = s
        return n.outputs["Vector"]

    def coords(self):
        """Pattern space in metres (vertex attribute written by `stamp`)."""
        return self.node("ShaderNodeAttribute", attribute_name="pcoord").outputs["Vector"]

    def own(self):
        """The object's own space in metres."""
        return self.node("ShaderNodeAttribute", attribute_name="ocoord").outputs["Vector"]

    def rnd(self):
        """One random number per object, 0..1."""
        return self.node("ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"]

    def world(self):
        g = self.node("ShaderNodeNewGeometry")
        sep_n = self.node("ShaderNodeSeparateXYZ")
        self.L.new(g.outputs["Normal"], sep_n.inputs[0])
        sep_p = self.node("ShaderNodeSeparateXYZ")
        self.L.new(g.outputs["Position"], sep_p.inputs[0])
        return g, sep_n.outputs["Z"], sep_p.outputs["Z"]

    def finish(self, color, rough, metallic=0.0, height=None, bump=0.3, bump_dist=0.002,
               alpha=None, coat=0.0):
        out = self.node("ShaderNodeOutputMaterial")
        bsdf = self.node("ShaderNodeBsdfPrincipled")
        bsdf.name = "PBR"
        self.set(bsdf.inputs["Base Color"], color)
        self.set(bsdf.inputs["Roughness"], rough)
        self.set(bsdf.inputs["Metallic"], metallic)
        if coat:
            bsdf.inputs["Coat Weight"].default_value = coat
        if alpha is not None:
            self.set(bsdf.inputs["Alpha"], alpha)
        base_normal = None
        if OPTIONS["bevel_normal"]:
            bev = self.node("ShaderNodeBevel", samples=6)
            bev.inputs["Radius"].default_value = 0.012
            base_normal = bev.outputs["Normal"]
        if height is not None:
            b = self.node("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            b.inputs["Distance"].default_value = bump_dist
            self.L.new(height, b.inputs["Height"])
            if base_normal is not None:
                self.L.new(base_normal, b.inputs["Normal"])
            self.L.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        elif base_normal is not None:
            self.L.new(base_normal, bsdf.inputs["Normal"])
        self.L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return bsdf


def _dust_mask(g, P, amount):
    """Dust settles on upward faces, in cavities and near the ground (Hsu & Wong);
    dried mud is thrown up onto everything below knee height."""
    _, nz, pz = g.world()
    top = g.ramp(nz, 0.15, 0.95)
    low = g.ramp(pz, 1.5, 0.1)
    ao = g.node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.2
    cavity = g.ramp(ao.outputs["AO"], 0.8, 0.3)
    blotch = g.noise(P, 2.2, detail=7, rough=0.7)
    fine = g.noise(P, 30, detail=3)
    base = g.math("ADD", g.math("MULTIPLY", top, 0.5),
                  g.math("ADD", g.math("MULTIPLY", low, 0.4), g.math("MULTIPLY", cavity, 0.6)))
    var = g.math("ADD", g.math("MULTIPLY", blotch, 1.3), g.math("MULTIPLY", fine, 0.35))
    d = g.math("MULTIPLY", g.math("MULTIPLY", base, var), amount)
    splash = g.math("MULTIPLY", g.ramp(g.noise(P, 11, detail=6, rough=0.75), 0.52, 0.62),
                    g.math("MULTIPLY", g.ramp(pz, 0.95, 0.15), min(amount, 1.0)))
    d = g.math("MAXIMUM", d, g.math("MULTIPLY", splash, 0.9))
    return g.math("MINIMUM", d, 0.92), top, cavity


def _painted(name, color, rough, wear=1.0, dust=1.0, primer=PRIMER, bare=BARE_STEEL,
             soot=0.0, camo=None):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    geo = g.node("ShaderNodeNewGeometry")

    # --- paint: tone differs a little per panel and in large soft patches
    tone = g.math("ADD", 0.84, g.math("MULTIPLY", g.rnd(), 0.32))
    patch = g.math("ADD", 0.82, g.math("MULTIPLY", g.noise(P, 1.3, detail=5, rough=0.6), 0.36))
    base = rgb(color)
    for i, cc in enumerate(camo or ()):                  # hard-edged blotches of extra colours
        m = g.ramp(g.noise(P, 3.2 + 1.1 * i, detail=2, rough=0.5, distortion=0.3), 0.47 + 0.06 * i, 0.49 + 0.06 * i)
        base = g.mix(m, base, rgb(cc))
    paint = g.mix(1.0, base, g.math("MULTIPLY", tone, patch), "MULTIPLY")

    # --- exposed edges (convex and concave) via the Bevel node
    bev = g.node("ShaderNodeBevel", samples=4)
    bev.inputs["Radius"].default_value = 0.022
    dot = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.L.new(bev.outputs["Normal"], dot.inputs[0])
    g.L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = g.ramp(dot.outputs["Value"], 0.995, 0.86)

    chip_n = g.noise(P, 48, detail=7, rough=0.68)
    scratch = g.ramp(g.noise(P, 14, detail=9, rough=0.75, distortion=0.4), 0.71, 0.76)
    # wear raises edge and scratch damage; the chip noise itself stays put so a
    # heavily worn part is chipped harder, not uniformly stripped
    wearval = g.math("ADD", g.math("MULTIPLY", edge, 0.7 * wear),
                     g.math("ADD", g.math("MULTIPLY", chip_n, 0.75),
                            g.math("ADD", g.math("MULTIPLY", scratch, 0.22 * wear),
                                   0.05 * (wear - 1.0))))
    primer_m = g.ramp(wearval, 0.585, 0.635)
    bare_m = g.ramp(wearval, 0.78, 0.84) if bare else None

    # --- rust streaks: noise stretched along "down", only on steep faces
    _, nz, _ = g.world()
    steep = g.ramp(g.math("ABSOLUTE", nz), 0.75, 0.3)
    streak = g.ramp(g.noise(g.scale_vec(P, (26, 26, 1.4)), 1.0, detail=3), 0.56, 0.82)
    zone = g.ramp(g.noise(P, 0.8, detail=2), 0.48, 0.72)
    rust_m = g.math("MULTIPLY", g.math("MULTIPLY", streak, zone),
                    g.math("MULTIPLY", steep, 0.55 * min(wear, 1.5)))

    dust_m, top, cavity = _dust_mask(g, P, dust)
    if soot:
        paint = g.mix(g.math("MULTIPLY", g.math("ADD", 0.55, g.math("MULTIPLY", g.noise(P, 5, detail=5), 0.6)), soot),
                      paint, (0.012, 0.012, 0.013, 1))

    col = g.mix(rust_m, paint, rgb(RUST))
    # pale wash-down streaks where rain dragged dust down the sides
    wash = g.math("MULTIPLY", g.ramp(g.noise(g.scale_vec(P, (34, 34, 1.1)), 1.0, detail=4), 0.5, 0.75),
                  g.math("MULTIPLY", steep, 0.3 * min(dust, 1.2)))
    col = g.mix(wash, col, rgb(DUST))
    # oily grime collects in corners and around fittings
    grime = g.math("MULTIPLY", cavity, g.math("ADD", 0.3, g.math("MULTIPLY", g.noise(P, 7, detail=5), 0.5)))
    col = g.mix(grime, col, (0.025, 0.022, 0.018, 1))
    # sun fade: upward faces bleach a little
    col = g.mix(g.math("MULTIPLY", top, 0.12), col, (0.5, 0.5, 0.42, 1))
    col = g.mix(primer_m, col, rgb(primer))
    if bare:
        col = g.mix(bare_m, col, rgb(bare))
    col = g.mix(dust_m, col, rgb(DUST))

    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(P, 38, detail=4), 0.5), 0.18))
    # places polished by hands and boots
    r = g.math("SUBTRACT", r, g.math("MULTIPLY", g.ramp(g.noise(P, 2.7, detail=2), 0.6, 0.8), 0.14))
    r = g.mixf(primer_m, r, 0.75)
    metallic = 0.0
    if bare:
        r = g.mixf(bare_m, r, 0.38)
        metallic = g.math("MULTIPLY", bare_m, g.math("SUBTRACT", 1.0, dust_m))
    r = g.mixf(dust_m, r, 0.95)

    # relief: chips are pits in the paint film, plus a faint orange peel
    h = g.math("SUBTRACT", g.math("MULTIPLY", g.noise(P, 160, detail=2), 0.12),
               g.math("MULTIPLY", primer_m, 0.5))
    g.finish(col, r, metallic, height=h, bump=0.35, bump_dist=0.0015)
    return mat


def _metal(name, color, rough, dust=0.5, rust=0.0):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    smudge = g.noise(P, 9, detail=6, rough=0.7, distortion=0.6)
    col = g.mix(1.0, rgb(color), g.math("ADD", 0.82, g.math("MULTIPLY", smudge, 0.36)), "MULTIPLY")
    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", smudge, 0.5), 0.3))
    metallic = 1.0
    dust_m, _, cavity = _dust_mask(g, P, dust)
    if rust:
        rm = g.math("MULTIPLY", g.ramp(g.noise(P, 6, detail=8, rough=0.7), 0.5, 0.68), rust)
        col = g.mix(rm, col, rgb(RUST))
        r = g.mixf(rm, r, 0.8)
        metallic = g.math("SUBTRACT", 1.0, g.math("MAXIMUM", rm, dust_m))
    else:
        metallic = g.math("SUBTRACT", 1.0, dust_m)
    col = g.mix(dust_m, col, rgb(DUST))
    r = g.mixf(dust_m, r, 0.95)
    g.finish(col, r, metallic, height=g.noise(P, 90, detail=3), bump=0.1, bump_dist=0.001)
    return mat


def _plain(name, color, rough, dust=1.0, sss=0.0):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    dust_m, _, cavity = _dust_mask(g, P, dust)
    var = g.math("ADD", 0.85, g.math("MULTIPLY", g.noise(P, 20, detail=4), 0.3))
    col = g.mix(dust_m, g.mix(1.0, rgb(color), var, "MULTIPLY"), rgb(DUST))
    bsdf = g.finish(col, g.mixf(dust_m, rough, 0.95), 0.0, height=g.noise(P, 120, detail=3),
                    bump=0.15, bump_dist=0.001)
    if sss:     # skin: light scatters a few millimetres under the surface, reddest deepest
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        bsdf.inputs["Subsurface Scale"].default_value = 0.006
    return mat


def _glass(name, color, rough, ior=1.5):
    """Clear glass or crystal: light goes through and bends (Cycles transmission)."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((*color, 1), rough, 0.0)
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["IOR"].default_value = ior
    return mat


def _glow(name, color, strength, alpha=1.0):
    """Something that glows by itself (runes, the heart of a crystal)."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((color[0] * 0.3, color[1] * 0.3, color[2] * 0.3, 1), 0.4)
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:                                  # a ghostly, see-through glow (samodivi)
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def _wood(name, color):
    """Raw sawn softwood (crate battens, tool handles). Grain runs along local Y."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    off = g.node("ShaderNodeVectorMath", operation="ADD")
    g.L.new(g.own(), off.inputs[0])
    g.L.new(g.rnd(), off.inputs[1])
    P = off.outputs["Vector"]
    grain = g.noise(g.scale_vec(P, (90, 4, 90)), 1.0, detail=5, rough=0.6, distortion=1.5)
    rings = g.noise(g.scale_vec(P, (14, 1.2, 14)), 1.0, detail=2, distortion=3.0)
    v = g.math("ADD", 0.72, g.math("ADD", g.math("MULTIPLY", grain, 0.3), g.math("MULTIPLY", rings, 0.3)))
    col = g.mix(1.0, rgb(color), v, "MULTIPLY")
    # weathered grey on top, dust
    Pw = g.coords()
    dust_m, top, _ = _dust_mask(g, Pw, 0.9)
    col = g.mix(g.math("MULTIPLY", top, 0.25), col, (0.35, 0.33, 0.3, 1))
    col = g.mix(dust_m, col, rgb(DUST))
    g.finish(col, 0.82, 0.0, height=grain, bump=0.5, bump_dist=0.002)
    return mat


def _timber(name, light, dark, rough=0.8, weather=0.6, dust=0.7, checks=1.0):
    """Hewn structural timber: grain and seasoning checks run along local Z (the
    length of a Kit.beam), darker latewood, silvery weathering on upward faces.
    Low roughness and little weathering read as oiled hardwood."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    off = g.node("ShaderNodeVectorMath", operation="ADD")
    g.L.new(g.own(), off.inputs[0])
    g.L.new(g.rnd(), off.inputs[1])
    P = off.outputs["Vector"]
    grain = g.noise(g.scale_vec(P, (70, 70, 2.5)), 1.0, detail=6, rough=0.65, distortion=1.2)
    rings = g.noise(g.scale_vec(P, (9, 9, 0.6)), 1.0, detail=3, rough=0.5, distortion=2.5)
    t = g.math("ADD", g.math("MULTIPLY", grain, 0.55), g.math("MULTIPLY", rings, 0.45))
    col = g.mix(g.ramp(t, 0.36, 0.66), rgb(dark), rgb(light))
    # seasoning checks: thin dark cracks along the grain
    vor = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.L.new(g.scale_vec(P, (7, 7, 0.35)), vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 1.0
    crack = g.math("MULTIPLY", g.ramp(vor.outputs["Distance"], 0.035, 0.0),
                   g.math("MULTIPLY", g.ramp(g.noise(P, 1.3, detail=2), 0.45, 0.6), checks))
    col = g.mix(g.math("MULTIPLY", crack, 0.8), col, rgb(tuple(c * 0.35 for c in dark)))
    # adze marks: broad shallow facets across the faces
    adze = g.noise(g.scale_vec(P, (3, 3, 9)), 1.0, detail=2, rough=0.4)
    col = g.mix(1.0, col, g.math("ADD", 0.9, g.math("MULTIPLY", adze, 0.2)), "MULTIPLY")
    Pw = g.coords()
    dust_m, top, _ = _dust_mask(g, Pw, dust)
    col = g.mix(g.math("MULTIPLY", top, weather), col, rgb((0.52, 0.50, 0.46)))
    col = g.mix(dust_m, col, rgb(DUST))
    h = g.math("SUBTRACT", g.math("ADD", g.math("MULTIPLY", grain, 0.6), g.math("MULTIPLY", adze, 0.4)),
               g.math("MULTIPLY", crack, 0.8))
    g.finish(col, g.mixf(dust_m, rough, 0.95), 0.0, height=h, bump=0.6, bump_dist=0.004)
    return mat


def _stone(name, light=(0.60, 0.53, 0.42), dark=(0.40, 0.36, 0.31), soil=1.0, rough=0.9):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    tc = g.node("ShaderNodeTexCoord")
    info = g.node("ShaderNodeObjectInfo")
    P = tc.outputs["Object"]
    n = g.noise(P, 30, detail=6, rough=0.7)
    a = g.mix(info.outputs["Random"], rgb(light), rgb(dark))
    col = g.mix(1.0, a, g.math("ADD", 0.7, g.math("MULTIPLY", n, 0.6)), "MULTIPLY")
    _, nz, _ = g.world()
    col = g.mix(g.math("MULTIPLY", g.ramp(nz, 0.9, -0.2), soil), col, rgb(DUST))   # soil clings to the lower half
    g.finish(col, rough, 0.0, height=n, bump=0.6, bump_dist=0.004)
    return mat


def _dirt(name, masks=True):
    """Dry, compacted soil of a firing position. World-space, real scale.
    Vertex colour "masks": R wheel ruts, G trampled ground, B grass cover,
    A opacity (sprites carry a soil patch that fades out at its edge).
    masks=False: plain soil for heaps and barrier fill (no vertex data needed)."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    geo = g.node("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    rut = tramp = cover = 0.0
    alpha = None
    if masks:
        att = g.node("ShaderNodeAttribute", attribute_name="masks")
        sep = g.node("ShaderNodeSeparateColor")
        g.L.new(att.outputs["Color"], sep.inputs[0])
        rut, tramp, cover = sep.outputs[0], sep.outputs[1], sep.outputs[2]
        alpha = att.outputs["Alpha"]

    macro = g.noise(P, 0.16, detail=3, rough=0.5)
    large = g.noise(P, 0.55, detail=9, rough=0.72)
    med = g.noise(P, 3.1, detail=8, rough=0.7)
    fine = g.noise(P, 34, detail=6, rough=0.8)
    grit = g.noise(P, 170, detail=3, rough=0.8)
    dry, dark, pale = rgb((0.60, 0.50, 0.36)), rgb((0.40, 0.32, 0.22)), rgb((0.74, 0.66, 0.52))
    humus, red = rgb((0.27, 0.22, 0.14)), rgb((0.58, 0.42, 0.28))
    t = g.math("ADD", g.math("MULTIPLY", large, 0.6), g.math("MULTIPLY", med, 0.4))
    col = g.mix(g.ramp(t, 0.38, 0.62), dark, dry)
    col = g.mix(g.math("MULTIPLY", g.ramp(macro, 0.45, 0.7), 0.45), col, red)      # ochre areas
    col = g.mix(g.math("MULTIPLY", g.ramp(fine, 0.48, 0.75), 0.5), col, pale)
    # trampled ground: paler, powdery; turf: dark humus between the blades
    col = g.mix(g.math("MULTIPLY", tramp, g.math("ADD", 0.25, g.math("MULTIPLY", med, 0.5))), col, pale)
    col = g.mix(g.math("MULTIPLY", cover, 0.8), col, humus)
    # ruts: damp compacted earth
    col = g.mix(g.math("MULTIPLY", rut, 0.6), col, dark)
    # gravel: small light and dark grains
    vor = g.node("ShaderNodeTexVoronoi", feature="F1")
    g.L.new(P, vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 95
    pebble = g.math("MULTIPLY", g.ramp(vor.outputs["Distance"], 0.3, 0.14),
                    g.ramp(g.noise(P, 4.5, detail=4), 0.42, 0.62))
    sepv = g.node("ShaderNodeSeparateColor")
    g.L.new(vor.outputs["Color"], sepv.inputs[0])
    col = g.mix(g.math("MULTIPLY", pebble, 0.85), col,
                g.mix(sepv.outputs[0], rgb((0.30, 0.27, 0.23)), rgb((0.78, 0.72, 0.62))))
    # clods: crumbly relief with dark gaps between them
    clod = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.L.new(P, clod.inputs["Vector"])
    clod.inputs["Scale"].default_value = 26
    gap = g.math("MULTIPLY", g.ramp(clod.outputs["Distance"], 0.06, 0.0),
                 g.ramp(g.noise(P, 2.2, detail=3), 0.4, 0.6))
    col = g.mix(g.math("MULTIPLY", gap, 0.45), col, dark)
    col = g.mix(1.0, col, g.math("ADD", 0.78, g.math("MULTIPLY", grit, 0.44)), "MULTIPLY")
    h = g.math("ADD", g.math("MULTIPLY", fine, 0.5),
               g.math("ADD", g.math("MULTIPLY", grit, 0.2),
                      g.math("SUBTRACT", g.math("MULTIPLY", pebble, 0.5), g.math("MULTIPLY", gap, 0.5))))
    g.finish(col, g.mixf(rut, 0.94, 0.72), 0.0, height=h, bump=1.0, bump_dist=0.025, alpha=alpha)
    return mat


def _grass(name):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    info = g.node("ShaderNodeObjectInfo")
    tc = g.node("ShaderNodeTexCoord")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.L.new(tc.outputs["Object"], sep.inputs[0])
    green, straw = rgb((0.33, 0.40, 0.16)), rgb((0.70, 0.62, 0.36))
    col = g.mix(g.ramp(info.outputs["Random"], 0.2, 0.9), green, straw)
    col = g.mix(g.ramp(sep.outputs["Z"], 0.3, 1.0), col, straw)      # tips dry out first
    out = g.node("ShaderNodeOutputMaterial")
    bsdf = g.node("ShaderNodeBsdfPrincipled")
    g.L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    tr = g.node("ShaderNodeBsdfTranslucent")
    g.L.new(col, tr.inputs["Color"])
    mix = g.node("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.3
    g.L.new(bsdf.outputs["BSDF"], mix.inputs[1])
    g.L.new(tr.outputs["BSDF"], mix.inputs[2])
    g.L.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _bore(name):
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    g.finish((0.004, 0.004, 0.004, 1), 0.9)
    return mat


def _decal(name):
    """White stencil paint: an image used as a mask, slightly worn and dusty."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    tex = g.node("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(_decals[name])
    tex.extension = "CLIP"
    P = g.coords()
    worn = g.ramp(g.noise(P, 40, detail=6, rough=0.7), 0.38, 0.5)
    alpha = g.math("MULTIPLY", tex.outputs["Color"], g.math("MULTIPLY", worn, 0.9))
    g.finish(rgb((0.78, 0.77, 0.72)), 0.7, alpha=alpha)
    return mat



def _cloth(name, color, alt=None, dust=0.7, translucent=0.0, wrinkle=18.0):
    """Woven cloth (sandbag hessian, flags). Tone differs from piece to piece."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    rnd = g.rnd()
    tone = g.math("ADD", 0.72, g.math("MULTIPLY", rnd, 0.45))
    col = g.mix(1.0, rgb(color), tone, "MULTIPLY")
    if alt:     # every few pieces come from another batch: other dye, more weathered
        rnd2 = g.math("FRACT", g.math("MULTIPLY", rnd, 7.31))
        col = g.mix(g.ramp(rnd2, 0.62, 0.7), col, g.mix(1.0, rgb(alt), tone, "MULTIPLY"))
    stain = g.noise(P, 7, detail=5, rough=0.7)
    col = g.mix(g.math("MULTIPLY", g.ramp(stain, 0.5, 0.75), 0.35), col, (0.10, 0.08, 0.06, 1))
    _, nz, pz = g.world()
    if dust:
        damp = g.ramp(pz, 0.22, 0.02)                       # wicks moisture from the ground
        col = g.mix(g.math("MULTIPLY", damp, 0.45), col, rgb((0.30, 0.24, 0.17)))
        dust_m, _, _ = _dust_mask(g, P, dust)
        col = g.mix(dust_m, col, rgb(DUST))
    weave = g.noise(P, 220, detail=2)
    wr = g.noise(P, wrinkle, detail=4, rough=0.6)
    h = g.math("ADD", g.math("MULTIPLY", wr, 0.8), g.math("MULTIPLY", weave, 0.2))
    bsdf = g.finish(col, 0.92, 0.0, height=h, bump=0.5, bump_dist=0.012)
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    if translucent:
        out = next(n for n in g.N if n.bl_idname == "ShaderNodeOutputMaterial")
        tr = g.node("ShaderNodeBsdfTranslucent")
        g.L.new(col, tr.inputs["Color"])
        mix = g.node("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = translucent
        g.L.new(bsdf.outputs["BSDF"], mix.inputs[1])
        g.L.new(tr.outputs["BSDF"], mix.inputs[2])
        g.L.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _geotextile(name):
    """HESCO-type barrier: felt liner behind a welded 76 mm galvanised mesh.
    Expects a 1 m wide unit centred on its own Z axis."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    felt = g.noise(P, 5, detail=6, rough=0.7)
    col = g.mix(1.0, rgb((0.68, 0.65, 0.57)), g.math("ADD", 0.76, g.math("MULTIPLY", felt, 0.42)),
                "MULTIPLY")
    _, nz, pz = g.world()
    low = g.ramp(pz, 0.6, 0.0)                              # soil splashed up from the ground
    col = g.mix(g.math("MULTIPLY", low, g.math("ADD", 0.25, g.math("MULTIPLY", felt, 0.7))), col,
                rgb((0.48, 0.40, 0.29)))
    streak = g.ramp(g.noise(g.scale_vec(P, (9, 9, 0.8)), 1.0, detail=3), 0.55, 0.8)
    col = g.mix(g.math("MULTIPLY", streak, 0.3), col, rgb((0.36, 0.30, 0.22)))
    sp = g.node("ShaderNodeSeparateXYZ")
    g.L.new(g.own(), sp.inputs[0])

    def wire(sock):
        fr = g.math("FRACT", g.math("ADD", g.math("MULTIPLY", sock, 13.12), 100.5))
        return g.math("LESS_THAN", fr, 0.09)
    # a side face is the one whose own x (or y) sits at the unit's skin
    on_x = g.math("GREATER_THAN", g.math("ABSOLUTE", sp.outputs["X"]), 0.44)
    upright = g.math("MAXIMUM", g.math("MULTIPLY", wire(sp.outputs["Y"]), on_x),
                     g.math("MULTIPLY", wire(sp.outputs["X"]), g.math("SUBTRACT", 1.0, on_x)))
    line = g.math("MAXIMUM", wire(sp.outputs["Z"]), upright)
    col = g.mix(line, col, rgb((0.43, 0.44, 0.45)))
    h = g.math("ADD", g.math("MULTIPLY", felt, 0.5), line)
    g.finish(col, g.mixf(line, 0.92, 0.45), g.math("MULTIPLY", line, 0.8), height=h, bump=0.5,
             bump_dist=0.006)
    return mat


def _concrete(name):
    """Cast concrete hardstanding: 2.5 m bays, joints, hairline cracks, oil, drifted soil."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    geo = g.node("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    sp = g.node("ShaderNodeSeparateXYZ")
    g.L.new(P, sp.inputs[0])
    large = g.noise(P, 0.35, detail=6, rough=0.65)
    med = g.noise(P, 4, detail=7, rough=0.7)
    speck = g.noise(P, 260, detail=2)
    v = g.math("ADD", 0.72, g.math("ADD", g.math("MULTIPLY", large, 0.3), g.math("MULTIPLY", med, 0.24)))
    col = g.mix(1.0, rgb((0.62, 0.61, 0.58)), v, "MULTIPLY")
    drift = g.ramp(g.noise(P, 0.9, detail=6, rough=0.72), 0.46, 0.74)
    col = g.mix(g.math("MULTIPLY", drift, 0.6), col, rgb(DUST))
    stain = g.ramp(g.noise(P, 1.6, detail=4, rough=0.6, distortion=0.8), 0.64, 0.74)
    col = g.mix(g.math("MULTIPLY", stain, 0.6), col, (0.03, 0.028, 0.025, 1))
    joint = None
    for axis in "XY":
        fr = g.math("FRACT", g.math("ADD", g.math("MULTIPLY", sp.outputs[axis], 0.4), 100.5))
        j = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", fr, 0.5)), 0.0042, 0.0018)
        joint = j if joint is None else g.math("MAXIMUM", joint, j)
    col = g.mix(g.math("MULTIPLY", joint, 0.85), col, (0.02, 0.02, 0.02, 1))
    vor = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    warp = g.node("ShaderNodeVectorMath", operation="ADD")
    g.L.new(P, warp.inputs[0])
    wn = g.node("ShaderNodeTexNoise")
    g.L.new(P, wn.inputs["Vector"])
    wn.inputs["Scale"].default_value = 1.5
    g.L.new(wn.outputs["Color"], warp.inputs[1])
    g.L.new(warp.outputs["Vector"], vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 0.8
    crack = g.math("MULTIPLY", g.ramp(vor.outputs["Distance"], 0.007, 0.0),
                   g.ramp(g.noise(P, 0.45, detail=2), 0.45, 0.58))
    col = g.mix(g.math("MULTIPLY", crack, 0.75), col, (0.03, 0.03, 0.03, 1))
    col = g.mix(1.0, col, g.math("ADD", 0.9, g.math("MULTIPLY", speck, 0.2)), "MULTIPLY")
    h = g.math("SUBTRACT", g.math("ADD", g.math("MULTIPLY", speck, 0.3), g.math("MULTIPLY", med, 0.3)),
               g.math("ADD", joint, g.math("MULTIPLY", crack, 0.6)))
    g.finish(col, g.mixf(stain, 0.86, 0.5), 0.0, height=h, bump=0.6, bump_dist=0.004)
    return mat


def _log(name):
    """Round timber standing on end: furrowed bark on the side, growth rings on the cut."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    rnd = g.rnd()
    sp = g.node("ShaderNodeSeparateXYZ")
    g.L.new(g.own(), sp.inputs[0])
    _, nz, _ = g.world()                                    # logs stand upright
    bark = g.noise(g.scale_vec(P, (55, 55, 3.5)), 1.0, detail=5, rough=0.65, distortion=0.6)
    bcol = g.mix(g.ramp(bark, 0.35, 0.72), rgb((0.20, 0.15, 0.11)), rgb((0.47, 0.41, 0.33)))
    bcol = g.mix(1.0, bcol, g.math("ADD", 0.8, g.math("MULTIPLY", rnd, 0.4)), "MULTIPLY")
    r = g.math("SQRT", g.math("ADD", g.math("POWER", sp.outputs["X"], 2.0),
                              g.math("POWER", sp.outputs["Y"], 2.0)))
    rings = g.math("SINE", g.math("ADD", g.math("MULTIPLY", r, 230.0),
                                  g.math("MULTIPLY", g.noise(P, 20, detail=2), 5.0)))
    ecol = g.mix(g.ramp(rings, -0.4, 0.6), rgb((0.52, 0.40, 0.25)), rgb((0.76, 0.64, 0.44)))
    ecol = g.mix(g.math("MULTIPLY", rnd, 0.6), ecol, rgb((0.47, 0.45, 0.42)))
    end = g.ramp(g.math("ABSOLUTE", nz), 0.6, 0.9)
    col = g.mix(end, bcol, ecol)
    dust_m, _, _ = _dust_mask(g, P, 0.6)
    col = g.mix(dust_m, col, rgb(DUST))
    h = g.mixf(end, bark, g.math("MULTIPLY", rings, 0.15))
    g.finish(col, 0.9, 0.0, height=h, bump=0.9, bump_dist=0.012)
    return mat


def _camo_net(name):
    """Camouflage net: a 7 cm mesh garnished with leaf-cut scrim, about 60 % cover.
    Alpha cut-out, so the sun shines through and dapples whatever is underneath."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.own()
    vor = g.node("ShaderNodeTexVoronoi", feature="F1", voronoi_dimensions="2D")
    g.L.new(P, vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 11.0
    sc = g.node("ShaderNodeSeparateColor")
    g.L.new(vor.outputs["Color"], sc.inputs[0])
    present = g.math("GREATER_THAN", sc.outputs[0], 0.25)
    leaf = g.ramp(vor.outputs["Distance"], 0.6, 0.48)
    torn = g.ramp(g.noise(P, 3.5, detail=3), 0.3, 0.42)
    garnish = g.math("MULTIPLY", g.math("MULTIPLY", present, leaf), torn)
    sp = g.node("ShaderNodeSeparateXYZ")
    g.L.new(P, sp.inputs[0])
    line = None
    for axis in "XY":
        fr = g.math("FRACT", g.math("ADD", g.math("MULTIPLY", sp.outputs[axis], 14.3), 100.0))
        on = g.math("LESS_THAN", fr, 0.08)
        line = on if line is None else g.math("MAXIMUM", line, on)
    alpha = g.math("MAXIMUM", garnish, g.math("MULTIPLY", line, 0.7))
    blot = g.noise(P, 0.9, detail=3, rough=0.5)
    c = g.mix(g.ramp(blot, 0.42, 0.5), rgb((0.17, 0.22, 0.12)), rgb((0.36, 0.37, 0.21)))
    c = g.mix(g.ramp(g.noise(P, 1.7, detail=2), 0.57, 0.63), c, rgb((0.37, 0.28, 0.18)))
    c = g.mix(1.0, c, g.math("ADD", 0.7, g.math("MULTIPLY", sc.outputs[1], 0.6)), "MULTIPLY")
    c = g.mix(g.math("MULTIPLY", line, g.math("SUBTRACT", 1.0, garnish)), c, rgb((0.10, 0.12, 0.08)))
    g.finish(c, 0.85, 0.0, alpha=alpha)
    return mat


def _screen(name):
    """Powered-on rugged display: dark glass with a faint green glow."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((0.01, 0.02, 0.012, 1), 0.08)
    bsdf.inputs["Emission Color"].default_value = (0.25, 0.9, 0.4, 1)
    bsdf.inputs["Emission Strength"].default_value = 60.0
    return mat


def _ember(name):
    """Glowing coals: dark char with an orange glow that varies across the bed."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    hot = g.ramp(g.noise(P, 9, detail=5, rough=0.6), 0.42, 0.68)
    bsdf = g.finish(g.mix(hot, (0.03, 0.025, 0.02, 1), (0.30, 0.08, 0.02, 1)), 0.8, 0.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.38, 0.08, 1)
    g.L.new(g.math("MULTIPLY", hot, 14.0), bsdf.inputs["Emission Strength"])
    return mat


def _arc(name):
    """Charged coils and capacitor cores: dark glass with an electric blue glow."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((0.02, 0.04, 0.08, 1), 0.15)
    bsdf.inputs["Emission Color"].default_value = (0.35, 0.65, 1.0, 1)
    bsdf.inputs["Emission Strength"].default_value = 16.0
    return mat


def _lamp(name):
    """A lit lamp: warm white glow (lime light, arc, magnesium)."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((0.9, 0.86, 0.7, 1), 0.2)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.9, 0.68, 1)
    bsdf.inputs["Emission Strength"].default_value = 5.0
    return mat


def _scales(name, color, belly, rough=0.32, size=26.0):
    """Living scaled skin: domed scales (Voronoi cells) darker in the seams, a paler belly where the
    mesh's "belly" attribute is 1, a faint wet sheen."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.own()
    vor = g.node("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = size
    g.L.new(P, vor.inputs["Vector"])
    d = vor.outputs["Distance"]
    bel = g.node("ShaderNodeAttribute", attribute_name="belly").outputs["Fac"]
    bm = g.ramp(bel, 0.35, 0.75)
    mottle = g.noise(P, 3.5, detail=5, rough=0.6)
    back = g.mix(g.ramp(mottle, 0.45, 0.65), rgb(color), [c * 1.6 for c in color] + [1.0])
    col = g.mix(bm, back, rgb(belly))
    seam = g.ramp(d, 0.25, 0.55)                     # cell edges
    col = g.mix(g.math("MULTIPLY", seam, 0.55), col, (0.01, 0.012, 0.012, 1))
    h = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", d, 1.4))
    r = g.mixf(seam, rough, rough + 0.25)
    g.finish(col, r, 0.0, height=h, bump=0.6, bump_dist=0.004, coat=0.1)
    return mat


GROUND_PERIOD = [None]      # set by paving.Tier: pattern space wraps with it, so seamless tiles stay seamless


def _gt_space(g, per_flag=True):
    """Pattern space of the paved ground: world metres, wrapped with the tile's period, and shifted
    by each flag's own random number so no two flags share the same veins."""
    P = g.coords()
    if GROUND_PERIOD[0]:
        w = g.node("ShaderNodeVectorMath", operation="WRAP")
        g.L.new(P, w.inputs[0])
        w.inputs[1].default_value = (GROUND_PERIOD[0], GROUND_PERIOD[0], 1000.0)
        w.inputs[2].default_value = (0.0, 0.0, -1000.0)
        P = w.outputs["Vector"]
    if not per_flag:
        return P
    c = g.node("ShaderNodeCombineXYZ")
    g.set(c.inputs[0], g.rnd())
    g.set(c.inputs[1], g.math("FRACT", g.math("MULTIPLY", g.rnd(), 7.31)))
    ma = g.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
    g.L.new(c.outputs[0], ma.inputs[0])
    ma.inputs[1].default_value = (137.0, 211.0, 0.0)
    g.L.new(P, ma.inputs[2])
    return ma.outputs["Vector"]


def _gt_ashlar(name, light, dark, warm, rough=0.82):
    """Dressed building stone of a medieval paving: each block its own tone (some warmer),
    tooled surface, weathering darker in broad patches."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = _gt_space(g)
    W = _gt_space(g, per_flag=False)
    r = g.rnd()
    col = g.mix(r, rgb(light), rgb(dark))
    col = g.mix(g.math("MULTIPLY", g.ramp(g.math("FRACT", g.math("MULTIPLY", r, 13.7)), 0.62, 0.9), 0.35), col, rgb(warm))
    n = g.noise(P, 9, detail=6, rough=0.65)
    fine = g.noise(P, 48, detail=4, rough=0.7)
    col = g.mix(1.0, col, g.math("ADD", 0.86, g.math("MULTIPLY", n, 0.28)), "MULTIPLY")
    pits = g.ramp(fine, 0.62, 0.7)
    col = g.mix(g.math("MULTIPLY", pits, 0.25), col, rgb(dark))
    weather = g.ramp(g.noise(W, 0.22, detail=3), 0.5, 0.72)
    col = g.mix(g.math("MULTIPLY", weather, 0.22), col, rgb((0.30, 0.28, 0.23)))
    g.finish(col, rough, 0.0, height=g.math("ADD", n, g.math("MULTIPLY", fine, 0.3)), bump=0.5, bump_dist=0.004)
    return mat


def _gt_marble(name, base, vein, vein2=None, rough=0.32, scale=0.13):
    """Real marble: a calm ground with soft clouds, long thin veins and finer secondary veins,
    different on every slab."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = _gt_space(g)
    r = g.rnd()
    col = g.mix(g.math("MULTIPLY", r, 0.5), rgb(base), rgb(tuple(c * 0.9 for c in base)))
    cloud = g.noise(P, 1.4, detail=4, rough=0.55)
    col = g.mix(1.0, col, g.math("ADD", 0.94, g.math("MULTIPLY", cloud, 0.12)), "MULTIPLY")

    def veins(sc, width, distortion, detail, direction):
        w = g.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=direction, wave_profile="SIN")
        g.L.new(P, w.inputs["Vector"])
        w.inputs["Scale"].default_value = sc
        w.inputs["Distortion"].default_value = distortion
        w.inputs["Detail"].default_value = detail
        w.inputs["Detail Scale"].default_value = 1.2
        return g.ramp(w.outputs["Fac"], 1.0 - width, 1.0)
    fade = g.ramp(g.noise(P, 0.35, detail=2), 0.38, 0.62)                       # veins come and go
    col = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", veins(scale, 0.02, 5.0, 3, "DIAGONAL"), fade), 0.4), col,
                rgb(vein))                                                         # long, flowing
    col = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", veins(scale * 1.7, 0.012, 7.0, 2, "X"), g.math("SUBTRACT", 1.0, fade)),
                       0.18), col, rgb(vein2 or vein))
    g.finish(col, rough, 0.0, height=cloud, bump=0.05, bump_dist=0.002)
    return mat


def _granite(name, light, dark, speck=(0.07, 0.07, 0.08), grain=140, rough=0.72, dust=0.35):
    """Real grey granite: broad mottling, mineral grains (dark mica, pale quartz and feldspar)
    and a fine pitted surface; dirt settles in the hollows."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    mottle = g.noise(P, 1.4, detail=6, rough=0.65)
    col = g.mix(g.ramp(mottle, 0.35, 0.7), rgb(dark), rgb(light))
    vor = g.node("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = grain
    g.L.new(P, vor.inputs["Vector"])
    sep = g.node("ShaderNodeSeparateColor")
    g.L.new(vor.outputs["Color"], sep.inputs[0])
    mica = g.ramp(sep.outputs[0], 0.8, 0.88)
    quartz = g.ramp(sep.outputs[1], 0.86, 0.93)
    col = g.mix(mica, col, rgb(speck))
    col = g.mix(quartz, col, rgb(tuple(min(1.0, c * 1.35) for c in light)))
    col = g.mix(1.0, col, g.math("ADD", 0.9, g.math("MULTIPLY", g.noise(P, 18, detail=4), 0.2)), "MULTIPLY")
    dust_m, _, cavity = _dust_mask(g, P, dust)
    col = g.mix(dust_m, col, rgb(DUST))
    h = g.math("ADD", g.math("MULTIPLY", g.noise(P, 40, detail=5, rough=0.7), 0.6),
               g.math("MULTIPLY", vor.outputs["Distance"], 0.25))
    r = g.mixf(mica, rough, 0.35)
    g.finish(col, r, 0.0, height=h, bump=0.35, bump_dist=0.003)
    return mat


def _flint(name, color, alt, rough, sss=0.0, coat=0.0, speck=False):
    """Knapped stone (flint, basalt, obsidian): smooth waxy faces with shell-like (conchoidal)
    ripples, cloudy bands of a second tone."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    band = g.ramp(g.noise(P, 5, detail=5, rough=0.6, distortion=1.5), 0.4, 0.65)
    col = g.mix(band, rgb(color), rgb(alt))
    if speck:
        col = g.mix(g.ramp(g.noise(P, 220, detail=2), 0.66, 0.72), col, rgb(tuple(c * 2.5 for c in alt)))
    vor = g.node("ShaderNodeTexVoronoi", feature="SMOOTH_F1")
    vor.inputs["Scale"].default_value = 14
    g.L.new(P, vor.inputs["Vector"])
    h = g.math("ADD", vor.outputs["Distance"], g.math("MULTIPLY", g.noise(P, 60, detail=3), 0.15))
    bsdf = g.finish(col, rough, 0.0, height=h, bump=0.25, bump_dist=0.003, coat=coat)
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (0.6, 0.6, 0.55)
        bsdf.inputs["Subsurface Scale"].default_value = 0.004
    return mat


def _veil(name, color, strength, alpha):
    """A see-through glowing skin (ghost wings): faint emission, mostly transparent."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    bsdf = g.finish((color[0] * 0.3, color[1] * 0.3, color[2] * 0.3, 1), 0.4, alpha=alpha)
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def _bonegloss(name, color, vein, rough, metallic=0.0):
    """Lacquered bone (level VII): warm ivory under a clear coat, faint marble-like veins."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    v = g.ramp(g.noise(P, 4, detail=6, rough=0.65, distortion=2.2), 0.47, 0.53)
    col = g.mix(g.math("MULTIPLY", v, 0.55), rgb(color), rgb(vein))
    g.finish(col, rough, metallic, height=g.noise(P, 90, detail=3), bump=0.08, bump_dist=0.001, coat=1.0)
    return mat



# ---------------------------------------------------------------------------
# battle-worn kit of the Войвода (models/voivode.py): every surface tells of campaigns
def _wave(g, P, scale, distortion=10.0, detail=3.0, kind="BANDS", profile="SIN"):
    n = g.node("ShaderNodeTexWave", wave_type=kind, wave_profile=profile)
    g.L.new(P, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Distortion"].default_value = distortion
    n.inputs["Detail"].default_value = detail
    n.inputs["Detail Scale"].default_value = 1.5
    return n.outputs["Fac"]


def _voronoi(g, P, scale, feature="F1", out="Distance"):
    n = g.node("ShaderNodeTexVoronoi", feature=feature)
    g.L.new(P, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    return n.outputs[out]


def _scroll(g, P, scale):
    """Filigree mask (0..1): two warped wave sets crossed, thin lines, like couched cord
    embroidery seen from a few metres."""
    a = _wave(g, P, scale, distortion=14.0, detail=4.0, kind="RINGS")
    b = _wave(g, g.scale_vec(P, (1.0, 1.3, 0.8)), scale * 0.7, distortion=9.0, detail=3.0)
    la = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", a, 0.5)), 0.12, 0.04)
    lb = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", b, 0.5)), 0.1, 0.03)
    return g.math("MINIMUM", g.math("ADD", la, lb), 1.0)


def _worn_layers(g, P, col, dust, grime, mud, soot):
    """Shared battle wear for cloth and leather: sun-faded tops, big pale dust patches,
    dark grime in folds, mud caked low and splashed up, powder soot, a few old stains."""
    _, nz, pz = g.world()
    top = g.ramp(nz, 0.2, 0.9)
    ao = g.node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.08
    fold = g.ramp(ao.outputs["AO"], 0.85, 0.35)
    col = g.mix(g.math("MULTIPLY", top, 0.12 * dust), col, rgb((0.30, 0.29, 0.28)))      # sun fade
    patch = g.ramp(g.noise(P, 3.5, detail=7, rough=0.72), 0.5, 0.78)
    col = g.mix(g.math("MULTIPLY", patch, 0.45 * dust), col, rgb((0.42, 0.36, 0.27)))   # dust ground in
    col = g.mix(g.math("MULTIPLY", fold, grime), col, rgb((0.03, 0.025, 0.02)))         # grime in folds
    stain = g.ramp(g.noise(P, 6.0, detail=5, rough=0.6, distortion=0.8), 0.62, 0.7)
    col = g.mix(g.math("MULTIPLY", stain, 0.5 * grime), col, rgb((0.09, 0.05, 0.03)))   # old dark stains
    if soot:
        sp = g.ramp(g.noise(P, 4.0, detail=6, rough=0.7, distortion=1.2), 0.64, 0.74)
        col = g.mix(g.math("MULTIPLY", sp, soot), col, rgb((0.02, 0.02, 0.02)))
    if mud:
        low = g.ramp(pz, 0.55, 0.05)
        crust = g.ramp(g.noise(P, 9, detail=6, rough=0.75), 0.42, 0.55)
        splash = g.math("MULTIPLY", g.ramp(g.noise(P, 26, detail=4, rough=0.7), 0.6, 0.66), g.ramp(pz, 1.0, 0.3))
        m = g.math("MINIMUM", g.math("ADD", g.math("MULTIPLY", low, crust), splash), 1.0)
        col = g.mix(g.math("MULTIPLY", m, mud), col, rgb((0.19, 0.145, 0.1)))
    dust_m, _, _ = _dust_mask(g, P, dust * 0.6)
    col = g.mix(dust_m, col, rgb(DUST))
    return col, dust_m


def _worn_cloth(name, color, alt=None, dust=0.8, grime=0.6, mud=0.6, soot=0.3, emb=None, emb_scale=40.0,
                wrinkle=9.0, threadbare=0.4):
    """Wool or linen after a campaign. `emb`: colour of embroidery thread worked over the
    whole piece (black-on-black shirt), metallic when it is gold."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    rnd = g.rnd()
    tone = g.math("ADD", 0.8, g.math("MULTIPLY", rnd, 0.35))
    col = g.mix(1.0, rgb(color), tone, "MULTIPLY")
    if alt:
        col = g.mix(g.ramp(g.noise(P, 1.6, detail=3), 0.45, 0.7), col, rgb(alt))
    rough = 0.9
    metal = 0.0
    if emb is not None:
        m = _scroll(g, P, emb_scale)
        col = g.mix(m, col, rgb(emb))
        rough = g.mixf(m, 0.9, 0.55)
    bare = g.ramp(g.noise(P, 18, detail=5, rough=0.7), 0.66, 0.74)                   # threadbare, shiny
    col = g.mix(g.math("MULTIPLY", bare, threadbare), col, g.mix(1.0, col, (1.5, 1.5, 1.5, 1.0), "MULTIPLY"))
    col, dust_m = _worn_layers(g, P, col, dust, grime, mud, soot)
    weave = g.noise(P, 260, detail=2)
    wr = g.noise(P, wrinkle, detail=5, rough=0.6)
    h = g.math("ADD", g.math("MULTIPLY", wr, 0.8), g.math("MULTIPLY", weave, 0.25))
    bsdf = g.finish(col, g.mixf(dust_m, rough, 0.97), metal, height=h, bump=0.6, bump_dist=0.01)
    bsdf.inputs["Sheen Weight"].default_value = 0.12
    return mat


def _embroidery(name, ground, thread, cover=0.55, scale=55.0, dust=0.7, grime=0.7, tarnish=0.75, rough=0.38):
    """Gold cord couched on wool: borders of the coat and the cape. Metal thread is
    tarnished in the folds, rubbed bright on the ridges, some cord torn away."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    m = _scroll(g, P, scale)
    dots = g.ramp(_voronoi(g, P, scale * 0.8), 0.12, 0.06)
    m = g.math("MINIMUM", g.math("ADD", m, g.math("MULTIPLY", dots, 0.8)), 1.0)
    edge = g.ramp(g.noise(P, 120, detail=2), 0.3, 0.5)                                  # solid cord rows
    m = g.math("MAXIMUM", m, g.math("MULTIPLY", edge, cover))
    lost = g.ramp(g.noise(P, 7, detail=6, rough=0.7), 0.66, 0.72)                        # torn away
    m = g.math("MULTIPLY", m, g.math("SUBTRACT", 1.0, lost))
    ao = g.node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.06
    recess = g.ramp(ao.outputs["AO"], 0.9, 0.4)
    gold = g.mix(1.0, rgb(thread), g.math("ADD", 0.75, g.math("MULTIPLY", g.noise(P, 40, detail=3), 0.4)), "MULTIPLY")
    gold = g.mix(g.math("MULTIPLY", recess, tarnish), gold, rgb((0.16, 0.11, 0.05)))
    wool = g.mix(1.0, rgb(ground), g.math("ADD", 0.8, g.math("MULTIPLY", g.noise(P, 3, detail=4), 0.35)), "MULTIPLY")
    col = g.mix(m, wool, gold)
    col, dust_m = _worn_layers(g, P, col, dust, grime, 0.5, 0.25)
    metallic = g.math("MULTIPLY", m, g.math("SUBTRACT", 1.0, dust_m))
    r = g.mixf(m, 0.9, rough)
    h = g.math("ADD", g.math("MULTIPLY", m, 0.7), g.math("MULTIPLY", g.noise(P, 300, detail=2), 0.2))
    bsdf = g.finish(col, g.mixf(dust_m, r, 0.95), metallic, height=h, bump=0.9, bump_dist=0.004)
    bsdf.inputs["Sheen Weight"].default_value = 0.2
    return mat


def _worn_metal(name, color, rough=0.3, tarnish=0.6, dust=0.5, dents=0.6, scratches=0.8):
    """Brass and steel carried through campaigns: dark tarnish in recesses and patches,
    edges and high spots rubbed bright, scratches and sword nicks, dents, dust."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    geo = g.node("ShaderNodeNewGeometry")
    bev = g.node("ShaderNodeBevel", samples=4)
    bev.inputs["Radius"].default_value = 0.008
    dot = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.L.new(bev.outputs["Normal"], dot.inputs[0])
    g.L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = g.ramp(dot.outputs["Value"], 0.995, 0.9)
    ao = g.node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.05
    cav = g.ramp(ao.outputs["AO"], 0.92, 0.45)
    smudge = g.noise(P, 9, detail=6, rough=0.7, distortion=0.6)
    col = g.mix(1.0, rgb(color), g.math("ADD", 0.78, g.math("MULTIPLY", smudge, 0.4)), "MULTIPLY")
    tz = g.math("ADD", g.math("MULTIPLY", cav, 0.9), g.math("MULTIPLY", g.ramp(g.noise(P, 5, detail=6, rough=0.7), 0.38, 0.62), 0.8))
    tz = g.math("MINIMUM", g.math("MULTIPLY", tz, tarnish), 0.95)
    col = g.mix(tz, col, rgb((0.13, 0.10, 0.05)))                                         # tarnish
    verd = g.math("MULTIPLY", g.ramp(g.noise(P, 14, detail=5), 0.68, 0.75), g.math("MULTIPLY", cav, tarnish))
    col = g.mix(verd, col, rgb((0.16, 0.24, 0.18)))                                       # verdigris specks
    r = g.math("ADD", rough, g.math("MULTIPLY", tz, 0.35))
    shine = g.math("MULTIPLY", edge, 0.8)
    col = g.mix(shine, col, rgb(tuple(min(1.0, c * 1.15) for c in color)))
    r = g.mixf(shine, r, 0.18)
    sc = g.ramp(g.noise(g.scale_vec(P, (90.0, 6.0, 40.0)), 1.0, detail=4, rough=0.6), 0.72, 0.76)
    sc2 = g.ramp(g.noise(g.scale_vec(P, (8.0, 70.0, 50.0)), 1.0, detail=4, rough=0.6), 0.73, 0.77)
    scr = g.math("MULTIPLY", g.math("MAXIMUM", sc, sc2), scratches)
    col = g.mix(scr, col, rgb(tuple(min(1.0, c * 1.2) for c in color)))
    r = g.mixf(scr, r, 0.25)
    dust_m, _, _ = _dust_mask(g, P, dust)
    col = g.mix(dust_m, col, rgb(DUST))
    r = g.mixf(dust_m, r, 0.95)
    metallic = g.math("SUBTRACT", 1.0, g.math("MAXIMUM", dust_m, g.math("MULTIPLY", tz, 0.6)))
    dent = g.math("MULTIPLY", g.ramp(_voronoi(g, P, 7.0), 0.0, 0.35), dents)
    h = g.math("ADD", dent, g.math("MULTIPLY", g.math("MAXIMUM", sc, sc2), -0.15 * scratches))
    g.finish(col, r, metallic, height=h, bump=0.35, bump_dist=0.004)
    return mat


def _worn_leather(name, color, rough=0.6, dust=0.7, cracks=0.7, mud=0.5):
    """Old leather: crazed cracks, edges scuffed pale, dark with grease where handled."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    col = g.mix(1.0, rgb(color), g.math("ADD", 0.75, g.math("MULTIPLY", g.noise(P, 6, detail=5), 0.5)), "MULTIPLY")
    geo = g.node("ShaderNodeNewGeometry")
    bev = g.node("ShaderNodeBevel", samples=4)
    bev.inputs["Radius"].default_value = 0.01
    dot = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.L.new(bev.outputs["Normal"], dot.inputs[0])
    g.L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = g.ramp(dot.outputs["Value"], 0.995, 0.9)
    col = g.mix(g.math("MULTIPLY", edge, 0.6), col, g.mix(0.5, col, rgb((0.55, 0.42, 0.3))))   # scuffed edges
    crack = g.ramp(_voronoi(g, P, 90.0, feature="DISTANCE_TO_EDGE"), 0.04, 0.0)
    crack = g.math("MULTIPLY", crack, g.math("MULTIPLY", g.ramp(g.noise(P, 4, detail=3), 0.4, 0.65), cracks))
    col = g.mix(crack, col, rgb((0.04, 0.03, 0.02)))
    col, dust_m = _worn_layers(g, P, col, dust, 0.6, mud, 0.2)
    h = g.math("SUBTRACT", g.math("MULTIPLY", g.noise(P, 140, detail=3), 0.3), crack)
    g.finish(col, g.mixf(dust_m, rough, 0.95), 0.0, height=h, bump=0.4, bump_dist=0.003)
    return mat


def _battle_skin(name, color, rough=0.5, grime=0.6, sss=0.2):
    """Sun-burnt skin with powder smoke, sweat and dust on it."""
    mat = bpy.data.materials.new(f"{name}__photoreal")
    g = Graph(mat)
    P = g.coords()
    blot = g.noise(P, 14, detail=5, rough=0.6)
    col = g.mix(1.0, rgb(color), g.math("ADD", 0.82, g.math("MULTIPLY", blot, 0.32)), "MULTIPLY")
    red = g.ramp(g.noise(P, 30, detail=3), 0.55, 0.75)
    col = g.mix(g.math("MULTIPLY", red, 0.25), col, rgb((0.55, 0.25, 0.18)))
    soot = g.ramp(g.noise(P, 8, detail=6, rough=0.75, distortion=0.9), 0.6, 0.72)
    col = g.mix(g.math("MULTIPLY", soot, grime), col, rgb((0.12, 0.09, 0.07)))
    dust_m, _, _ = _dust_mask(g, P, 0.35 * grime)
    col = g.mix(dust_m, col, rgb(DUST))
    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(P, 25, detail=3), 0.5), 0.3))
    bsdf = g.finish(col, r, 0.0, height=g.noise(P, 400, detail=3), bump=0.2, bump_dist=0.0008)
    bsdf.inputs["Subsurface Weight"].default_value = sss
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    bsdf.inputs["Subsurface Scale"].default_value = 0.006
    return mat

_BUILDERS = {"veil": _veil, "bonegloss": _bonegloss, "painted": _painted, "metal": _metal, "plain": _plain, "wood": _wood, "timber": _timber,
             "stone": _stone, "dirt": _dirt, "grass": _grass, "bore": _bore, "cloth": _cloth,
             "geotextile": _geotextile, "concrete": _concrete, "log": _log, "camo_net": _camo_net,
             "screen": _screen, "ember": _ember, "arc": _arc, "lamp": _lamp, "glass": _glass, "glow": _glow, "scales": _scales,
             "granite": _granite, "worn_cloth": _worn_cloth, "embroidery": _embroidery,
             "worn_metal": _worn_metal, "worn_leather": _worn_leather, "battle_skin": _battle_skin, "flint": _flint, "gt_ashlar": _gt_ashlar, "gt_marble": _gt_marble}


def build(name):
    if name in _decals:
        return _decal(name)
    kind, kw = SPEC[name]
    return _BUILDERS[kind](name, **kw)
