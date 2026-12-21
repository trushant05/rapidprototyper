# Worked Examples

## Example 1: Closed-Loop DFM Auto-Repair (`v1 FAIL → v2 5/5 PASS`)

Generate the flagship **3×SFP + 3×SC Datacenter Optics Taskboard** with an intentional defect (`wall_mm = 0.9 mm`, `clearance_mm = 0.05 mm`), inspect the STL failure, and watch `auto-repair` converge to `5/5 PASS` in ~210 ms:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
```
:::

::::

Captured compact JSON output (~320 tokens):

```json
{
  "project": "rapidprototyper",
  "command": "auto-repair",
  "mode": "sim",
  "status": "ok",
  "summary": "Closed-loop DFM auto-repair on datacenter_taskboard: v1 (4/5) -> v2 (5/5) with 2 fixes.",
  "metrics": {
    "part": "datacenter_taskboard",
    "v1_score": "4/5",
    "v2_score": "5/5",
    "repairs_applied": [
      {
        "parameter": "wall_mm",
        "before": 0.9,
        "after": 2.4,
        "reason": "Raise wall thickness above 1.6 mm (4+ perimeters) to prevent delamination."
      },
      {
        "parameter": "clearance_mm",
        "before": 0.05,
        "after": 0.3,
        "reason": "Set FDM mating clearance to 0.30 mm for reliable hand/robot SFP & SC insertion."
      }
    ],
    "v1_stl": "outputs/datacenter_taskboard_v1.stl",
    "v2_stl": "outputs/datacenter_taskboard_v2_repaired.stl",
    "v2_svg": "outputs/datacenter_taskboard_v2_repaired_blueprint.svg",
    "cloud_credits_used": 0
  }
}
```

## Example 2: Conversational Voice / Text Parametric Rebuild

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run rapidproto converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs" --out-dir outputs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run rapidproto converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs" --out-dir outputs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run rapidproto converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs" --out-dir outputs
```
:::

::::

## Example 3: Thermal-Drift Fault Watch & Autonomous Pause

Simulate a `+16.4 °C` hotend thermal runaway (`236.4 °C` vs `220.0 °C` target) during a Bambu Lab P2S run and inspect the generated `outputs/qa_report.md`:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run rapidproto slice outputs/datacenter_taskboard_v2_repaired.stl --out-dir outputs
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode sim --out-dir outputs
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
cat outputs/qa_report.md
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run rapidproto slice outputs/datacenter_taskboard_v2_repaired.stl --out-dir outputs
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode sim --out-dir outputs
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
cat outputs/qa_report.md
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run rapidproto slice outputs\datacenter_taskboard_v2_repaired.stl --out-dir outputs
pixi run rapidproto dispatch outputs\datacenter_taskboard_v2_repaired.gcode.3mf --mode sim --out-dir outputs
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
Get-Content outputs\qa_report.md
```
:::

::::

## Example 4: Executing a Custom LLM-Authored Parametric CAD Script

Write any parametric Python script defining `build(params) -> GridSolid | Mesh` and compile + DFM-verify it in one call:

```python
# outputs/custom_enclosure.py
def build(params):
    wall = float(params.get("wall_mm", 2.6))
    solid = GridSolid("sensor_enclosure")
    solid.add_box(0, 80, 0, 50, 0, 24)
    solid.cut_box(wall, 80 - wall, wall, 50 - wall, wall, 24)
    solid.cut_hole_z(6, 6, 3.4, 0, wall)
    solid.cut_hole_z(74, 44, 3.4, 0, wall)
    return solid
```

```bash
pixi run rapidproto build outputs/custom_enclosure.py --params '{"wall_mm": 2.6}' --out-dir outputs
```
