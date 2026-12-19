# OpenFOAM simulations of the aorta

**Everything in this folder was done with OpenFOAM (v1912), not ANSYS Fluent.** It is separate from the ANSYS files in the rest of the repository, and none of those files were changed.

| Simulation | Status |
|---|---|
| Steady flow | Finished; compared with the ANSYS Fluent report |
| Transient pulsatile flow, idealised heartbeat | First result (preliminary); replaced by the next one |
| **Transient pulsatile flow, published heartbeat** | **Finished**: 3 heartbeats, with TAWSS and OSI |
| Time-step check | Finished: averages change by less than 0.5% with half the time step |
| Geometric uncertainty, expert and AI segmentations | Finished: the AI outline is 7% wider and gives 21% less TAWSS |

**Final report:** [Aortic_CFD_Final_Report_EN.pdf](../documentation/Aortic_CFD_Final_Report_EN.pdf)

**To confirm:** the study model is 1 mm smaller all round than the expert segmentation it comes from ([section 6](#6-geometric-uncertainty-expert-and-ai-segmentations)).

## 1. Steady flow: comparison with ANSYS Fluent

Same 4 mm mesh (428,462 cells) and physical settings as the [Fluent report](../documentation/Aortic_CFD_Mesh_Sensitivity_Report_EN.pdf): laminar flow, density 1060 kg/m³, viscosity 0.0035 Pa·s, 0.2 m/s at the inlet, 0 Pa at the outlet, rigid no-slip wall.

| Quantity | OpenFOAM | Fluent (report) | Difference |
|---|---:|---:|---:|
| Inlet mass flow (kg/s) | 0.204701 | 0.204701 | 0.0% |
| Inlet pressure (Pa) | 400.2 | 397.2 | +0.8% |
| Mean wall shear stress (Pa) | 2.071 | 2.147 | −3.5% |
| Maximum wall shear stress (Pa) | 31.89 | 31.70 | +0.6% |

These values stopped changing (pressure still drifted by about 0.1%), but the residuals levelled off above the strict convergence targets after about 600 iterations. The run was stopped at 3,000 iterations.

![Steady wall shear stress](results_steady/wss_wall.png)

## 2. Pulsatile flow: first result

> **Preliminary.** These are first values, to show that the method works. They should not be used as final or patient-specific results. Use section 3 instead.

| Setting | Value |
|---|---|
| Solver | pimpleFoam, laminar, same mesh, fluid, wall and outlet as the steady case |
| Inlet flow | Idealised: 75 bpm, half-sine systole of 0.3 s, no flow in diastole |
| Flow rate | Mean 5 L/min, peak 349 mL/s |
| Time | 3 heartbeats of 0.8 s, time step 0.0005 s |
| TAWSS, OSI, RRT | Computed over the 3rd heartbeat, 80 samples |

The 2nd and 3rd heartbeats agree within about 1% of the peak values, compared at 8 moments for inlet pressure and mean wall shear stress.

| Region | TAWSS mean (Pa) | OSI mean | Wall area with TAWSS < 0.4 Pa | Wall area with OSI > 0.2 |
|---|---:|---:|---:|---:|
| Whole wall | 1.55 | 0.19 | 6.5% | 40.7% |
| Upper part: ascending aorta, arch, top of descending | 1.33 | 0.19 | 9.8% | 42.1% |
| Middle of descending aorta | 1.83 | 0.20 | 0.0% | 39.7% |
| Lower descending aorta | 2.08 | 0.18 | 0.02% | 36.5% |

The regions are equal thirds of the straight line from inlet to outlet, so the upper part holds most of the wall. In `summary.json` they are called inlet, middle and outlet third.

**Video:** [heartbeat_video.mp4](results_pulsatile/heartbeat_video.mp4) shows the 3rd heartbeat in 5x slow motion, repeated three times.

![TAWSS](results_pulsatile/tawss.png)
![OSI](results_pulsatile/osi.png)
![Flow, pressure and wall shear stress over three heartbeats](results_pulsatile/pulse_history.png)

### Limitations of this first result

- The inlet waveform is idealised. It is not a published or patient-measured profile, and its sudden stop at the end of systole causes a sharp pressure dip of about −2.4 kPa.
- The model has no arch branches, so all the flow leaves through the descending aorta. This overestimates flow and wall shear stress there.
- The flow is assumed laminar, although the outlet Reynolds number reaches about 7,000 at peak flow.
- Walls are rigid and the outlet pressure is fixed at 0 Pa, so pressures are relative to the outlet and are not blood pressures.
- The effect of mesh size on the pulsatile results has not been checked. The time step was checked later, in section 4.

### Next steps

- [x] Rerun with a documented physiological waveform (section 3).
- [x] Check time-step sensitivity (section 4).

## 3. Pulsatile flow: published waveform

**These are the pulsatile results to use.** They replace the first result above.

| Setting | Value |
|---|---|
| Inlet flow | Model of flow into the ascending aorta by Stevens, Lakin and Goetz (2003), healthy adult at rest |
| Heart rate and flow | 75 bpm, mean 5 L/min, peak 500 mL/s, short backflow of 47 mL/s at most |
| Time | 3 heartbeats of 0.8 s, time step 0.0005 s |
| TAWSS, OSI, RRT | Computed over the 3rd heartbeat, 80 samples |

| Region | TAWSS mean (Pa) | OSI mean | Wall area with TAWSS < 0.4 Pa | Wall area with OSI > 0.2 |
|---|---:|---:|---:|---:|
| Whole wall | 1.96 | 0.21 | 0.5% | 48.4% |
| Upper part: ascending aorta, arch, top of descending | 1.71 | 0.21 | 0.8% | 50.0% |
| Middle of descending aorta | 2.33 | 0.21 | 0.0% | 49.8% |
| Lower descending aorta | 2.57 | 0.19 | 0.002% | 42.1% |

Over the heartbeat, the mean wall shear stress peaks at 8.04 Pa, the highest value anywhere is 153 Pa, and the inlet pressure goes from −3,254 to +4,352 Pa relative to the outlet.

**Effect of the waveform.** With the same mean flow, the published waveform gives a 27% higher mean TAWSS and a 9% higher mean OSI than the idealised one. The wall area with TAWSS below 0.4 Pa falls from 6.5% to 0.5%, so the first result should not be used for that. Details are in `results_waveform_comparison/`.

**Video:** [heartbeat_video.mp4](results_published/heartbeat_video.mp4) shows the 3rd heartbeat in 5x slow motion, repeated three times.

![TAWSS, published waveform](results_published/tawss.png)
![OSI, published waveform](results_published/osi.png)
![The two waveforms compared](results_waveform_comparison/comparison.png)

**Waveform source.** S.A. Stevens, W.D. Lakin, W. Goetz, *A differentiable, periodic function for pulsatile cardiac output based on heart rate and stroke volume*, Math. Biosci. 182 (2003) 201–211, [doi:10.1016/S0025-5564(02)00200-6](https://doi.org/10.1016/S0025-5564(02)00200-6). The exponent n = 13 and the peak of 6 times the mean flow follow A. Brault, L. Dumas, D. Lucor, [arXiv:1606.06556](https://arxiv.org/abs/1606.06556), section 2.2.1. The formula was taken from the second paper; check it against the original before citing it.

## 4. Time-step and periodicity check

The published-waveform run was repeated with half the time step.

| Quantity (3rd heartbeat) | 0.0005 s | 0.00025 s | Change |
|---|---:|---:|---:|
| Maximum inlet pressure (Pa) | 4,352 | 4,358 | +0.2% |
| Peak mean wall shear stress (Pa) | 8.036 | 8.030 | −0.1% |
| Maximum wall shear stress (Pa) | 152.9 | 155.5 | +1.7% |
| Mean TAWSS (Pa) | 1.963 | 1.964 | +0.04% |
| Mean OSI | 0.2056 | 0.2063 | +0.3% |
| Wall area with TAWSS < 0.4 Pa | 0.53% | 0.54% | +0.01 points |
| Wall area with OSI > 0.2 | 48.4% | 48.0% | −0.4 points |

- **Averages** do not depend on the time step in practice, so 0.0005 s is small enough for them.
- **Single points on the wall** are less certain. Face by face, TAWSS differs by 3.7% and OSI by 8.2% on average, and 7.2% of the wall changes side of the OSI = 0.2 limit.
- **Periodicity:** the 2nd and 3rd heartbeats agree within 0.7% of the peak (0.9% with half the time step), compared at 16 moments for inlet pressure and mean wall shear stress.

![Time-step check](results_timestep_check/comparison.png)

## 5. Fluent and OpenFOAM together

The Fluent study is steady, so only the steady runs can be compared directly (section 1). Both show high and low wall shear stress in the same places.

![Fluent steady, OpenFOAM steady and OpenFOAM TAWSS](results_fluent_comparison/fluent_vs_openfoam_wss.png)

The steady case (0.2 m/s at the inlet, 11.6 L/min) has more than twice the mean flow of the heartbeat (5 L/min). Similar averages for the steady wall shear stress (2.15 Pa) and TAWSS (1.96 Pa) are therefore not a validation of the pulsatile run.

## 6. Geometric uncertainty: expert and AI segmentations

**Question:** how much do the biomarkers change when the aorta is outlined by an AI tool instead of the expert segmentation? "Expert" means the reference segmentation supplied with the scan, which its authors describe as semi-automatic.

No AI segmentation existed, so one was made from the same CT scan (D1) with [TotalSegmentator](https://github.com/wasserth/TotalSegmentator) 2.18.0, used as it comes, with no training or manual correction. Both segmentations then went through the same steps: same smoothing, same inlet and outlet planes, same mesh settings (520,518 cells for the expert, 558,458 for the AI) and the same published heartbeat as section 3.

![Both segmentations on the CT scan](results_geometry/ct_overlay.png)

### Difference in shape

| AI compared with expert | Value |
|---|---:|
| Overlap (Dice, 1 = identical) | 0.92 |
| Mean distance between the walls | 0.86 mm |
| 95% Hausdorff distance | 1.72 mm |
| Largest distance (Hausdorff) | 3.17 mm |
| Mean diameter | +7.0% |
| Volume | 203 instead of 182 cm³ |

The AI outline is about 0.8 mm further out all round, about one pixel of the scan (0.71 mm).

![Diameter along the aorta](results_geometry/diameters.png)

### Difference in the biomarkers

| Whole wall, 3rd heartbeat | Expert | AI | AI compared with expert |
|---|---:|---:|---:|
| Mean TAWSS (Pa) | 1.66 | 1.31 | −21% |
| Mean OSI | 0.213 | 0.228 | +7% |
| Wall area with TAWSS < 0.4 Pa | 2.2% | 3.9% | +1.8 points |
| Wall area with OSI > 0.2 | 53.3% | 58.1% | +4.7 points |
| Peak mean wall shear stress (Pa) | 6.78 | 5.47 | −19% |
| Maximum inlet pressure (Pa) | 3,461 | 2,859 | −17% |

- **TAWSS is very sensitive to the outline.** A 7% wider vessel gives 21% less TAWSS. This is close to the 18% expected from the diameter alone, because wall shear stress varies roughly with 1/diameter³ at the same flow.
- **Mean OSI changes less,** but its pattern moves. Point by point, TAWSS differs by 29% and OSI by 33% of the expert mean, and the areas with OSI above 0.2 overlap by 74% (Dice).
- **A good overlap score is not enough.** A Dice of 0.92 still leaves a 21% error on TAWSS.

![TAWSS and OSI on the three shapes](results_geometry/shape_maps.png)

### The study model is 1 mm smaller than the expert segmentation

The wall of the 4 mm mesh used in the Fluent study, and in sections 1 to 5, lies 1.0 mm inside the expert segmentation (`CFD/Geometry/D1_Segment_1.stl`) all the way round. Its outlet is 19.3 mm wide instead of about 22 mm. The reason is not documented. It could be a 1 mm wall thickness removed when the blood volume was prepared, and **this should be confirmed**.

| Whole wall, 3rd heartbeat | Expert, full size | Study model (section 3) | Study model compared with expert |
|---|---:|---:|---:|
| Mean TAWSS (Pa) | 1.66 | 1.96 | +18% |
| Mean OSI | 0.213 | 0.206 | −3% |
| Wall area with TAWSS < 0.4 Pa | 2.2% | 0.5% | −1.6 points |
| Wall area with OSI > 0.2 | 53.3% | 48.4% | −4.9 points |

These two runs also use different types of mesh, so the +18% is not caused by the shape alone.

### How far to trust this

The study model was rebuilt with the new steps and run with the steady flow of section 1:

| Steady flow | Rebuilt model | Fluent (report) | Difference |
|---|---:|---:|---:|
| Inlet pressure (Pa) | 414.0 | 397.2 | +4.2% |
| Mean wall shear stress (Pa) | 2.167 | 2.147 | +0.9% |
| Maximum wall shear stress (Pa) | 15.2 | 31.7 | −52% |

- Averages are reproduced within about 5%, so the 21% change in TAWSS is well above the error of the method. The 7% change in mean OSI is closer to it.
- Single-point maximums depend on the mesh and the smoothing and are not used.
- On the new mesh, the steady forces balance within 10% of the wall shear force, against 0.6% on the study mesh. Wall shear stress is therefore less precise on the new meshes.
- The scan slices are 3 mm apart, which leaves small ripples on both new walls. They are visible in the TAWSS maps.
- One patient, one AI tool and one expert outline were compared. The result shows how sensitive the biomarkers are, not the typical error of AI segmentation.
- Both runs had stable averages: the 2nd and 3rd heartbeats agree within 0.9% of the peak. The time step was not checked again on these meshes.

### Suggestions to improve the AI segmentation

> **Not tested yet.** These are suggestions for future work.

**Goal:** a Dice score of about 0.97 (now 0.92), with a mean diameter error below 2% (now 7%).

A score of exactly 1 is not realistic. On this scan, an outline that is wrong by only half a pixel (0.36 mm) all round would score about 0.98. The diameter goal matters as much as the score: a 2% error on the diameter changes wall shear stress by about 6%, against 21% now.

The AI finds the aorta well, but draws the wall about 0.8 mm too far out almost everywhere. An error this regular can be corrected. One possible cause is that TotalSegmentator works on 1.5 mm voxels, while the scan has 0.71 mm pixels.

| Step | Suggestion | What it needs |
|---|---|---|
| 1 | **Correct the edge with the scan.** The blood is bright on the CT, so the AI outline can be moved to where the brightness drops. | A short script and a laptop |
| 2 | **Shrink the AI outline by a fixed distance,** about 0.8 mm on this patient. | Other patients, to check that the distance is the same for them |
| 3 | **Train the AI on reference outlines** with nnU-Net, at the full resolution of the scan. The AVT collection has 56 aortas with reference outlines. | A strong graphics card and more time |
| 4 | **Use scans with thinner slices.** The slices of this scan are 3 mm apart. | Other scans |

Step 1 is the easiest to try first. Step 3 is the most likely to reach the goal.

**How to check the improvement**

- Use some patients to adjust the method and different ones to test it. Adjusting and testing on the same patient would give a score that looks good but proves nothing.
- Report the diameter error, the distance between the walls and the change in TAWSS, not only the Dice score.
- Compare outlines made by two experts on the same scan. Their agreement is the best score that can be expected from an AI. The AVT reference outlines are themselves described by their authors as semi-automatic ([Radl et al., 2022](https://doi.org/10.1016/j.dib.2022.107801)).

## 7. Settings used

Read back from the case files of the runs in sections 1 to 4. The runs of section 6 use the pulsatile settings with their own meshes; their highest Courant number was 3.5.

| | Steady | Pulsatile |
|---|---|---|
| Solver | simpleFoam | pimpleFoam, 2 outer and 2 pressure corrections per step |
| Mesh | 4 mm, 428,462 cells | Same |
| Flow model | Laminar, incompressible | Same |
| Density | 1060 kg/m³ | Same |
| Viscosity | 0.0035 Pa·s (kinematic 3.3019 × 10⁻⁶ m²/s) | Same |
| Inlet | 0.2 m/s normal to the inlet | Uniform velocity from the flow waveform |
| Outlet | 0 Pa; any returning flow enters at zero velocity | Same |
| Wall | Rigid, no slip | Same |
| Time scheme | Steady | Second-order backward, fixed step |
| Convection | Second-order upwind (linearUpwind) | Same |
| Gradients and diffusion | Linear, with limited non-orthogonal correction (0.5) | Same |
| Stopped at | 3,000 iterations | 2.4 s |
| Highest Courant number | Not applicable | 19 (0.0005 s), 9.5 (0.00025 s) |

The Fluent settings are in section 2 of the [Fluent report](../documentation/Aortic_CFD_Mesh_Sensitivity_Report_EN.pdf). They were not checked again in the Fluent case file.

## 8. Limitations of the pulsatile results

- The waveform is a general model for healthy adults, not a measurement from this patient.
- The model has no arch branches, so all the flow leaves through the descending aorta. This overestimates flow and wall shear stress there.
- The flow is assumed laminar, although the outlet Reynolds number reaches about 10,000 at peak flow.
- Walls are rigid and the outlet pressure is fixed at 0 Pa, so pressures are relative to the outlet and are not blood pressures.
- Only the 4 mm mesh was used, so the effect of mesh size on the pulsatile results is not known.
- The shape matters a lot: an outline 0.8 mm further out lowers the mean TAWSS by 21%, and the study model is itself 1 mm smaller than the expert segmentation (section 6).

## 9. Files

| Folder | Contents |
|---|---|
| `results_steady/` | Figures, final values, history and residuals of the steady run |
| `results_pulsatile/` | First result, idealised waveform: figures, video, final values, history, heartbeat comparison and inlet waveform (`inflow`, time in s and flow in m³/s) |
| `results_published/` | The same for the published waveform |
| `results_timestep_check/` | Both time steps compared; `half_step/` has the values of the run with half the time step |
| `results_waveform_comparison/` | Idealised and published waveforms compared |
| `results_fluent_comparison/` | Fluent and OpenFOAM compared |
| `results_geometry/` | AI segmentation, shape differences, biomarkers on both shapes, and the check of the method (`rebuild_check.json`) |
| `scripts/` | Mesh conversion, case setup, run, post-processing, figures and ParaView views |

The full flow fields (several GB) and solver logs are not included.

## 10. Running it again

This was run on Windows 11 with Ubuntu 24.04 under WSL, in a system named `aorta-openfoam` with the `openfoam` and `python3-numpy` packages installed, on 8 processor cores. The figures use [uv](https://docs.astral.sh/uv/) and the 3D views use ParaView 6.2. In PowerShell, from `scripts/`:

```powershell
uv run convert_mesh.py ../../Mesh/Expert/Aorta_Exp_4mm.msh.h5 case
.\wsl.ps1 prepare.sh
.\wsl.ps1 run.sh 3000 fresh
.\wsl.ps1 post.sh
uv run make_figures.py results

.\wsl.ps1 run_pulse.sh 1.6 0.1 fresh
.\wsl.ps1 run_pulse.sh 2.4 0.01
.\wsl.ps1 post_pulse.sh
uv run pulse_figures.py results_pulse
paraview --script=paraview_pulse.py
```

Published waveform, then the same with half the time step, then the comparison:

```powershell
.\wsl.ps1 run_pulse.sh 1.6 0.05 fresh pulse_stevens stevens 0.0005
.\wsl.ps1 run_pulse.sh 2.4 0.01 - pulse_stevens stevens 0.0005
.\wsl.ps1 post_pulse.sh pulse_stevens results_pulse_stevens pulse_view_stevens
uv run pulse_figures.py results_pulse_stevens 15

.\wsl.ps1 run_pulse.sh 1.6 0.05 fresh pulse_stevens_dt2 stevens 0.00025
.\wsl.ps1 run_pulse.sh 2.4 0.01 - pulse_stevens_dt2 stevens 0.00025
.\wsl.ps1 post_pulse.sh pulse_stevens_dt2 results_pulse_stevens_dt2 -
uv run compare_pulse.py results_pulse_stevens "0.5 ms" results_pulse_stevens_dt2 "0.25 ms" results_timestep_check
```

Geometric uncertainty. The first two commands make the AI segmentation again; `results_geometry/` already has it.

```powershell
uv run scan_to_nifti.py ../../../data/D1/D1.nrrd scan.nii.gz
uvx --python 3.12 --with torch==2.8.0 TotalSegmentator -i scan.nii.gz -o segmentation -rs aorta -d cpu

uv run make_surface.py ../../../data/D1/D1.seg.nrrd geometry/expert
uv run make_surface.py ../../../data/D1/D1.seg.nrrd geometry/expert_inset1 1
uv run make_surface.py ../results_geometry/ai_segmentation_aorta.nii.gz geometry/ai
uv run geometry_compare.py ../../../data/D1/D1.seg.nrrd ../results_geometry/ai_segmentation_aorta.nii.gz geometry results_geometry

.\wsl.ps1 make_hexmesh.sh expert mesh_expert 1.1
.\wsl.ps1 make_hexmesh.sh ai mesh_ai 1.1
.\wsl.ps1 make_hexmesh.sh expert_inset1 mesh_expert_inset1 1.1
.\wsl.ps1 run_steady_mesh.sh mesh_expert_inset1 800
.\wsl.ps1 run_shape.sh expert
.\wsl.ps1 run_shape.sh ai
uv run compare_shapes.py results_shape_expert results_shape_ai results_pulse_stevens results_geometry
```

`fresh` deletes the previous run of that case. A pulsatile run takes about 1.8 hours, or 3.3 hours with half the time step, on a 10-core laptop (Intel i7-13620H).
