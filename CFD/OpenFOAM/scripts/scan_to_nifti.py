# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pynrrd", "nibabel"]
# ///
"""CT scan .nrrd -> .nii.gz, the format TotalSegmentator reads.

  uv run --system-certs scan_to_nifti.py <scan .nrrd> <scan .nii.gz>
"""
import sys

import nibabel as nib
import nrrd
import numpy as np

data, h = nrrd.read(sys.argv[1])
A = np.eye(4)
A[:3, :3] = np.array(h["space directions"]).T
A[:3, 3] = h["space origin"]
nib.save(nib.Nifti1Image(data, np.diag([-1, -1, 1, 1]) @ A), sys.argv[2])      # LPS -> RAS
