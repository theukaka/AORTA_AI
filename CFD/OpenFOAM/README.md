# OpenFOAM simulations of the 4 mm aorta mesh

**Everything in this folder was done with OpenFOAM (v1912), not ANSYS Fluent.** It is separate from the ANSYS files in the rest of the repository, and none of those files were changed.

| Simulation | Status |
|---|---|
| Steady flow | Finished; compared with the ANSYS Fluent report |
| **Transient pulsatile flow** | **First result (preliminary)**: idealised heartbeat, one mesh, one time step |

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

> **Preliminary.** These are first values, to show that the method works. They should not be used as final or patient-specific results.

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

### Limitations

- The inlet waveform is idealised. It is not a published or patient-measured profile, and its sudden stop at the end of systole causes a sharp pressure dip of about −2.4 kPa.
- The model has no arch branches, so all the flow leaves through the descending aorta. This overestimates flow and wall shear stress there.
- The flow is assumed laminar, although the outlet Reynolds number reaches about 7,000 at peak flow.
- Walls are rigid and the outlet pressure is fixed at 0 Pa, so pressures are relative to the outlet and are not blood pressures.
- The effect of mesh size and time step on the pulsatile results has not been checked.

### Next steps

- [ ] Rerun with a documented physiological waveform.
- [ ] Check time-step sensitivity.

## 3. Files

| Folder | Contents |
|---|---|
| `results_steady/` | Figures, final values, history and residuals of the steady run |
| `results_pulsatile/` | Figures, video, final values, history, heartbeat comparison and inlet waveform (`inflow`, time in s and flow in m³/s) |
| `scripts/` | Mesh conversion, case setup, run, post-processing, figures and ParaView views |

The full flow fields (several GB) and solver logs are not included.

## 4. Running it again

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

`fresh` deletes the previous run of that case. The pulsatile run takes about 1.8 hours on a 10-core laptop (Intel i7-13620H).
