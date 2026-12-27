"""Render vector figures at final two-column or one-column dimensions (PDF points).
Uses Matplotlib and NumPy with embedded Type 42 fonts, four-sided scientific
axes, inward ticks, and colorblind- and monochrome-safe encodings."""
import json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D

root = Path(__file__).resolve().parent
d = json.loads((root / 'values.json').read_text())
out_dir = root.parent / 'figures'

plt.rcParams.update({
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'font.family': 'sans-serif',
    'font.sans-serif': ['Liberation Sans', 'DejaVu Sans', 'Arial'],
    'mathtext.fontset': 'dejavusans',
    'font.size': 7.4,
    'axes.titlesize': 8.1,
    'axes.titleweight': 'bold',
    'axes.labelsize': 7.6,
    'axes.edgecolor': '#172E43',
    'axes.linewidth': 0.72,
    'xtick.labelsize': 6.9,
    'ytick.labelsize': 6.9,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.major.size': 2.7,
    'ytick.major.size': 2.7,
    'xtick.major.width': 0.6,
    'ytick.major.width': 0.6,
    'xtick.top': True,
    'ytick.right': True,
    'grid.color': '#DCE2E8',
    'grid.linestyle': '--',
    'grid.linewidth': 0.45,
    'legend.frameon': True,
    'legend.facecolor': '#FFFFFF',
    'legend.edgecolor': '#B8C2CC',
    'legend.framealpha': 0.96,
    'legend.fancybox': False,
    'legend.borderpad': 0.28,
    'legend.handlelength': 1.75,
    'legend.handletextpad': 0.42,
    'legend.columnspacing': 0.95,
    'hatch.linewidth': 0.42,
})

# Shared palette matching main.tex TikZ definitions
BLUE   = '#1D4E89'  # CPblue
TEAL   = '#177E89'  # CPteal
RED    = '#C1493B'  # CPred
GOLD   = '#D18A2E'  # CPgold
PURPLE = '#6B5B95'  # Fifth series
SLATE  = '#5B6770'  # CPslate
INK    = '#172E43'  # CPink

A = dict(color=BLUE,   marker='o', ls='-',  mfc=BLUE,   mec=BLUE,   lw=1.32, ms=3.4)
B = dict(color=RED,    marker='s', ls='--', mfc='white', mec=RED,   lw=1.15, ms=3.4)
C = dict(color=TEAL,   marker='^', ls='-.', mfc='white', mec=TEAL,  lw=1.15, ms=3.6)
D = dict(color=GOLD,   marker='D', ls=':',  mfc=GOLD,   mec=GOLD,   lw=1.20, ms=3.1)
E = dict(color=PURPLE, marker='v', ls=(0, (4, 1.8)), mfc=PURPLE, mec=PURPLE, lw=1.15, ms=3.5)
R = dict(color=SLATE,  marker='x', ls=':',  mfc=SLATE,  mec=SLATE,  lw=1.05, ms=3.5)


def new_fig(w_bp, h_bp):
    return plt.figure(figsize=(w_bp / 72.0, h_bp / 72.0), dpi=300, facecolor='white')


def style_ax(ax, grid_axis='both'):
    ax.set_facecolor('white')
    ax.grid(True, which='major', axis=grid_axis, zorder=0)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_edgecolor(INK)
        sp.set_linewidth(0.72)
    ax.tick_params(colors=INK, pad=2.0)


def sy(v):
    return v * 0.75 / 0.9 if v <= 0.5 else 0.5 * (0.75 / 0.9 + math.log10(v / 0.5))


def plot_series(ax, data, sty, markevery=1, ms_scale=1.0, zorder=3, ytransform=None):
    if len(data[0]) == 4:
        xs = [r[0] for r in data]
        lo = [ytransform(r[2]) if ytransform else r[2] for r in data]
        hi = [ytransform(r[3]) if ytransform else r[3] for r in data]
        ax.fill_between(xs, lo, hi, color=sty['color'], alpha=0.14, lw=0, zorder=zorder - 1)
    segs, cur = [], []
    for row in data:
        xv, yv = row[0], row[1]
        if yv is None:
            if cur:
                segs.append(cur)
                cur = []
        else:
            cur.append((xv, ytransform(yv) if ytransform else yv))
    if cur:
        segs.append(cur)
    for seg in segs:
        xs = [p[0] for p in seg]
        ys = [p[1] for p in seg]
        idx = list(range(0, len(xs), markevery))
        if len(xs) - 1 not in idx:
            idx.append(len(xs) - 1)
        ax.plot(
            xs, ys,
            color=sty['color'], linestyle=sty['ls'], linewidth=sty['lw'],
            marker=sty['marker'], markersize=sty['ms'] * ms_scale,
            markerfacecolor=sty['mfc'], markeredgecolor=sty['mec'],
            markeredgewidth=0.85, markevery=idx, zorder=zorder
        )


def make_handle(sty, label):
    return Line2D(
        [0], [0], color=sty['color'], ls=sty['ls'], lw=sty['lw'],
        marker=sty['marker'], ms=sty['ms'] * 1.05,
        mfc=sty['mfc'], mec=sty['mec'], mew=0.85, label=label
    )


def save_pdf(fig, name):
    fig.savefig(str(out_dir / f'{name}.pdf'), format='pdf', metadata={'Creator': 'CorePair', 'Title': name, 'CreationDate': None})
    plt.close(fig)


# =========================================================================
# Supplemental Fig. S1: 03_layout.pdf (506 x 231 bp)
# =========================================================================
def stress():
    fig = new_fig(506, 231)
    titles = [
        '(a) Process time (ms)', '(b) Profile + query (ms)', '(c) Peak RSS (MiB)',
        '(d) Fixed hubs (ms)', '(e) CSR visits (thousands)', '(f) Dense boundary (ms)'
    ]
    handles = [
        make_handle(B, 'Explicit'),
        make_handle(C, 'Pruned explicit'),
        make_handle(A, 'Implicit CSR'),
        make_handle(R, 'Reconstruction only'),
    ]
    leg = fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 0.995),
                     ncol=4, fontsize=7.2, frameon=True)
    leg.get_frame().set_linewidth(0.6)

    for i, (p, title) in enumerate(zip(d['stress'], titles)):
        row, col = divmod(i, 3)
        left = 0.068 + col * 0.322
        bottom = 0.56 if row == 0 else 0.11
        ax = fig.add_axes([left, bottom, 0.275, 0.295])
        style_ax(ax)
        ax.set_title(title, pad=3.5, loc='left', fontsize=7.8, color=INK)
        if i < 3:
            ax.set_xlim(-3, 99)
            ax.set_ylim(0, [106, 76, 69][i])
            ax.set_xticks([0, 20, 40, 60, 80, 96])
            ax.set_yticks([[0, 25, 50, 75, 100], [0, 20, 40, 60], [0, 20, 40, 60]][i])
            ax.set_xlabel('Deep edges (%)', labelpad=1.8, fontsize=7.3)
        else:
            ax.set_xscale('log')
            ax.set_yscale('log')
            ax.set_xlim((4.8, 2600) if i != 5 else (3.5, 150))
            ax.set_ylim([(.054, 28), (.25, 1100), (2, 445)][i - 3])
            xt = [6, 32, 256, 2048] if i != 5 else [4, 8, 16, 32, 64, 128]
            ax.set_xticks(xt)
            ax.set_xticklabels([str(t) for t in xt])
            yt = [[.1, 1, 10], [1, 10, 100, 1000], [3, 10, 30, 100, 300]][i - 3]
            ax.set_yticks(yt)
            ax.set_yticklabels([f'{t:g}' for t in yt])
            ax.minorticks_off()
            ax.set_xlabel('Saturated row length' if i != 5 else 'Biclique row length  $k + 1$', labelpad=1.8, fontsize=7.3)
        for name, sty, sc in [('Explicit', B, 1.0), ('Pruned', C, 0.95), ('Implicit', A, 0.85), ('Rebuild', R, 0.9)]:
            if name in p:
                plot_series(ax, p[name], sty, ms_scale=sc)
    save_pdf(fig, '03_layout')


# =========================================================================
# Supplemental Fig. S2: 04_capacity.pdf (241 x 115 bp)
# =========================================================================
def capacity():
    fig = new_fig(241, 115)
    ax = fig.add_axes([0.245, 0.215, 0.725, 0.61])
    style_ax(ax, grid_axis='x')
    colors = [BLUE, TEAL, GOLD, RED]
    hatches = ['', '//', '..', 'xx']
    labels = ['Read + CSR', 'Core + bank', 'Kernel', 'Finalize']
    ypos = [5.4, 4.4, 3.4, 2.0, 1.0, 0.0]
    for idx, (n, j, *vs) in enumerate(d['capacity']):
        y = ypos[idx]
        left = 0.0
        for k, v in enumerate(vs):
            ax.barh(y, v, left=left, height=0.68, color=colors[k],
                    hatch=hatches[k], edgecolor=INK, linewidth=0.5, zorder=3)
            left += v
    ax.set_xlim(0, 13.3)
    ax.set_ylim(-0.65, 6.05)
    ax.set_xticks([0, 3, 6, 9, 12])
    ax.set_yticks(ypos)
    ax.set_yticklabels(['1', 'LiveJournal  2', '3', '1', 'Orkut  2', '3'], fontsize=6.8)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel('Full pass (s)', labelpad=2.0, fontsize=7.4)
    handles = [mpatches.Patch(facecolor=colors[k], hatch=hatches[k], edgecolor=INK, lw=0.5, label=labels[k]) for k in range(4)]
    leg = fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.51, 0.995),
                     ncol=4, fontsize=6.1, handlelength=1.1, handletextpad=0.3, columnspacing=0.65, frameon=True)
    leg.get_frame().set_linewidth(0.55)
    save_pdf(fig, '04_capacity')


# =========================================================================
# Supplemental Fig. S3: 05_thresholds.pdf (506 x 208 bp)
# =========================================================================
def spectrum():
    fig = new_fig(506, 208)
    styles = [A, B, C, D, E]
    names = ['Amazon', 'DBLP', 'Pokec', 'LiveJournal', 'Orkut']
    handles = [make_handle(s, n) for s, n in zip(styles, names)]
    leg = fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 0.995),
                     ncol=5, fontsize=7.2, frameon=True)
    leg.get_frame().set_linewidth(0.6)

    titles = [
        '(a) Deep edges (%)', '(b) Active edges (%)', '(c) CSR entries read (%)',
        '(d) Profile + query (ms)', '(e) Peak RSS (GiB)', '(f) Hidden exits propagated (%)'
    ]
    for i, title in enumerate(titles):
        row, col = divmod(i, 3)
        left = 0.068 + col * 0.322
        bottom = 0.54 if row == 0 else 0.12
        ax = fig.add_axes([left, bottom, 0.275, 0.315])
        style_ax(ax)
        ax.set_title(title, pad=3.0, loc='left', fontsize=7.8, color=INK)
        ax.set_xlim(-0.024, 1.032)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
        if row == 0:
            ax.set_xticklabels([])
        else:
            ax.set_xticklabels(['0', '0.25', '0.5', '0.75', '1'])
            ax.set_xlabel('Threshold / maximum coreness', labelpad=1.8, fontsize=7.2)

        if i in (0, 5):
            ax.set_ylim(-6, 108)
            ax.set_yticks([0, 50, 100])
            yt_fn = None
        elif i in (1, 2):
            ax.set_ylim(sy(-0.12), sy(160))
            ax.set_yticks([sy(t) for t in [0, 1, 10, 100]])
            ax.set_yticklabels(['0', '1', '10', '100'])
            ax.axhspan(sy(-0.12), sy(0.5), color='#EDF2F7', alpha=0.8, zorder=0)
            ax.axhline(sy(0.5), color=SLATE, ls=':', lw=0.65, zorder=1)
            yt_fn = sy
        elif i == 3:
            ax.set_yscale('log')
            ax.set_ylim(0.028, 3200)
            ax.set_yticks([0.1, 1, 10, 100, 1000])
            ax.set_yticklabels(['0.1', '1', '10', '100', '1000'])
            ax.minorticks_off()
            yt_fn = None
        else:
            ax.set_yscale('log')
            ax.set_ylim(0.018, 8.4)
            ax.set_yticks([0.03, 0.1, 0.3, 1, 3])
            ax.set_yticklabels(['0.03', '0.1', '0.3', '1', '3'])
            ax.minorticks_off()
            yt_fn = None

        for g_pts, sty in zip(d['spectrum'].values(), styles):
            pts = [[p[0] / p[1], p[i + 2]] for p in g_pts]
            plot_series(ax, pts, sty, ms_scale=0.88, ytransform=yt_fn)
    save_pdf(fig, '05_thresholds')


# =========================================================================
# Figure 5: spectrum.pdf (506 x 130 bp)
# Restrained, legible (>=6.0pt) annotation for DBLP k=112 -> k=113 transition
# =========================================================================
def support_spectrum():
    fig = new_fig(506, 122)
    styles = [A, B, C, D, E]
    names = ['Amazon', 'DBLP', 'Pokec', 'LiveJournal', 'Orkut']
    handles = [make_handle(s, n) for s, n in zip(styles, names)]
    leg = fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 0.992),
                     ncol=5, fontsize=7.2, frameon=True)
    leg.get_frame().set_linewidth(0.6)

    titles = ['(a) Deep edges (%)', '(b) Active edges (%)', '(c) CSR entries read (%)']
    for i, title in enumerate(titles):
        left = 0.068 + i * 0.322
        ax = fig.add_axes([left, 0.205, 0.275, 0.565])
        style_ax(ax)
        ax.set_title(title, pad=3.2, loc='left', fontsize=8.0, color=INK)
        ax.set_xlim(-0.028, 1.045)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_xticklabels(['0', '0.25', '0.5', '0.75', '1'])
        ax.set_xlabel('Threshold / maximum coreness', labelpad=1.8, fontsize=7.3)
        if i == 0:
            ax.set_ylim(-6, 108)
            ax.set_yticks([0, 50, 100])
            yt_fn = None
        else:
            ax.set_ylim(sy(-0.12), sy(260))
            ax.set_yticks([sy(t) for t in [0, 1, 10, 100]])
            ax.set_yticklabels(['0', '1', '10', '100'])
            ax.axhspan(sy(-0.12), sy(0.5), color='#EDF2F7', alpha=0.82, zorder=0)
            ax.axhline(sy(0.5), color=SLATE, ls=':', lw=0.68, zorder=1)
            yt_fn = sy

        for g_pts, sty in zip(d['spectrum'].values(), styles):
            pts = [[p[0] / p[1], p[i + 2]] for p in g_pts]
            plot_series(ax, pts, sty, ms_scale=0.90, ytransform=yt_fn)

        if i in (1, 2):
            change = '0%→100%' if i == 1 else '100%→0%'
            ax.text(0.03, 0.98, 'DBLP k=112→113: ' + change,
                    transform=ax.transAxes, ha='left', va='top', fontsize=6.0,
                    color=RED, fontweight='bold',
                    bbox=dict(facecolor='white', edgecolor='none', pad=0.35, alpha=0.9), zorder=6)
    save_pdf(fig, 'spectrum')


# =========================================================================
# Figure 6: 06_reuse.pdf (506 x 132 bp)
# Explicit crossover rings and baseline-labeled speedup callouts (vs. B)
# =========================================================================
def weights():
    fig = new_fig(506, 132)
    handles = [
        make_handle(B, 'A: Guarded residual'),
        make_handle(C, 'B: Direct join'),
        make_handle(A, 'C: Build and open'),
        make_handle(D, 'C: Resident'),
    ]
    leg = fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 0.992),
                     ncol=4, fontsize=7.1, frameon=True)
    leg.get_frame().set_linewidth(0.6)

    titles = ['(a) Amazon 5 (s)', '(b) Pokec 8 (s)', '(c) Pokec 24 (s)']
    for i, (name, u) in enumerate(d['weights'].items()):
        left = 0.064 + i * 0.323
        ax = fig.add_axes([left, 0.20, 0.278, 0.575])
        style_ax(ax)
        ax.set_title(titles[i], pad=3.2, loc='left', fontsize=8.0, color=INK)
        ax.set_xlim(0.65, 16.35)
        ymax = 1.85 if i == 0 else 12.0
        ax.set_ylim(-0.055 * ymax, ymax)
        ax.set_xticks([1, 4, 8, 12, 16])
        ax.set_yticks([0, 0.5, 1.0, 1.5] if i == 0 else [0, 3, 6, 9, 12])
        ax.set_xlabel('Policies completed', labelpad=1.8, fontsize=7.3)

        q_a, q_b = u['q'][0], u['q'][1]
        ax.axvline(q_b, color=TEAL, ls=':', lw=0.8, alpha=0.75, zorder=1)
        c_at_qb = next(r[1] for r in u['C'] if r[0] == q_b)
        ax.scatter([q_b], [c_at_qb], facecolor='none', edgecolor=BLUE, marker='o', s=46, lw=1.1, zorder=5)
        if q_a != q_b:
            ax.axvline(q_a, color=RED, ls=':', lw=0.7, alpha=0.6, zorder=1)
            c_at_qa = next(r[1] for r in u['C'] if r[0] == q_a)
            ax.scatter([q_a], [c_at_qa], facecolor='none', edgecolor=RED, marker='o', s=42, lw=1.0, zorder=5)

        ax.text(0.03, 0.94, f'$q^*$ vs. A/B: {q_a}/{q_b}', transform=ax.transAxes,
                ha='left', va='top', fontsize=6.4, fontweight='bold', color=BLUE,
                bbox=dict(boxstyle='square,pad=0.22', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.5))

        for k, sty in [('A', B), ('B', C), ('C', A), ('C-open', D)]:
            plot_series(ax, u[k], sty, markevery=2, ms_scale=0.84)

        a_end = u['A'][-1][1]
        c_end = u['C'][-1][1]
        ratio_a = a_end / c_end
        # Unified thin caliper bracket at x=16 across all three panels
        bx = 16.02
        ax.plot([bx, bx], [c_end, a_end], color=BLUE, lw=0.85, zorder=6)
        ax.plot([bx - 0.28, bx + 0.14], [a_end, a_end], color=BLUE, lw=0.75, zorder=6)
        ax.plot([bx - 0.28, bx + 0.14], [c_end, c_end], color=BLUE, lw=0.75, zorder=6)
        ymid = 0.5 * (a_end + c_end)
        if i == 0:
            ax.annotate(f'{ratio_a:.2f}× vs. A',
                        xy=(bx, ymid), xytext=(15.05, ymid),
                        ha='right', va='center', fontsize=6.0, fontweight='bold', color=BLUE,
                        bbox=dict(boxstyle='square,pad=0.14', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.45),
                        arrowprops=dict(arrowstyle='-', color=BLUE, lw=0.65),
                        zorder=7)
        else:
            ty = 4.65 if i == 1 else 3.25
            ax.annotate(f'{ratio_a:.2f}× vs. A',
                        xy=(bx, ymid), xytext=(14.95, ty),
                        ha='right', va='center', fontsize=6.0, fontweight='bold', color=BLUE,
                        bbox=dict(boxstyle='square,pad=0.14', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.45),
                        arrowprops=dict(arrowstyle='-', color=BLUE, lw=0.65,
                                        connectionstyle='angle,angleA=0,angleB=90,rad=2'),
                        zorder=7)
    save_pdf(fig, '06_reuse')


# =========================================================================
# Supplemental protection plot: 07_protection.pdf (506 x 136 bp)
# =========================================================================
def utility():
    fig = new_fig(506, 136)
    ax1 = fig.add_axes([0.132, 0.195, 0.365, 0.585])
    ax2 = fig.add_axes([0.555, 0.195, 0.425, 0.585])
    style_ax(ax1, grid_axis='x')
    style_ax(ax2, grid_axis='x')

    ax1.set_title('(a) Agreement with singleton exposure', pad=13.5, loc='left', fontsize=8.0, color=INK)
    ax2.set_title('(b) Hidden exits prevented on the pins', pad=13.5, loc='left', fontsize=8.0, color=INK)

    n = len(d['pins'])
    ys = list(range(n - 1, -1, -1))
    labels = [r[0] for r in d['pins']]

    for idx, (label, total, extra, degree, b, h) in enumerate(d['pins']):
        y = ys[idx]
        ax1.plot([extra, total], [y, y], color='#9AA5B1', lw=1.2, zorder=2)
        ax1.scatter([total], [y], color=BLUE, marker='o', s=20, zorder=4)
        ax1.scatter([extra], [y], facecolor='white', edgecolor=RED, marker='s', s=19, lw=0.95, zorder=4)

        ax2.plot([degree, h], [y, y], color='#9AA5B1', lw=1.2, zorder=2)
        ax2.scatter([degree], [y], color=SLATE, marker='x', s=20, lw=1.1, zorder=4)
        ax2.scatter([b], [y - 0.13], facecolor='white', edgecolor=RED, marker='s', s=17, lw=0.9, zorder=4)
        ax2.scatter([h], [y + 0.13], facecolor='white', edgecolor=TEAL, marker='^', s=19, lw=0.95, zorder=4)

    ax1.set_xlim(-0.04, 1.06)
    ax1.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_xticklabels(['0', '0.25', '0.5', '0.75', '1'])
    ax1.set_yticks(ys)
    ax1.set_yticklabels(labels, fontsize=7.1)
    ax1.set_ylim(-0.6, n - 0.4)
    ax1.set_xlabel('Top-100 Jaccard overlap', labelpad=1.8, fontsize=7.3)

    ax2.set_xlim(-3, 103)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_yticks(ys)
    ax2.set_yticklabels([])
    ax2.set_ylim(-0.6, n - 0.4)
    ax2.set_xlabel('Share of all hidden exits (%)', labelpad=1.8, fontsize=7.3)

    h1 = [
        Line2D([0], [0], color='none', marker='o', ms=4.2, mfc=BLUE, mec=BLUE, label='Total exposure'),
        Line2D([0], [0], color='none', marker='s', ms=4.2, mfc='white', mec=RED, mew=0.9, label='Excess exposure'),
    ]
    h2 = [
        Line2D([0], [0], color='none', marker='x', ms=4.3, mfc=SLATE, mec=SLATE, mew=1.0, label='Degree screen'),
        Line2D([0], [0], color='none', marker='s', ms=4.1, mfc='white', mec=RED, mew=0.9, label='Excess'),
        Line2D([0], [0], color='none', marker='^', ms=4.3, mfc='white', mec=TEAL, mew=0.9, label='Hidden'),
    ]
    ax1.legend(handles=h1, loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=2, fontsize=6.5, frameon=False, handletextpad=0.25, columnspacing=0.7)
    ax2.legend(handles=h2, loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=3, fontsize=6.5, frameon=False, handletextpad=0.25, columnspacing=0.7)
    save_pdf(fig, '07_protection')


# =========================================================================
# Figure 8: 09_directed.pdf (506 x 158 bp)
# Readable (>=6.0pt) annotations, explicit baselines (vs. Union / ROLE / IMPLICIT)
# =========================================================================
def directed():
    fig = new_fig(506, 158)

    # Panel (a): Bank crossover
    ax1 = fig.add_axes([0.072, 0.19, 0.264, 0.575])
    style_ax(ax1)
    ax1.set_xscale('log')
    ax1.set_yscale('log')
    ax1.set_xlim(0.425, 119)
    ax1.set_ylim(0.28, 555)
    ax1.set_xticks([0.5, 2, 10, 50, 100])
    ax1.set_xticklabels(['0.5', '2', '10', '50', '100'])
    ax1.set_yticks([1, 10, 100])
    ax1.set_yticklabels(['1', '10', '100'])
    ax1.minorticks_off()
    ax1.axhspan(1.0, 555, color=TEAL, alpha=0.06, zorder=0)
    ax1.axhline(1.0, color=SLATE, ls='--', lw=0.85, zorder=2)
    ax1.text(0.55, 350, 'Implicit wins', ha='left', va='top', fontsize=6.2, fontweight='bold', color=TEAL)
    ax1.text(105, 0.40, 'Role wins', ha='right', va='bottom', fontsize=6.0, color=SLATE)
    for g, sty in [('otc', A), ('epinions', B)]:
        plot_series(ax1, d['cross'][g], sty, ms_scale=0.90)
        l, u = d['bracket'][g]
        cx = math.sqrt(l * u)
        ax1.scatter([cx], [1.0], facecolor='white', edgecolor=sty['color'], marker='D', s=26, lw=1.05, zorder=5)
    cx_ep = math.sqrt(d['bracket']['epinions'][0] * d['bracket']['epinions'][1])
    cx_otc = math.sqrt(d['bracket']['otc'][0] * d['bracket']['otc'][1])
    ax1.annotate(f'{cx_ep:.1f}%', xy=(cx_ep, 1.0), xytext=(1.7, 3.8),
                 fontsize=6.1, fontweight='bold', color=RED, ha='center',
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.65, shrinkB=2))
    ax1.annotate(f'{cx_otc:.1f}%', xy=(cx_otc, 1.0), xytext=(13.5, 0.37),
                 fontsize=6.1, fontweight='bold', color=BLUE, ha='center',
                 arrowprops=dict(arrowstyle='->', color=BLUE, lw=0.65, shrinkB=2))

    ax1.set_title('(a) Bank crossover', pad=15.5, loc='left', fontsize=8.0, color=INK)
    ax1.set_ylabel('Role / Implicit time', labelpad=2.0, fontsize=7.2)
    ax1.set_xlabel('Bank (% of arcs)', labelpad=1.8, fontsize=7.3)
    l1 = ax1.legend(handles=[make_handle(A, 'OTC'), make_handle(B, 'Epinions')],
                    loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=2, fontsize=6.7, frameon=True)
    l1.get_frame().set_linewidth(0.55)

    # Panel (b): Two-hop rewrite
    ax2 = fig.add_axes([0.402, 0.19, 0.264, 0.575])
    style_ax(ax2)
    ax2.set_xscale('log')
    ax2.set_yscale('log')
    ax2.set_xlim(48, 52000)
    ax2.set_ylim(1.5, 560)
    ax2.set_xticks([64, 512, 4096, 32768])
    ax2.set_xticklabels(['64', '512', '4,096', '32,768'])
    ax2.set_yticks([3, 10, 30, 100, 300])
    ax2.set_yticklabels(['3', '10', '30', '100', '300'])
    ax2.minorticks_off()
    for g, sty, sc in [('PATH-ROW', B, 0.94), ('WIDTH', C, 0.92), ('SPLIT-IMPLICIT', A, 0.84)]:
        plot_series(ax2, d['fan'][g], sty, ms_scale=sc)
    u_top = d['fan']['PATH-ROW'][-1][1]
    w_mid = d['fan']['WIDTH'][-1][1]
    s_bot = d['fan']['SPLIT-IMPLICIT'][-1][1]
    ratio_b = u_top / s_bot
    ratio_w = w_mid / s_bot
    ax2.annotate('', xy=(32768, s_bot * 1.18), xytext=(32768, u_top * 0.85),
                 arrowprops=dict(arrowstyle='<->', color=BLUE, lw=0.75))
    ax2.text(65, 390, f'At 32,768:\nWidth: {w_mid:.1f} ms\nSplit: {s_bot:.1f} ms',
             ha='left', va='top', fontsize=5.9, color=INK, linespacing=1.16,
             bbox=dict(boxstyle='square,pad=0.18', facecolor='#F8FAFC', edgecolor='#B8C2CC', lw=0.5), zorder=6)
    ax2.text(65, 58, f'{ratio_b:.0f}× vs. Union\n{ratio_w:.2f}× vs. Width', ha='left', va='top',
             fontsize=5.9, fontweight='bold', color=BLUE, linespacing=1.16,
             bbox=dict(boxstyle='square,pad=0.16', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.45), zorder=6)

    ax2.set_title('(b) Two-hop rewrite', pad=15.5, loc='left', fontsize=8.0, color=INK)
    ax2.set_ylabel('Full process (ms)', labelpad=2.0, fontsize=7.2)
    ax2.set_xlabel('Intermediate fan-out', labelpad=1.8, fontsize=7.3)
    l2 = ax2.legend(handles=[make_handle(B, 'Union'), make_handle(C, 'Width'), make_handle(A, 'Split')],
                    loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=3, fontsize=6.4, frameon=True,
                    handlelength=1.15, columnspacing=0.55)
    l2.get_frame().set_linewidth(0.55)

    # Panel (c): Epinions session + enlarged legible linear inset (>=6.0pt)
    ax3 = fig.add_axes([0.736, 0.19, 0.252, 0.575])
    style_ax(ax3)
    ax3.set_yscale('log')
    ax3.set_xlim(0.6, 16.4)
    ax3.set_ylim(0.072, 260)
    ax3.set_xticks([1, 4, 8, 12, 16])
    ax3.set_yticks([0.1, 1, 10, 100])
    ax3.set_yticklabels(['0.1', '1', '10', '100'])
    ax3.minorticks_off()
    for g, sty in [('ROLE', B), ('IMPLICIT', C), ('SAVE-IMPLICIT', A)]:
        plot_series(ax3, d['session'][g], sty, markevery=2, ms_scale=0.84)
    r_top = d['session']['ROLE'][-1][1]
    imp_end = d['session']['IMPLICIT'][-1][1]
    idx_end = d['session']['SAVE-IMPLICIT'][-1][1]
    ratio_imp = imp_end / idx_end
    ax3.text(0.04, 0.95, 'Index payback:\nvs. Implicit: 1 cold / 9 comp.\nvs. all cold: req. 3',
             transform=ax3.transAxes, ha='left', va='top', fontsize=5.8, color=INK, linespacing=1.16,
             bbox=dict(boxstyle='square,pad=0.2', facecolor='white', edgecolor=SLATE, lw=0.45), zorder=6)

    ax3.text(15.6, 2.4, f'{ratio_imp:.2f}× vs. Implicit',
             ha='right', va='center', fontsize=6.0, color=BLUE, fontweight='bold',
             bbox=dict(boxstyle='square,pad=0.14', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.45))
 
    ax3.set_title('(c) Epinions session', pad=15.5, loc='left', fontsize=8.0, color=INK)
    ax3.set_ylabel('Cumulative time (s)', labelpad=2.0, fontsize=7.2)
    ax3.set_xlabel('Requests completed', labelpad=1.8, fontsize=7.3)
    l3 = ax3.legend(handles=[make_handle(B, 'Role'), make_handle(C, 'Implicit'), make_handle(A, 'Index')],
                    loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=3, fontsize=6.3, frameon=True,
                    handlelength=1.1, columnspacing=0.5)
    l3.get_frame().set_linewidth(0.55)

    save_pdf(fig, '09_directed')


if __name__ == '__main__':
    for make in [stress, capacity, spectrum, support_spectrum, weights, utility, directed]:
        make()
