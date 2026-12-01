# /// script
# requires-python = "==3.13.*"
# dependencies = ["bpy==5.2.*"]
# ///
"""Blender as a library: build the kit, art/dragon_kit.glb and art/dragon_kit.blend.

deno task art      uses Blender 5.2 (the header above)
deno task art:lts  uses Blender 4.5 LTS, for Intel Macs, which Blender 5 dropped
deno task blender  opens art/dragon_kit.blend in the Blender app, to look around

Every piece fills one 1x1 grid cell and is made by a builder function listed in
PIECES (the dragon) or TILES (the ground). The dragon is a line of little bugs: each
is a sphere with two cylindrical wings out of its back, and the big white head wears
two black cylinder eyes instead. The tiles still use voxels(). A builder can make any
geometry Blender's Python API can: swap one out and the game picks it up by name.

Conventions the game relies on (Blender coordinates, Z up):
  - A cell spans x and y from -0.5 to 0.5. +Y is the direction of travel.
  - Openings must match Kit.OPENINGS in core/kit.gd: the head and tail join the
    body at the back and front, the turn joins the back and the right side.
  - Floors lie with their top at z = 0; everything else stands on z = 0.

Editing by hand in Blender instead:
  The game loads only art/dragon_kit.glb, never the .blend. After editing a .blend in
  Blender, export it yourself with File > Export > glTF 2.0 (.glb/.gltf):
    Format: glTF Binary (.glb)        File: art/dragon_kit.glb
    Include: no Limit to boxes ticked; Cameras and Punctual Lights unticked
    Transform: +Y Up ticked           Mesh: Apply Modifiers ticked
  and keep the object names (head, straight, turn, tail, floor, wall, ...).
  WARNING: deno task art rewrites BOTH art/dragon_kit.blend and art/dragon_kit.glb,
  erasing hand edits. Before editing, File > Save As a copy such as art/my_kit.blend
  (deno task blender art/my_kit.blend reopens it). The tradeoff: from then on the
  kit lives in that file, not in this script, so a change here no longer reaches it
  unless you redo it by hand, and a .blend is hard to review in a diff.
"""

from pathlib import Path

import bpy  # first: importing bpy is what makes bmesh and mathutils available
import bmesh
from mathutils import Matrix

import math #used for food

# Paths from this file, not the current directory, so the script works from anywhere.
# Build them with pathlib rather than gluing strings together, as Blender's gotchas advise:
# https://docs.blender.org/api/current/info_gotchas_file_paths_and_encoding.html
ART = Path(__file__).resolve().parent.parent / "art"
GLB = ART / "dragon_kit.glb"
BLEND = ART / "dragon_kit.blend"

VOXELS = 4  # voxels per cell edge

MATERIALS = []  # every material, in order; a face's material_index points into this list
PALETTE = {}  # voxel character -> index in MATERIALS; filled in by make_materials()
CANDY = {} 
BUG = {}  # bug body/wing materials plus the list of body colors

def reset_scene():
    """Start from an empty file, so nothing from Blender's default scene (cube, camera,
    light) or an earlier run leaks into the kit."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


# --- Materials ------------------------------------------------------------------


def pbr_material(name, color, metallic=0.0, roughness=0.5, emission=None, strength=1.0):
    """A Principled BSDF using only inputs glTF keeps. Returns its index in MATERIALS.
    Emission above about 1 blooms in the game, because the stage has glow switched on."""
    material = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0):  # 4.x starts without nodes; 5.x always has them and deprecates use_nodes
        material.use_nodes = True
    # Find the node by type, not by its name, which a non-English Blender may translate:
    # https://terminalskills.io/skills/blender-scripting (section 9, Assign materials)
    bsdf = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:  # glTF keeps a color up to 1 plus a strength (KHR_materials_emissive_strength)
        bsdf.inputs["Emission Color"].default_value = srgb(emission)
        bsdf.inputs["Emission Strength"].default_value = strength
    material.diffuse_color = srgb(color)  # the viewport's solid color, for the GUI
    MATERIALS.append(material)
    return len(MATERIALS) - 1


def srgb(hex_code):
    """A hex color as Blender wants it: linear RGBA."""
    channels = [int(hex_code.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels) + (1.0,)


def make_materials():
    """One material per voxel character or bug part. Runs after reset_scene().

    The dragon body is a line of little bugs: a big white bug leads wearing two black
    eyes, colored bugs follow, and a tiny bug brings up the rear. Each body bug's
    wings use a tinted, softly glowing version of its own color, which is also the
    material property we check on the way into Godot. The glTF 2.0 manual lists
    Emissive among the core channels it exports, and says "If any component of
    emissiveFactor is > 1.0, KHR_materials_emissive_strength extension will be used"
    (Exported Materials -> Emissive). Our wing colors top out at 1.0 and the strength
    of 1.8 pushes them above 1, so the exporter writes both the emissive factor and
    the strength extension. deno task kit then shows the wings glow against the stage.
    https://docs.blender.org/manual/en/5.2/addons/import_export/scene_gltf2.html
    """
    PALETTE.update({
        "s": pbr_material("Cream", "#fff4f6", roughness=0.4),
        "f": pbr_material("Floor", "#b9e6cf", roughness=0.95),
        "k": pbr_material("Sprinkle", "#f2b8ce", roughness=0.9),
        "w": pbr_material("Wafer", "#ef8fa8", roughness=0.85),
        "W": pbr_material("Frosting", "#fde9ef", roughness=0.7),
    })
    BUG.update({
        "white": pbr_material("Bug White", "#fffafd", roughness=0.45),
        "eye": pbr_material("Bug Eye", "#0b0b12", roughness=0.2),
        "colors": [
            pbr_material("Bug Mint", "#4fca92", roughness=0.55),
            pbr_material("Bug Lavender", "#8f6fe0", roughness=0.55),
            pbr_material("Bug Pink", "#ff6f9f", roughness=0.55),
            pbr_material("Bug Peach", "#ffab4f", roughness=0.55),
            pbr_material("Bug Sky", "#5aa9ef", roughness=0.55),
        ],
        "wings": [
            pbr_material("Bug Mint Wing", "#a9f3cf", emission="#4ff0a8", strength=1.8),
            pbr_material("Bug Lavender Wing", "#cbb6ff", emission="#b79cff", strength=1.8),
            pbr_material("Bug Pink Wing", "#ffc0d4", emission="#ff9cbb", strength=1.8),
            pbr_material("Bug Peach Wing", "#ffe0ad", emission="#ffc77a", strength=1.8),
            pbr_material("Bug Sky Wing", "#b6dcff", emission="#8cc6ff", strength=1.8),
        ],
    })
    CANDY.update({ #candy color values
        "stick": pbr_material("Stick", "#f6ecd9", roughness=0.8),
        "candy": pbr_material("Candy", "#ff5d8f", roughness=0.25, emission="#ff5d8f", strength=0.8),
        "swirl": pbr_material("Swirl", "#fff5f8", roughness=0.25, emission="#fff5f8", strength=0.5),
    })


# --- Builders: each adds one piece's geometry to a bmesh ------------------------------
# bmesh builds meshes from data alone, with no edit mode or selection involved; Blender
# calls it the best way to create and edit faces:
# https://docs.blender.org/api/current/info_gotchas_meshes.html


def voxels(bm, layers, below_ground=0):
    """Add one cube per palette character. Each layer is a top-down view of the cell,
    from the ground up: the top row is the front (+Y), the bottom row is the back."""
    for z, layer in enumerate(layers):
        for row, line in enumerate(layer.split()):
            for column, char in enumerate(line):
                if char not in PALETTE:
                    continue
                center = (
                    (column + 0.5) / VOXELS - 0.5,
                    0.5 - (row + 0.5) / VOXELS,
                    (z - below_ground + 0.5) / VOXELS,
                )
                cube = bmesh.ops.create_cube(bm, size=1 / VOXELS, matrix=Matrix.Translation(center))
                for face in {f for v in cube["verts"] for f in v.link_faces}:
                    face.material_index = PALETTE[char]

# Bug buildeer, makes spheres for the body, and uses cylinders for the wings
def sphere(bm, material, radius, center):
    ret = bmesh.ops.create_uvsphere(
        bm,
        u_segments=16,
        v_segments=10,
        radius=radius,
        matrix=Matrix.Translation(center),
    )
    for face in {f for v in ret["verts"] for f in v.link_faces}:
        face.material_index = material


def bug(bm, material, wing_material, radius, x, y, wing_depth):
    center = (x, y, radius + 0.01)  
    sphere(bm, material, radius, center)
    for side in (-1, 1):  
        cylinder(
            bm,
            wing_material,
            radius=radius * 0.30,
            depth=wing_depth,
           
            center=(
                x + side * radius * 0.85,
                y - radius * 0.55 - wing_depth / 2,
                center[2] + radius * 0.45,
            ),
            segments=10,
            axis="Y",
        )


def build_head(bm):
    center = (0.0, -0.20, 0.34)
    sphere(bm, BUG["white"], 0.33, center)
    for side in (-1, 1):
        cylinder(
            bm,
            BUG["eye"],
            radius=0.09,
            depth=0.14,
            center=(side * 0.125, 0.12, center[2] + 0.06),
            segments=12,
            axis="Y",
        )


def build_straight(bm):
    colors, wings = BUG["colors"], BUG["wings"]
    for i, y in enumerate((-0.33, 0.0, 0.33)):
        bug(bm, colors[i], wings[i], radius=0.30, x=0.0, y=y, wing_depth=0.0)


def build_turn(bm):
    colors, wings = BUG["colors"], BUG["wings"]
    for i, (x, y) in enumerate(((0.0, -0.33), (0.14, -0.12), (0.37, 0.0))):
        j = (i + 2) % len(colors)
        bug(bm, colors[j], wings[j], radius=0.30, x=x, y=y, wing_depth=0.0)


def build_tail(bm):
    bug(bm, BUG["colors"][4], BUG["wings"][4], radius=0.30, x=0.0, y=0.40, wing_depth=0.0)


def build_floor(bm):
    voxels(bm, ["""
        fkfk
        kfWf
        fsfk
        kfkf
        """], below_ground=1)


def build_wall(bm):
    voxels(bm, ["""
        wwww
        wwww
        wwww
        wwww
        """, """
        wwww
        wWww
        wwWw
        wwww
        """, """
        WWWW
        WWWW
        WWWW
        WWWW
        """])


def cylinder(bm, material, radius, depth, center, segments=16, axis="Z"): #Creates a cylinder shape used for the lolipop candy and stick
    rotation = Matrix.Rotation(math.pi / 2, 4, "X") if axis == "Y" else Matrix.Identity(4)
    bar = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
        matrix=Matrix.Translation(center) @ rotation,
    )
    for face in {f for v in bar["verts"] for f in v.link_faces}:
        face.material_index = material


def build_lollipop(bm): #Creates the lolipop using the cylinder function making a stick, candy, and swirl
    tip = (0, 0, 0.66)
    cylinder(bm, CANDY["stick"], radius=0.045, depth=0.66, center=(0, 0, 0.33), segments=12)
    cylinder(bm, CANDY["candy"], radius=0.30, depth=0.12, center=tip, segments=24, axis="Y")
    cylinder(bm, CANDY["swirl"], radius=0.11, depth=0.16, center=tip, segments=16, axis="Y")


PIECES = {  # the dragon kit; the game finds each mesh by these names
    "head": build_head,
    "straight": build_straight,
    "turn": build_turn,
    "tail": build_tail,
}
TILES = {  # one entry per kind in core/board.gd's TILES; a new kind is one builder and one line
    "floor": build_floor,
    "wall": build_wall,
}
PROPS = {  # things that sit on the board without being a tile kind
    "lollipop": build_lollipop,
}


# --- Objects and layout ---------------------------------------------------------


def make_object(scene, name, build, location=(0, 0, 0)):
    """Run a builder on a fresh bmesh and turn the result into a mesh object called name.
    The game uses only the mesh; location just spreads the kit out for model viewers."""
    bm = bmesh.new()
    build(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    # Keep only the materials this object uses, renumbering faces to match.
    used = sorted({p.material_index for p in mesh.polygons})
    mesh.polygons.foreach_set("material_index", [used.index(p.material_index) for p in mesh.polygons])
    for index in used:
        mesh.materials.append(MATERIALS[index])
    # bpy.data creates the object directly; bpy.ops.mesh.primitive_*_add would depend on
    # the active object and selection, which an operator reads from the context:
    # https://docs.blender.org/api/current/info_gotchas_operators.html
    obj = bpy.data.objects.new(name, mesh)
    # Blender quietly changes a name that is too long or already taken, and the game
    # finds pieces by name, so fail loudly instead:
    # https://docs.blender.org/api/current/info_gotchas_internal_data_and_python_objects.html
    if obj.name != name:
        raise ValueError(f"Blender renamed {name!r} to {obj.name!r}; pick a shorter, unique name")
    obj.location = location
    scene.collection.objects.link(obj)


def lay_out_kit(scene):
    """One row per registry, so a GLB viewer shows a tidy catalog instead of every piece
    stacked on the origin. Each mesh is still modeled around its own cell's center."""
    spacing = 1.5
    for row, registry in enumerate([PIECES, TILES, PROPS]):
        for column, (name, build) in enumerate(registry.items()):
            make_object(scene, name, build, location=(column * spacing, -row * spacing, 0))


# --- Export ---------------------------------------------------------------------


def export():
    """Write the .glb the game loads, then the .blend for the Blender app.
    glTF export has no data API, only an operator, so every option that could depend
    on what is selected or active is spelled out. These match the steps in the docstring.
    Enum values such as 'GLB' get single quotes, Blender's own style:
    https://docs.blender.org/api/current/info_best_practice.html"""
    bpy.ops.export_scene.gltf(
        filepath=str(GLB),
        export_format='GLB',
        use_selection=False,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
    )
    # No art/dragon_kit.blend1 backup: the script is the backup, and the next run rewrites this.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))


def main():
    reset_scene()
    make_materials()
    lay_out_kit(bpy.context.scene)
    export()
    print(f"Built {GLB.name} and {BLEND.name} with Blender {bpy.app.version_string}")


# Run only as a script, not when another file imports this one for its builders:
# https://docs.python.org/3/library/__main__.html
if __name__ == "__main__":
    main()
