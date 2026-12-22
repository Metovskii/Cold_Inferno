"""
Cold Inferno v0.11 - sprite materials that ignore most of the auto exposure.

Sprites are unlit, so in a dark map the eye adaptation used to push them to white. These materials undo most of it:
the painted colours stay readable in every map.

  UnrealEditor-Cmd.exe Doomlike.uproject -run=pythonscript -script="<project>/Scripts/Unreal/cold_inferno_look.py"

  M_CI_Sprite      billboards (effects, pickups, decor): parameter "Tex"
  M_CI_Enemy       enemy flipbooks, masked: Paper2D parameter "SpriteTexture" x vertex colour
  M_CI_EnemyGhost  the same, translucent (Golge, Rahibe)
"""
import unreal

ROOT = "/Game/ColdInferno/Materials"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
MP = unreal.MaterialProperty
KEEP = 0.8      # how much of the exposure is undone (1 = the sprite never changes with the light of the map)


def build(name, param, blend, vertex_colour):
    path = f"{ROOT}/{name}"
    mat = EAL.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", blend)
    mat.set_editor_property("two_sided", True)
    tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0)
    tex.set_editor_property("parameter_name", param)
    tex.set_editor_property("texture", EAL.load_asset("/Game/ColdInferno/Textures/Pickups/T_Pickup_Health"))
    colour, colour_pin, alpha, alpha_pin = tex, "RGB", tex, "A"
    if vertex_colour:
        vc = MEL.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -900, 300)
        colour = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -600, 0)
        MEL.connect_material_expressions(tex, "RGB", colour, "A")
        MEL.connect_material_expressions(vc, "", colour, "B")
        alpha = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -600, 300)
        MEL.connect_material_expressions(tex, "A", alpha, "A")
        MEL.connect_material_expressions(vc, "A", alpha, "B")
        colour_pin = alpha_pin = ""
    eye = MEL.create_material_expression(mat, unreal.MaterialExpressionEyeAdaptationInverse, -250, 0)
    keep = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -450, 150)
    keep.set_editor_property("r", KEEP)
    names = [str(n) for n in MEL.get_material_expression_input_names(eye)]
    ok = MEL.connect_material_expressions(colour, colour_pin, eye, names[0]) and MEL.connect_material_expressions(keep, "", eye, names[1])
    MEL.connect_material_property(eye, "", MP.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(alpha, alpha_pin, MP.MP_OPACITY if blend == unreal.BlendMode.BLEND_TRANSLUCENT else MP.MP_OPACITY_MASK)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, False)
    if not ok:
        raise RuntimeError(f"{name}: material not connected, inputs {names}")
    unreal.log_warning(f"[ColdInferno] {name}: inputs {names} connected")


build("M_CI_Sprite", "Tex", unreal.BlendMode.BLEND_MASKED, False)
build("M_CI_Enemy", "SpriteTexture", unreal.BlendMode.BLEND_MASKED, True)
build("M_CI_EnemyGhost", "SpriteTexture", unreal.BlendMode.BLEND_TRANSLUCENT, True)
