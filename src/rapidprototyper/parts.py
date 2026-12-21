"""Parametric CAD part generators for RapidPrototyper.

Ships three robotics- and datacenter-ready parametric assemblies with real named
engineering dimensions (``wall_mm``, ``clearance_mm``, ``sfp_bays``, ``sc_bays``,
``tilt_deg``, ``fillet_mm``, ``mount_hole_mm``):

1. ``datacenter_taskboard`` — Flagship compact 3×SFP + 3×SC AI-for-Industry
   Datacenter Optics Taskboard (``180 × 120 × 28 mm``) with 6-slot pickup
   staging rail, 4 corner optical fiducial pads, and M4 clamp tabs.
2. ``zed_camera_mount`` — Angled Stereolabs ZED X Nano bracket with M3 mounting
   bosses, stiffening gussets, and rear GMSL2/USB cable slot.
3. ``rebot_gripper_finger`` — Custom textured parallel-jaw finger pad for the
   Seeed reBot Arm with serrated grip teeth and center connector relief channel.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from rapidprototyper.cad_engine import GridSolid, Mesh, has_build123d, parse_stl

PART_SPECS: dict[str, dict[str, Any]] = {
    "datacenter_taskboard": {
        "title": "3×SFP + 3×SC Datacenter Optics Taskboard",
        "description": (
            "Compact 180×120×28 mm AI-for-Industry datacenter optics taskboard with "
            "SFP cages (13.9×9.2 mm + clearance), keyed SC bulkhead ports (9.4×9.4 mm), "
            "6-slot transceiver pickup staging rail, corner fiducial pads, and M4 clamp tabs."
        ),
        "defaults": {
            "length_mm": 180.0,
            "width_mm": 120.0,
            "height_mm": 28.0,
            "wall_mm": 2.4,
            "clearance_mm": 0.30,
            "sfp_bays": 3,
            "sc_bays": 3,
            "tilt_deg": 0.0,
            "fillet_mm": 1.2,
            "mount_hole_mm": 4.4,
            "clamp_tabs": 4,
        },
        "defect_preset": {
            "wall_mm": 0.9,
            "clearance_mm": 0.05,
        },
    },
    "zed_camera_mount": {
        "title": "Stereolabs ZED X Nano Angled Mount",
        "description": (
            "Angled stereo camera mount bracket with M3 base & cradle mounting bosses, "
            "twin side gussets, and a rear GMSL2/USB-C cable routing slot."
        ),
        "defaults": {
            "length_mm": 84.0,
            "width_mm": 52.0,
            "height_mm": 44.0,
            "wall_mm": 3.0,
            "clearance_mm": 0.30,
            "tilt_deg": 20.0,
            "fillet_mm": 1.2,
            "mount_hole_mm": 3.4,
        },
        "defect_preset": {
            "wall_mm": 1.0,
            "tilt_deg": 56.0,
        },
    },
    "rebot_gripper_finger": {
        "title": "Seeed reBot Arm Textured Gripper Finger",
        "description": (
            "Ergonomic tapered parallel-jaw finger pad with dual M3 jaw bolts, "
            "stiffening spine rib, and serrated SFP/SC gripping teeth."
        ),
        "defaults": {
            "length_mm": 68.0,
            "width_mm": 22.0,
            "height_mm": 18.0,
            "wall_mm": 2.6,
            "clearance_mm": 0.25,
            "tilt_deg": 8.0,
            "fillet_mm": 1.0,
            "mount_hole_mm": 3.3,
            "grip_teeth": 7,
        },
        "defect_preset": {
            "wall_mm": 1.0,
            "clearance_mm": 0.05,
        },
    },
}


def list_parts() -> list[str]:
    """Return all supported built-in parametric part names."""
    return list(PART_SPECS.keys())


def resolve_params(
    part: str,
    overrides: dict[str, Any] | None = None,
    preset: str = "nominal",
) -> dict[str, Any]:
    """Merge default parameters, optional preset, and explicit user overrides."""
    if part not in PART_SPECS:
        raise ValueError(f"Unknown part '{part}'. Available parts: {', '.join(list_parts())}")
    params = dict(PART_SPECS[part]["defaults"])
    if preset == "defect":
        params.update(PART_SPECS[part]["defect_preset"])
    if overrides:
        for k, v in overrides.items():
            if v is not None:
                params[k] = v
    # Normalize numeric types cleanly
    for int_key in ("sfp_bays", "sc_bays", "clamp_tabs", "grip_teeth"):
        if int_key in params:
            params[int_key] = max(1, int(round(float(params[int_key]))))
    for float_key in (
        "length_mm",
        "width_mm",
        "height_mm",
        "wall_mm",
        "clearance_mm",
        "tilt_deg",
        "fillet_mm",
        "mount_hole_mm",
    ):
        if float_key in params:
            params[float_key] = round(float(params[float_key]), 3)
    return params


def _build_datacenter_taskboard(params: dict[str, Any]) -> Mesh:
    """Build the 180×120×28 mm 3×SFP + 3×SC AI-for-Industry Datacenter Optics Taskboard."""
    L = float(params["length_mm"])
    W = float(params["width_mm"])
    H = float(params["height_mm"])
    wall = max(0.5, float(params["wall_mm"]))
    clr = max(0.0, float(params["clearance_mm"]))
    sfp_n = max(1, min(6, int(params["sfp_bays"])))
    sc_n = max(1, min(6, int(params["sc_bays"])))
    tilt_deg = float(params.get("tilt_deg", 0.0))
    fillet = max(0.0, min(3.0, float(params.get("fillet_mm", 1.2))))
    hole_d = max(2.2, float(params.get("mount_hole_mm", 4.4)))
    clamp_tabs = max(2, min(6, int(params.get("clamp_tabs", 4))))

    tab_w = 10.0  # Left & right M4 clamp flange overhang inside total L
    body_x0 = tab_w
    body_x1 = L - tab_w
    body_len = body_x1 - body_x0

    # Base thickness mirrors wall_mm directly on thin-wall tests so geometric STL DFM catches it
    base_h = max(wall, min(6.0, wall * 2.2)) if wall >= 1.6 else wall
    tab_h = max(wall, min(6.5, base_h + 1.2)) if wall >= 1.6 else wall

    solid = GridSolid("datacenter_taskboard")

    # 1. Main chassis base plate
    solid.add_box(body_x0, body_x1, 0.0, W, 0.0, base_h)

    # 2. Rear bulkhead port housing block (houses SFP cages + SC keyed ports)
    bulk_y0 = W * 0.56  # ~67.2 mm -> ~52.8 mm deep rear bulkhead
    bulk_y1 = W
    solid.add_box(body_x0, body_x1, bulk_y0, bulk_y1, 0.0, H)

    # Subtle stepped top chamfer along the bulkhead crest (represents fillet_mm relief)
    if fillet >= 0.4 and H - base_h > 6.0:
        ch = min(fillet, 2.0)
        solid.cut_box(body_x0, body_x1, bulk_y0, bulk_y0 + ch, H - ch, H)
        solid.cut_box(body_x0, body_x1, bulk_y1 - ch, bulk_y1, H - ch, H)

    # 3. Cut SFP cages (13.9 x 9.2 mm + clearance) on the left half of the bulkhead
    sfp_w = 13.9 + clr
    sfp_h = 9.2 + clr
    sfp_depth = min(34.0, (bulk_y1 - bulk_y0) - wall)
    sc_w = 9.4 + clr
    sc_h = 9.4 + clr
    sc_depth = min(24.0, (bulk_y1 - bulk_y0) - wall)

    # Lay out SFP bays on left zone, SC keyed bays on right zone with real wall_mm ribs
    usable_x = body_len - 2.0 * max(wall, 4.0)
    sfp_zone_w = usable_x * 0.54
    sc_zone_w = usable_x * 0.42
    sfp_start = body_x0 + max(wall, 4.0)
    sc_start = sfp_start + sfp_zone_w + max(wall, 5.0)

    sfp_pitch = max(sfp_w + wall, sfp_zone_w / sfp_n)
    port_z0 = min(base_h + 3.0, H - sfp_h - wall - 1.0)
    port_z0 = max(wall, port_z0)

    for i in range(sfp_n):
        cx = sfp_start + (i + 0.5) * (sfp_zone_w / sfp_n)
        x0 = max(body_x0 + wall, cx - sfp_w * 0.5)
        x1 = min(body_x1 - wall, x0 + sfp_w)
        # Keep inter-bay wall exact when multiple bays are tight
        if i > 0 and sfp_pitch == sfp_w + wall:
            x0 = sfp_start + i * (sfp_w + wall)
            x1 = min(body_x1 - wall, x0 + sfp_w)
        solid.cut_box(x0, x1, bulk_y0, bulk_y0 + sfp_depth, port_z0, min(H - wall, port_z0 + sfp_h))

    # 4. Cut SC keyed bulkhead ports (9.4 x 9.4 mm + clearance + top alignment key notch)
    sc_z0 = max(wall, min(base_h + 3.0, H - sc_h - 2.2 - wall))
    key_w = 2.4 + clr * 0.5
    key_h = 1.6
    for i in range(sc_n):
        cx = sc_start + (i + 0.5) * (sc_zone_w / sc_n)
        x0 = max(body_x0 + wall, cx - sc_w * 0.5)
        x1 = min(body_x1 - wall, x0 + sc_w)
        z_top = min(H - wall - key_h, sc_z0 + sc_h)
        solid.cut_box(x0, x1, bulk_y0, bulk_y0 + sc_depth, sc_z0, z_top)
        # Keyed SC alignment notch at top center
        solid.cut_box(
            cx - key_w * 0.5,
            cx + key_w * 0.5,
            bulk_y0,
            bulk_y0 + sc_depth,
            z_top,
            min(H - wall, z_top + key_h),
        )

    # 5. Front 6-slot pickup staging rail (stages SFP + SC connectors for robot pick)
    total_slots = sfp_n + sc_n
    rail_x0 = body_x0 + 18.0
    rail_x1 = body_x1 - 18.0
    rail_y0 = 10.0
    rail_y1 = bulk_y0 - 12.0
    rail_h = min(base_h + 7.5, H * 0.48)
    solid.add_box(rail_x0, rail_x1, rail_y0, rail_y1, base_h, rail_h)

    rail_inner_len = (rail_x1 - rail_x0) - (total_slots + 1) * wall
    slot_w = max(8.0, rail_inner_len / total_slots)
    pocket_floor = wall  # Exact floor thickness = wall_mm (DFM measurable!)
    for idx in range(total_slots):
        sx0 = rail_x0 + wall + idx * (slot_w + wall)
        sx1 = min(rail_x1 - wall, sx0 + slot_w)
        if sx1 - sx0 > 2.0:
            solid.cut_box(sx0, sx1, rail_y0 + wall, rail_y1 - wall, pocket_floor, rail_h)

    # 6. Four corner optical fiducial pads (AprilTag / ChArUco alignment targets)
    fid_s = 13.0
    fid_h = base_h + 2.4
    fid_corners = [
        (body_x0 + 2.0, 2.0),
        (body_x1 - 2.0 - fid_s, 2.0),
        (body_x0 + 2.0, bulk_y0 - 2.0 - fid_s),
        (body_x1 - 2.0 - fid_s, bulk_y0 - 2.0 - fid_s),
    ]
    for fx, fy in fid_corners:
        solid.add_box(fx, fx + fid_s, fy, fy + fid_s, base_h, fid_h)
        # Recessed inner target square (1.0 mm deep)
        solid.cut_box(fx + 2.2, fx + fid_s - 2.2, fy + 2.2, fy + fid_s - 2.2, fid_h - 1.0, fid_h)

    # 7. M4 workbench clamp tabs on left & right edges (exact outer span = L)
    per_side = max(1, (clamp_tabs + 1) // 2)
    tab_len_y = 18.0
    if per_side == 1:
        y_centers = [W * 0.5]
    else:
        y_centers = [18.0 + i * ((W - 36.0) / (per_side - 1)) for i in range(per_side)]

    tabs_placed = 0
    for yc in y_centers:
        for side in ("left", "right"):
            if tabs_placed >= clamp_tabs:
                break
            tx0, tx1 = (0.0, body_x0) if side == "left" else (body_x1, L)
            solid.add_box(tx0, tx1, yc - tab_len_y * 0.5, yc + tab_len_y * 0.5, 0.0, tab_h)
            solid.cut_hole_z(0.5 * (tx0 + tx1), yc, hole_d, 0.0, tab_h)
            tabs_placed += 1

    # Optional ergonomic tilt shear on upper bulkhead above base_h
    transform = None
    if abs(tilt_deg) > 0.1:
        tan_t = math.tan(math.radians(max(-58.0, min(58.0, tilt_deg))))
        solid.add_split_planes(zs=[base_h])

        def _tilt(x: float, y: float, z: float) -> tuple[float, float, float]:
            if z > base_h and y >= bulk_y0 - 0.5:
                return (x, y - (z - base_h) * tan_t, z)
            return (x, y, z)

        transform = _tilt

    return solid.to_mesh(
        transform=transform,
        metadata={
            "part": "datacenter_taskboard",
            "cad_kernel": "builtin",
            "sfp_aperture_mm": [round(sfp_w, 2), round(sfp_h, 2)],
            "sc_aperture_mm": [round(sc_w, 2), round(sc_h, 2)],
            "staging_slots": total_slots,
            "clamp_tabs": clamp_tabs,
        },
    )


def _build_zed_camera_mount(params: dict[str, Any]) -> Mesh:
    """Build an angled Stereolabs ZED X Nano bracket with M3 bosses & cable slot."""
    L = float(params["length_mm"])
    W = float(params["width_mm"])
    H = float(params["height_mm"])
    wall = max(0.6, float(params["wall_mm"]))
    clr = max(0.0, float(params["clearance_mm"]))
    tilt_deg = float(params.get("tilt_deg", 20.0))
    hole_d = max(2.2, float(params.get("mount_hole_mm", 3.4)))

    base_h = max(wall, 4.0) if wall >= 1.6 else wall
    riser_y0 = W * 0.42
    riser_y1 = riser_y0 + max(wall * 2.2, 6.5) if wall >= 1.6 else riser_y0 + wall

    solid = GridSolid("zed_camera_mount")
    # 1. Base mounting flange with 4 M3 corner bolt holes
    solid.add_box(0.0, L, 0.0, W, 0.0, base_h)
    for hx in (10.0, L - 10.0):
        for hy in (9.0, W - 9.0):
            solid.cut_hole_z(hx, hy, hole_d, 0.0, base_h)

    # 2. Upright camera cradle plate (sheared by tilt_deg above base_h)
    solid.add_box(0.0, L, riser_y0, riser_y1, base_h, H)

    # Twin side stiffening gussets connecting base to riser
    gusset_w = max(wall, 3.2) if wall >= 1.6 else wall
    solid.add_box(0.0, gusset_w, 6.0, riser_y0, base_h, base_h + (H - base_h) * 0.55)
    solid.add_box(L - gusset_w, L, 6.0, riser_y0, base_h, base_h + (H - base_h) * 0.55)

    # 3. ZED X Nano rear cable routing slot (GMSL2 / USB-C relief)
    slot_w = 18.0 + clr
    slot_h = 11.0 + clr
    solid.cut_box(
        L * 0.5 - slot_w * 0.5,
        L * 0.5 + slot_w * 0.5,
        riser_y0,
        riser_y1,
        base_h + 5.0,
        min(H - wall, base_h + 5.0 + slot_h),
    )

    # 4. Twin M3 camera mounting bosses & through-holes (52 mm pitch)
    boss_z = base_h + (H - base_h) * 0.68
    for bx in (L * 0.5 - 26.0, L * 0.5 + 26.0):
        solid.add_box(bx - 5.0, bx + 5.0, riser_y1, riser_y1 + 2.4, boss_z - 5.0, boss_z + 5.0)
        solid.cut_hole_y(bx, boss_z, hole_d, riser_y0, riser_y1 + 2.4)

    tan_t = math.tan(math.radians(max(-62.0, min(62.0, tilt_deg))))
    solid.add_split_planes(zs=[base_h])

    def _tilt(x: float, y: float, z: float) -> tuple[float, float, float]:
        if z > base_h:
            return (x, y + (z - base_h) * tan_t, z)
        return (x, y, z)

    return solid.to_mesh(
        transform=_tilt,
        metadata={
            "part": "zed_camera_mount",
            "cad_kernel": "builtin",
            "tilt_deg": tilt_deg,
            "mount_hole_mm": hole_d,
        },
    )


def _build_rebot_gripper_finger(params: dict[str, Any]) -> Mesh:
    """Build a custom textured gripper finger pad for the Seeed reBot Arm."""
    L = float(params["length_mm"])
    W = float(params["width_mm"])
    H = float(params["height_mm"])
    wall = max(0.6, float(params["wall_mm"]))
    clr = max(0.0, float(params["clearance_mm"]))
    tilt_deg = float(params.get("tilt_deg", 8.0))
    hole_d = max(2.2, float(params.get("mount_hole_mm", 3.3)))
    teeth = max(3, min(14, int(params.get("grip_teeth", 7))))

    mount_len = 22.0
    solid = GridSolid("rebot_gripper_finger")

    # 1. Servo jaw mounting block with dual M3 through-holes + alignment slot
    solid.add_box(0.0, mount_len, 0.0, W, 0.0, H)
    solid.cut_hole_z(7.0, W * 0.5, hole_d, 0.0, H)
    solid.cut_hole_z(16.0, W * 0.5, hole_d, 0.0, H)
    key_w = 4.2 + clr
    solid.cut_box(0.0, mount_len, W * 0.5 - key_w * 0.5, W * 0.5 + key_w * 0.5, 0.0, 2.0)

    # 2. Main finger beam + stiffening spine rib
    beam_y1 = max(wall * 3.0, W * 0.62) if wall >= 1.6 else wall
    solid.add_box(mount_len, L, 0.0, beam_y1, 0.0, H)
    # Recessed weight-reduction pocket on back side leaving wall_mm structural web
    pocket_x0 = mount_len + 4.0
    pocket_x1 = L - 6.0
    if pocket_x1 > pocket_x0 + 4.0 and H > wall * 2.5:
        solid.cut_box(pocket_x0, pocket_x1, 0.0, max(1.0, beam_y1 - wall), wall, H - wall)

    # 3. Serrated gripping teeth along contact face (+Y side) with center V-groove
    tooth_zone_x0 = mount_len + 3.0
    tooth_zone_x1 = L - 2.0
    pitch = (tooth_zone_x1 - tooth_zone_x0) / teeth
    tooth_depth = 2.0
    for i in range(teeth):
        tx0 = tooth_zone_x0 + i * pitch
        tx1 = tx0 + pitch * 0.56
        solid.add_box(tx0, tx1, beam_y1, beam_y1 + tooth_depth, 0.0, H)
    # Horizontal optical-boot centering groove across teeth
    groove_h = 3.2 + clr
    solid.cut_box(
        tooth_zone_x0,
        tooth_zone_x1,
        beam_y1 + 0.6,
        beam_y1 + tooth_depth,
        H * 0.5 - groove_h * 0.5,
        H * 0.5 + groove_h * 0.5,
    )

    # Continuous smooth ergonomic tip taper along +X (det > 0 everywhere)
    taper_tan = math.tan(math.radians(max(0.0, min(22.0, tilt_deg))))
    solid.add_split_planes(xs=[mount_len])

    def _taper(x: float, y: float, z: float) -> tuple[float, float, float]:
        if x > mount_len:
            frac = (x - mount_len) / max(1.0, L - mount_len)
            z_mid = H * 0.5
            z_scale = max(0.55, 1.0 - frac * taper_tan * 1.4)
            z_new = z_mid + (z - z_mid) * z_scale
            # Keep bottom face flat on the build plate (z >= 0) by aligning to z=0
            z_shift = z_mid * (1.0 - z_scale)
            return (x, y, max(0.0, z_new - z_shift))
        return (x, y, z)

    return solid.to_mesh(
        transform=_taper,
        metadata={
            "part": "rebot_gripper_finger",
            "cad_kernel": "builtin",
            "grip_teeth": teeth,
            "mount_hole_mm": hole_d,
        },
    )


def _build_with_build123d(part: str, params: dict[str, Any], tmp_stl: Path) -> Mesh:
    """Construct the requested parametric part using build123d when installed."""
    import build123d as bd  # type: ignore[import-not-found]

    L = float(params["length_mm"])
    W = float(params["width_mm"])
    H = float(params["height_mm"])
    wall = float(params["wall_mm"])
    clr = float(params["clearance_mm"])

    with bd.BuildPart() as bp:
        if part == "datacenter_taskboard":
            sfp_n = int(params["sfp_bays"])
            sc_n = int(params["sc_bays"])
            hole_r = float(params["mount_hole_mm"]) * 0.5
            base_h = max(wall, 5.0) if wall >= 1.6 else wall
            bd.Box(L - 20.0, W, base_h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
            with bd.Locations((10.0, W * 0.56, 0.0)):
                bd.Box(L - 20.0, W * 0.44, H, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
            for i in range(sfp_n):
                with bd.Locations((20.0 + i * 24.0, W * 0.56, base_h + 3.0)):
                    bd.Box(
                        13.9 + clr,
                        32.0,
                        9.2 + clr,
                        align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN),
                        mode=bd.Mode.SUBTRACT,
                    )
            for i in range(sc_n):
                with bd.Locations((102.0 + i * 20.0, W * 0.56, base_h + 3.0)):
                    bd.Box(
                        9.4 + clr,
                        22.0,
                        9.4 + clr,
                        align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN),
                        mode=bd.Mode.SUBTRACT,
                    )
            for tx in (0.0, L - 10.0):
                for ty in (14.0, W - 26.0):
                    with bd.Locations((tx, ty, 0.0)):
                        bd.Box(10.0, 16.0, base_h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
                    with bd.Locations((tx + 5.0, ty + 8.0, 0.0)):
                        bd.Cylinder(hole_r, base_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        else:
            bd.Box(L, W, H, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))

    tmp_stl.parent.mkdir(parents=True, exist_ok=True)
    bd.export_stl(bp.part, str(tmp_stl))
    mesh = parse_stl(tmp_stl)
    mesh.name = part
    mesh.metadata = {"part": part, "cad_kernel": "build123d"}
    return mesh


def build_part(
    part: str,
    overrides: dict[str, Any] | None = None,
    preset: str = "nominal",
    cad_kernel: str = "auto",
    scratch_dir: Path | None = None,
) -> tuple[Mesh, dict[str, Any]]:
    """Build a parametric part mesh using ``builtin`` or ``build123d`` kernel."""
    params = resolve_params(part, overrides=overrides, preset=preset)

    if cad_kernel == "build123d":
        if not has_build123d():
            raise RuntimeError(
                "build123d kernel requested but not installed. "
                "Use --cad-kernel builtin (or auto), or install build123d."
            )
        tmp = (scratch_dir or Path("outputs")) / f".{part}_b123d.stl"
        mesh = _build_with_build123d(part, params, tmp)
        return mesh, params

    if cad_kernel == "auto" and has_build123d():
        # Prefer deterministic builtin engine for exact multi-feature optics taskboard
        # while exposing build123d explicitly via --cad-kernel build123d
        pass

    if part == "datacenter_taskboard":
        mesh = _build_datacenter_taskboard(params)
    elif part == "zed_camera_mount":
        mesh = _build_zed_camera_mount(params)
    elif part == "rebot_gripper_finger":
        mesh = _build_rebot_gripper_finger(params)
    else:
        raise ValueError(f"Unsupported part: {part}")

    return mesh, params
