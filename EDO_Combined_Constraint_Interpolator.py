#!/usr/bin/env python
# coding: utf-8

# # EDO Combined Constraint Interpolator
# 
# A standalone companion to the main **EDO Microlensing Constraints** tool. It does not run any physics itself. It only reads constraint curves *produced by* that tool (or by hand, in the same format) and combines them.
# 
# ## What it does
# 
# Given several `[M, f_EDO]` text files, each one a single constraint curve from a single **experiment/source combination** (e.g. EROS-2 SMC+LMC, OGLE-IV MW Bulge, OGLE-IV LMC), all for the **same EDO type and R90**, this tool:
# 
# 1. Reads each file into a sorted `(M, f)` curve.
# 2. Finds the combined mass range **R**: from the lowest minimum `M` to the highest maximum `M`, across every file together.
# 3. Builds a shared log-spaced mass grid across R.
# 4. Interpolates each curve (linearly in log-M and log-f) **within its own native mass range only**; outside that range but still within R, the curve is extended flat at `f=1` (unconstrained) -- since a curve's own authors decided which masses their analysis actually covers, extrapolating further isn't assumed.
# 5. At every mass in R, takes the **minimum** `f_EDO` across all the (extended) curves.
# 6. Plots mass vs. that minimum (the strongest constraint actually available at each mass, which need not be any single experiment's own curve over its whole range).
# 
# ## Input file format
# 
# Any file with a `#`-prefixed header (ignored) followed by whitespace-separated `M f` pairs, one per line (the exact format the main tool's own "save each computed curve" feature writes).
# 
# ## How to use it with the main tool
# 
# Run the main tool once per experiment/source combination (different field, efficiency, background each time), giving a different file-prefix each time it asks whether to save curves. Then, for whichever EDO type and R90 you want the combined result for, gather the matching files from each run and feed them into this tool.
# 
# ## Usage
# 
# Running the single code cell below will prompt you for:
# - The files to combine: a comma-separated list, or a single directory (every `.txt` file in it is used).
# - Points per decade for the combined mass grid (default 20).
# - Whether to save the plot as a PNG.
# - Whether to save the combined minimum curve itself as a text file (same two-column format, so it can be fed into a further round of combination).
# 

# In[ ]:


import os
import glob
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = ['cmr10', 'Computer Modern Roman', 'DejaVu Serif']
plt.rcParams['mathtext.fontset'] = 'cm'
plt.rcParams['axes.unicode_minus'] = False          
plt.rcParams['axes.formatter.use_mathtext'] = True  
                                                    

# =============================================================================
# EDO Combined Constraint Interpolator
# =============================================================================

# Interpolation is linear in log(M) and log(f): constraint curves of this kind
# are smooth and roughly power-law between computed points on a log-log plot,
# which is also how they are conventionally displayed, so this is the
# interpolation that best matches the curve's own intended shape between the
# masses it was actually evaluated at.


def prompt_str(msg, default=None):
    suffix = f" [default: {default}]" if default is not None else ""
    while True:
        raw = input(msg + suffix + "\n> ").strip()
        if raw == "" and default is not None:
            return default
        if raw != "":
            return raw
        print("  A value is required here; please enter one.")


def prompt_float(msg, default=None, min_val=None, max_val=None):
    suffix = f" [default: {default}]" if default is not None else ""
    while True:
        raw = input(msg + suffix + "\n> ").strip()
        if raw == "" and default is not None:
            return float(default)
        try:
            val = float(raw)
        except ValueError:
            print("  Please enter a number.")
            continue
        if min_val is not None and val < min_val:
            print(f"  Must be >= {min_val}.")
            continue
        if max_val is not None and val > max_val:
            print(f"  Must be <= {max_val}.")
            continue
        return val


# =============================================================================
# Step 1 -- which files to combine
# =============================================================================
def _resolve_input_files():
    while True:
        raw = prompt_str(
            "Enter the constraint .txt files to combine (if they are already in the current directory),\n"
            "comma-separated (e.g. eros2_smclmc__Boson_star__R90=30.txt, ogleiv_bulge__Boson_star__R90=30.txt,\n"
            "ogleiv_lmc__Boson_star__R90=30.txt), or a single directory containing all of\n"
            "them (every .txt file in it is used). These should all be for the SAME EDO\n"
            "type and R90 (this tool does not check that for you).")
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        if len(parts) == 1 and os.path.isdir(parts[0]):
            files = sorted(glob.glob(os.path.join(parts[0], "*.txt")))
            if not files:
                print(f"  No .txt files found in '{parts[0]}'. Please try again.")
                continue
            return files
        missing = [p for p in parts if not os.path.isfile(p)]
        if missing:
            print(f"  Could not find: {missing}. Please try again.")
            continue
        if not parts:
            print("  No files given. Please try again.")
            continue
        return parts

input_files = _resolve_input_files()


def _prompt_curve_labels(file_list):
    """Asks for a legend label for each file, in the SAME order as file_list, so
    the legend and saved plot don't have to show full file names. Leave blank to
    just use each file's own name (without its directory or .txt extension)."""
    default_labels = [os.path.splitext(os.path.basename(f))[0] for f in file_list]
    if len(file_list) == 1:
        print(f"\nOnly one file given; using '{default_labels[0]}' as its label "
              f"(its own file name).")
        return default_labels
    while True:
        raw = prompt_str(
            "\nEnter a legend label for each file above, comma-separated in the SAME\n"
            "order (e.g. EROS-2 SMC+LMC, OGLE-IV MW Bulge, OGLE-IV LMC), or leave blank\n"
            "to just use each file's own name.", default="").strip()
        if raw == "":
            return default_labels
        labels = [s.strip() for s in raw.split(",")]
        if len(labels) != len(file_list):
            print(f"  Got {len(labels)} label(s) for {len(file_list)} file(s). These "
                  f"must match, one per file in order. Please try again (or leave blank "
                  f"to use file names).")
            continue
        return labels


curve_labels = _prompt_curve_labels(input_files)

# =============================================================================
# Step 2 -- read each file into a (M, f) curve
# =============================================================================
curves = {}   # label -> (M_sorted_unique, f) both as numpy arrays
print()
for fpath, label in zip(input_files, curve_labels):
    data = np.loadtxt(fpath, comments="#")
    if data.ndim == 1:
        data = data.reshape(1, -1)
    if data.shape[1] < 2:
        raise ValueError(f"'{fpath}' does not have at least two whitespace-separated "
                          f"columns per data row.")
    M_arr, f_arr = data[:, 0].astype(float), data[:, 1].astype(float)
    order = np.argsort(M_arr)
    M_arr, f_arr = M_arr[order], f_arr[order]
    M_arr, idx = np.unique(M_arr, return_index=True)   # drop duplicate M, keep first
    f_arr = f_arr[idx]
    if label in curves:   # guard against two files resolving to the same label
        _suffix = 2
        while f"{label} ({_suffix})" in curves:
            _suffix += 1
        label = f"{label} ({_suffix})"
    curves[label] = (M_arr, f_arr)
   
    print(f"  Read {len(M_arr)} point(s) from '{fpath}' as curve '{label}' "
          f"(M in [{M_arr.min():.4g}, {M_arr.max():.4g}] Msun)")

# =============================================================================
# Step 3 -- resolution of the combined mass grid
# =============================================================================
points_per_decade = prompt_float(
    "\nPoints per decade for the combined mass grid M, over the full range R "
    "spanning every\ncurve's own mass range (lowest min to highest max, across "
    "all curves together)?",
    default=20, min_val=1)

# =============================================================================
# Step 4 -- the combined range R, and the mass grid built on it
# =============================================================================
R_lo = min(M.min() for M, f in curves.values())
R_hi = max(M.max() for M, f in curves.values())
print(f"\n-> Combined mass range R = [{R_lo:.4g}, {R_hi:.4g}] Msun, from lowest min "
      f"to highest max across\n   all {len(curves)} curve(s).")

n_decades = np.log10(R_hi) - np.log10(R_lo)
n_points = max(2, int(round(n_decades * points_per_decade)) + 1)
massGrid = np.logspace(np.log10(R_lo), np.log10(R_hi), n_points)
print(f"-> Mass grid: {n_points} point(s) across {n_decades:.2f} decades "
      f"({points_per_decade:g}/decade).")


# =============================================================================
# Step 5 -- per-curve interpolator: log-log linear within its own range,
# f=1 (unconstrained) outside it but still within R
# =============================================================================
def _make_interpolator(M_arr, f_arr):
    if len(M_arr) == 1:
        # A single-point "curve" can't be interpolated; treat it as a single
        # constraint at that one mass and f=1 (unconstrained) everywhere else.
        M0, f0 = M_arr[0], f_arr[0]

        def interp(M_query):
            M_query = np.atleast_1d(M_query).astype(float)
            return np.where(np.isclose(M_query, M0), f0, 1.0)

        return interp

    log_interp = interp1d(np.log(M_arr), np.log(np.clip(f_arr, 1e-300, None)),
                           kind="linear", bounds_error=False, fill_value=0.0)
    # fill_value=0.0 is in log-space, i.e. f=1 (exp(0)=1) for any M_query outside
    # [M_arr.min(), M_arr.max()]

    def interp(M_query):
        return np.exp(log_interp(np.log(np.atleast_1d(M_query).astype(float))))

    return interp


interpolators = {label: _make_interpolator(M, f) for label, (M, f) in curves.items()}

# =============================================================================
# Step 6 -- evaluate every curve on the shared grid, take the minimum
# =============================================================================
per_curve_values = {label: interp(massGrid) for label, interp in interpolators.items()}
X = np.minimum.reduce(list(per_curve_values.values())) if per_curve_values else np.ones_like(massGrid)

# =============================================================================
# Step 7 -- plot
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 6))
_color_cycle = plt.rcParams['axes.prop_cycle'].by_key()['color']
for i, (label, vals) in enumerate(per_curve_values.items()):
    ax.plot(massGrid, vals, lw=1.2, alpha=0.6, ls="--",
             color=_color_cycle[i % len(_color_cycle)], label=label)
ax.plot(massGrid, X, lw=2.5, color="black", label="Combined minimum")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel(r"Dark Object (UCMH) Mass  $M\ [M_\odot]$", fontsize=14)
ax.set_ylabel(r"Dark Matter Fraction  $f_{\rm EDO}$", fontsize=14)
ax.tick_params(axis='both', labelsize=12)
ax.set_title("Combined minimum $f_{\\rm EDO}$ across experiments")
ax.grid(True, which="both", alpha=0.3)
ax.legend(fontsize=11.5)
fig.tight_layout()


def _prompt_plot_filename(default="EDO_combined_plot.png"):
    while True:
        raw = prompt_str(
            f"\nFile name for the saved plot (PNG; written to the current directory,\n"
            f"{os.getcwd()}, unless you give a path). An existing file with the same\n"
            f"name is overwritten. Type 'none' to skip saving.", default=default).strip()
        if raw.lower() == "none":
            return None
        name = raw if raw.lower().endswith(".png") else raw + ".png"
        folder = os.path.dirname(os.path.abspath(name))
        if os.path.isdir(folder) and os.access(folder, os.W_OK):
            return name
        print(f"  Cannot write to the folder '{folder}' (it does not exist or is not "
              f"writable). Please try again.")


plot_filename = _prompt_plot_filename()
if plot_filename is not None:
    fig.savefig(plot_filename, dpi=200, bbox_inches='tight', facecolor='white')
    print(f"Plot saved to: {os.path.abspath(plot_filename)}")

plt.show()

# =============================================================================
# Step 8 -- optionally save the combined minimum curve itself
# =============================================================================
def _prompt_curve_filename(default="none"):
    raw = prompt_str(
        "\nSave the combined minimum curve as its own M-vs-f_EDO text file (same\n"
        "two-column format as the input files, so it can be fed into a further\n"
        "round of combination)? Enter a file name, or leave blank/type 'none' to skip.",
        default=default).strip()
    return None if raw.lower() in ("", "none") else raw


curve_filename = _prompt_curve_filename()
if curve_filename is not None:
    name = curve_filename if curve_filename.lower().endswith(".txt") else curve_filename + ".txt"
    with open(name, "w") as fh:
        fh.write("#Columns: M [M_sun], f_EDO\n")
        for M, f in zip(massGrid, X):
            fh.write(f"{M} {f}\n")
    print(f"Combined curve saved to: {os.path.abspath(name)}")


# In[ ]:




