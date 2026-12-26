"""Run with blender --background --factory-startup --python-exit-code 1 --python tests/test_keyword_selection.py."""
import importlib.util
from pathlib import Path
import sys

import bpy

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "ShapeKeyWrap", root / "__init__.py", submodule_search_locations=[str(root)]
)
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)
addon.register()


def make_object(names):
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.active_object
    for i, name in enumerate(names):
        key = obj.shape_key_add(name=name)
        if i:
            key.value = 0.1 * i
            key.data[0].co.x += i
    bpy.ops.shape_key_wrap.refresh_list(action="UNCHECK_ALL")
    return obj


def snapshot(obj):
    return [
        (key.name, key.value, tuple(tuple(point.co) for point in key.data))
        for key in obj.data.shape_keys.key_blocks
    ]


other = make_object(["Basis", "EyeBlink_other"])
other_list = other.data.skw_sk_list
other_list.shape_keys_to_process["EyeBlink_other"].checked = True
obj = make_object(["Basis", "EyeBlink_L", "eyeblink_R", "MouthSmile", "Brow"])
other.select_set(True)
obj.active_shape_key_index = 2
props = obj.data.skw_sk_list
props.shape_keys_to_process["MouthSmile"].checked = True
props.shape_key_index = 3
before = snapshot(obj), snapshot(other)
selection = set(bpy.context.selected_objects)
bpy.context.scene.skw_prop.use_shape_key_list = True

props.name_filter = "  bLiNk "
assert bpy.ops.shape_key_wrap.refresh_list(action="CHECK_MATCHING") == {"FINISHED"}
assert props.get_enabled_list() == ["EyeBlink_L", "eyeblink_R", "MouthSmile"]

# Uncheck only the matches, retaining an existing unrelated selection.
assert bpy.ops.shape_key_wrap.refresh_list(action="UNCHECK_MATCHING") == {"FINISHED"}
assert props.get_enabled_list() == ["MouthSmile"]

# Both actions safely do nothing when matching no names, or on clearing text.
for name in ("missing", "", "  "):
    props.name_filter = name
    for action in ("CHECK_MATCHING", "UNCHECK_MATCHING"):
        assert bpy.ops.shape_key_wrap.refresh_list(action=action) == {"CANCELLED"}
        assert props.get_enabled_list() == ["MouthSmile"]

# Existing list actions still affect the full checklist, regardless of filter.
props.name_filter = "Brow"
assert bpy.ops.shape_key_wrap.refresh_list(action="CHECK_ALL") == {"FINISHED"}
assert props.get_enabled_list() == ["EyeBlink_L", "eyeblink_R", "MouthSmile", "Brow"]
assert bpy.ops.shape_key_wrap.refresh_list(action="UNCHECK_ALL") == {"FINISHED"}
assert props.get_enabled_list() == []
assert bpy.ops.shape_key_wrap.refresh_list(action="CHECK_MATCHING") == {"FINISHED"}
assert props.get_enabled_list() == ["Brow"]
assert bpy.ops.shape_key_wrap.refresh_list(action="REFRESH") == {"FINISHED"}
assert props.get_enabled_list() == ["Brow"]
assert bpy.ops.shape_key_wrap.refresh_list(action="INVERT") == {"FINISHED"}
assert props.get_enabled_list() == ["EyeBlink_L", "eyeblink_R", "MouthSmile"]
assert bpy.ops.shape_key_wrap.refresh_list(action="INVERT") == {"FINISHED"}
assert props.get_enabled_list() == ["Brow"]

# The batch actions must leave the original object selection and active object alone.
assert bpy.context.view_layer.objects.active == obj
assert set(bpy.context.selected_objects) == selection
assert obj.active_shape_key_index == 2
assert props.shape_key_index == 3

# A mesh with no shape keys has an empty checklist and no matching result.
bpy.ops.mesh.primitive_cube_add()
empty = bpy.context.active_object
empty.data.skw_sk_list.name_filter = "blink"
assert bpy.ops.shape_key_wrap.refresh_list(action="CHECK_MATCHING") == {"CANCELLED"}
assert empty.data.shape_keys is None
bpy.data.objects.remove(empty, do_unlink=True)
bpy.context.view_layer.objects.active = obj
for candidate in selection:
    candidate.select_set(True)
assert snapshot(obj) == before[0]
assert snapshot(other) == before[1]
assert list(other_list.get_enabled_list()) == ["EyeBlink_other"]
assert obj.active_shape_key_index == 2
assert props.shape_key_index == 3
assert bpy.context.view_layer.objects.active == obj
assert set(bpy.context.selected_objects) == selection
assert bpy.context.scene.skw_prop.use_shape_key_list
print("PASS: case-insensitive substring, check/uncheck, preserve unmatched flags, blank/no match, empty mesh, existing actions and unmodified shape-key geometry/values.")
