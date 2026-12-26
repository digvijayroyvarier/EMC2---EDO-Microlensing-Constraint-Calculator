# Input data

Example inputs for the EDO microlensing constraint tool, one folder per survey and source population. Every file starts with `#` comment lines describing its contents, units, source and the prompt it answers.

| File | Contents | Tool prompt |
|---|---|---|
| `EROS2_LMC/efficiency.txt` | EROS-2 LMC detection efficiency vs $t_E$ (150 points) | Step 5: file path |
| `EROS2_SMC/efficiency.txt` | EROS-2 SMC detection efficiency vs $t_E$ (151 points) | Step 5: file path |
| `OGLE-IV_LMC/efficiency.txt` | OGLE-IV LMC detection efficiency vs $t_E$ (129 points), for a single-field run; the paper's analysis uses the per-field data below instead | Step 5: file path |
| `OGLE-IV_LMC/foreground.txt` | OGLE-IV LMC expected foreground events per 0.1-dex $t_E$ bin (33 points, 5.65–8868 days) | Step 6: `n` to the default-table question, then file path; histogram `y`, bin width `0.1` |
| `OGLE-IV_LMC/observed_tE.txt` | $t_E$ of the 13 observed OGLE-IV LMC events | Step 4, method L: paste the list |
| `OGLE-IV_MW/efficiency.txt` | OGLE-IV Milky Way detection efficiency, one value per $t_E$ bin of `bin_edges.txt`, at the bin centres (25 points) | Step 5: file path |
| `OGLE-IV_MW/bin_edges.txt` | 26 $t_E$ bin edges (25 bins, 0.1–300 days) | Step 4, method B: paste the list |
| `OGLE-IV_MW/foreground_bin_counts.txt` | Foreground counts in those 25 bins | Step 4, method B: answer `direct`, paste the list |

## Formats

- **Tables** (`efficiency.txt`, `foreground.txt`): two whitespace-separated columns, $t_E$ in days and the tabulated value. Enter the file's path at the table prompt. For the background (Step 6), first answer `n` when asked whether to use the default OGLE-IV/LMC table.
- **Lists** (`observed_tE.txt`, `bin_edges.txt`, `foreground_bin_counts.txt`): the last line is a Python list. Copy that line and paste it at the prompt.

All timescales are in days. `foreground.txt` is a histogram (expected events per 0.1-dex bin in $\log_{10} t_E$), not a density. `foreground_bin_counts.txt` and `efficiency.txt` in `OGLE-IV_MW/` use the bins defined by `bin_edges.txt`, in the same order.

The tool interpolates every efficiency table as a smooth curve through its points and sets the efficiency to zero outside the range of tabulated $t_E$. The points of `OGLE-IV_MW/efficiency.txt` sit at the bin centres, so its efficiency is zero between the first bin edge and the first bin centre, and between the last bin centre and the last bin edge.

## Sources

- `OGLE-IV_LMC/foreground.txt`: digitized from Mróz et al. (2024), Nature 632, 749, Extended Data Fig. 6b (expected $t_E$ distribution for the Cautun et al. 2020 Milky Way disk model).
- `OGLE-IV_LMC/observed_tE.txt`: statistical sample of Mróz et al. (2024), ApJS, doi:10.3847/1538-4365/ad452e.
- Per-field OGLE-IV LMC efficiencies and star counts: see the next section.
- Other files: see the `Source:` line in each file's header.

## OGLE-IV LMC per-field data (not included here)

The source-star counts and efficiencies of Mróz et al. (2024, ApJS 273, 4) are not redistributed in this repository. Download them from the archived copy at doi:10.5281/zenodo.10879576 (mirror: https://www.astrouw.edu.pl/ogle/ogle4/LMC_OPTICAL_DEPTH/):

- `table3.txt`: error-bar coefficients per subfield, listed for OGLE-III data only where a subfield has OGLE-III photometry
- `table8.txt`: microlensing source stars per subfield, corrected for blending and Milky Way foreground stars
- `eff_o3_o4.tar.gz`: efficiencies of the 43 fields observed during OGLE-III and OGLE-IV
- `eff_o4.tar.gz`: efficiencies of the 195 fields observed during OGLE-IV only

The efficiencies are per source star brighter than I = 22 mag, so they must be paired with the corrected source counts of `table8.txt` (column `n22_corr`), not the raw star counts of `table1.txt`. `OGLE-IV_LMC/make_source_counts.py` combines `table3.txt` and `table8.txt` into one per-field file:

```
python make_source_counts.py table3.txt table8.txt source_counts.txt
```

Each subfield (one of the 32 CCD chips of a field) has its corrected I < 22 source count assigned to the OGLE-III+IV baseline if `table3.txt` lists OGLE-III coefficients for it, and to the OGLE-IV-only baseline otherwise; the counts are then summed per field. This gives 55.017 million source stars in the OGLE-III+IV baseline and 23.665 million in the OGLE-IV-only baseline (78.682 million in total, as in the paper). The division puts the same fields into each baseline as `table1.txt`, and splits the 25 fields on the edge of the OGLE-III footprint in roughly the same proportions (`table1.txt` counts all stars, so its numbers themselves differ).

At Step 2 of the tool, choose `per_field_bulk`, then answer:

| Prompt | Answer |
|---|---|
| Distance to the source, DS (kpc) | `50` (default) |
| Galactic longitude (deg) | `280.46` (default) |
| Galactic latitude (deg) | `-32.89` (default) |
| Two sub-populations with different observing baselines? | `y` |
| Long-baseline star-count column | `2` (default) |
| Long-baseline exposure (days) | `7000` (default) |
| Short-baseline star-count column | `3` (default) |
| Short-baseline exposure (days) | `4000` (default) |
| Star-count file | path to `source_counts.txt` |
| Multiplier | `1` (default) |
| Field-ID column | `first` (default) |
| Long-baseline efficiencies | path to `eff_o3_o4.tar.gz` |
| Short-baseline efficiencies | path to `eff_o4.tar.gz` |

The exposures are the time windows over which Mróz et al. drew the peak times of their simulated events (JD 2,452,000–2,459,000 and 2,455,000–2,459,000), as their efficiencies require. All fields share one line of sight (the LMC centre at 50 kpc).

The tool then notes that 170 fields have a long-baseline star count but no long-baseline efficiency file, and 18 a short-baseline count but no short-baseline file. These are the fields with a zero count in that baseline; they contribute no events and can be ignored. Ten outer fields (LMC663, 664, 667, 674, 675, 676, 681, 687, 690, 692) have no source stars at all, because all their stars are Milky Way foreground.

Run only one copy of the tool at a time in a given folder: each run unpacks the efficiency archives into a folder next to them, and two runs at once can read a half-written folder and skip fields.
