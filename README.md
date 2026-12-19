# AORT_IA – Aortic Computational Fluid Dynamics

## 1. Project overview

This project investigates blood flow in the aorta in the context of aortic dissection using computational fluid dynamics (CFD). It aims to assess the influence of vascular geometry and numerical discretization on hemodynamic biomarkers and to connect AI-based segmentation, geometric analysis and CFD simulations.

**Institution:** Polytech Annecy-Chambéry – Université Savoie Mont Blanc  
**Programme:** Master 2 – Advanced Mechatronics  
**Target completion date:** January 4, 2027

## 2. Objectives

- Prepare the aortic geometry for CFD simulations.
- Generate and assess different mesh resolutions.
- Evaluate steady-state solver convergence.
- Perform transient simulations under pulsatile flow conditions.
- Evaluate Wall Shear Stress (WSS), Time-Averaged Wall Shear Stress (TAWSS) and Oscillatory Shear Index (OSI).
- Investigate the influence of geometric uncertainty on hemodynamic results.

## 3. Software

- ANSYS Fluent 2025 R1 – meshing and CFD simulation
- 3D Slicer – medical image segmentation and geometry reconstruction
- Python – planned geometric analysis and post-processing
- Git/GitHub – version control and collaboration

## 4. CFD workflow

1. Import the reconstructed aortic geometry.
2. Prepare the computational domain and identify boundary zones.
3. Generate meshes at different resolutions.
4. Configure and run steady-state simulations.
5. Assess numerical convergence and select a working mesh.
6. Perform transient pulsatile simulations (planned).
7. Extract hemodynamic biomarkers and evaluate sensitivity (planned).

## 5. Mesh and convergence study

Three nominal mesh sizes were investigated:

| Mesh | Nominal size | Number of cells | Steady-state convergence |
|---|---:|---:|---|
| Coarse | 7 mm | Not reported | Not converged after 1,000 iterations |
| Medium | 6 mm | Not reported | Converged after 358 iterations |
| Fine | 4 mm | 428,462 | Convergence observed; final checks pending |

The coarse mesh will not be pursued. The fine mesh (4 mm) has been selected as the working mesh for the next transient CFD stage. Solver convergence alone does not demonstrate mesh independence; quantitative comparison of physical results remains necessary.

## 6. Current status

- [x] Aortic geometry imported into ANSYS Fluent.
- [x] Three mesh resolutions investigated.
- [x] Steady-state convergence assessed.
- [x] Fine mesh selected for subsequent simulations.
- [x] Verify and document final solver settings, material properties and boundary conditions. ([OpenFOAM settings](CFD/OpenFOAM/README.md#7-settings-used))
- [x] Perform transient pulsatile CFD simulation. ([with OpenFOAM](CFD/OpenFOAM/README.md#3-pulsatile-flow-published-waveform))
- [x] Assess time-step sensitivity and periodic convergence. ([with OpenFOAM](CFD/OpenFOAM/README.md#4-time-step-and-periodicity-check))
- [x] Extract WSS, TAWSS and OSI. ([with OpenFOAM](CFD/OpenFOAM/README.md#3-pulsatile-flow-published-waveform))
- [x] Investigate geometric uncertainty and its impact on biomarkers. ([with OpenFOAM](CFD/OpenFOAM/README.md#6-geometric-uncertainty-expert-and-ai-segmentations))
- [x] Finalize technical documentation. ([final report, OpenFOAM](CFD/documentation/Aortic_CFD_Final_Report_EN.pdf))

## 7. Proposed directory structure

```text
CFD/
├── README.md
├── geometry/
├── mesh/
│   ├── coarse/
│   ├── medium/
│   └── fine/
├── simulation_files/
│  
├── results/
│   ├── convergence/
│   └── hemodynamic_biomarkers/
├── figures/
└── documentation/
```


## 8. Data confidentiality and limitations

This repository is intended for academic research. The dataset used in this study is obtained from https://doi.org/10.1016/j.dib.2022.107801
