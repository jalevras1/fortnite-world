"""Offline placement smoke test; actual application must run inside UEFN.
No network requests, downloads, provisioning, or credentials.
Default mode prints the plan. The editor operation is explicit and checks its level.
"""
import argparse
import json
import math

ASSET = "/Engine/BasicShapes/Cube"
PREFIX = "FW_SMOKE_V1_"

def plan():
    # Neutral, temporary 3x4 grid for a future editor connectivity test.
    # Centimeters; not a final island design or a verified publishable asset.
    return [{"label": f"{PREFIX}{row:02d}_{col:02d}",
             "asset": ASSET, "location_cm": [col * 300, row * 300, 150]}
            for row in range(3) for col in range(4)]

def validate(rows):
    labels = set()
    positions = set()
    for item in rows:
        label, location = item["label"], tuple(item["location_cm"])
        if not label.startswith(PREFIX) or label in labels:
            raise ValueError("Invalid or duplicate label")
        if len(location) != 3 or not all(math.isfinite(v) for v in location):
            raise ValueError("Invalid coordinates")
        if location in positions:
            raise ValueError("Duplicate position")
        if item["asset"] != ASSET:
            raise ValueError("Unexpected test asset")
        labels.add(label)
        positions.add(location)
    if len(rows) != 12:
        raise ValueError("Unexpected test layout size")

def apply_in_editor(expected_level, unreal_module=None):
    """Call only on a dedicated empty test level after making a checkpoint.
    Does not save, publish, upload, delete or modify existing actors.
    Reruns skip matching labels; mismatched existing positions fail closed.
    """
    if unreal_module is None:
        import unreal as unreal_module
    u = unreal_module
    rows = plan()
    validate(rows)
    level = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if level is None or level.get_path_name() != expected_level:
        raise RuntimeError("Editor level does not match explicitly approved test level")
    mesh = u.EditorAssetLibrary.load_asset(ASSET)
    if mesh is None:
        raise RuntimeError("Test asset unavailable in this editor")
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    existing = {}
    for actor in actors.get_all_level_actors():
        label = actor.get_actor_label()
        if label.startswith(PREFIX):
            if label in existing:
                raise RuntimeError("Duplicate smoke-test labels; inspect level before retry")
            existing[label] = actor
    pending = []
    for row in rows:
        old = existing.get(row["label"])
        if old is None:
            pending.append(row)
        else:
            v = old.get_actor_location()
            if any(abs(a-b) > 1 for a,b in zip((v.x,v.y,v.z),row["location_cm"])):
                raise RuntimeError("Existing test actor has different position; refusing to modify")
    created = []
    with u.ScopedEditorTransaction("Fortnite World connectivity smoke test"):
        for row in pending:
            actor = actors.spawn_actor_from_object(mesh, u.Vector(*row["location_cm"]))
            if actor is None:
                raise RuntimeError("Spawn failed; inspect transaction and level before retry")
            actor.set_actor_label(row["label"])
            created.append(row["label"])
    return {"created": created, "skipped": len(rows)-len(pending),
            "saved": False, "published": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    rows = plan()
    validate(rows)
    if args.self_test:
        assert plan() == rows
        try:
            validate(rows + [rows[0]])
        except ValueError:
            pass
        else:
            raise AssertionError("Duplicate check failed")
        print("Offline plan checks passed; live UEFN not tested.")
    else:
        print(json.dumps({"status":"offline_plan_only", "objects":rows}, indent=2))
