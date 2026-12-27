"""Rebuild supports.json from ordered replay records and representation controls
in sampling/, and render Figures 3 and 4 as vector PDFs using Matplotlib."""
from pathlib import Path
import csv, json, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from draw import BLUE, RED, TEAL, GOLD, PURPLE, SLATE, INK, A, B, C, D, E, new_fig, style_ax, save_pdf

root = Path(__file__).resolve().parent
data = root / 'supports.json'


def prepare(src):
    dig = {}
    def read(name):
        p = (src / 'results/processed' if name == 'V' else src / 'reference') / (name + '.csv')
        dig[name] = hashlib.sha256(p.read_bytes()).hexdigest()
        return list(csv.DictReader(p.open()))
    v = read('V')
    seeds = {z['case']: [float(z[t]) for t in ['disc', 'recall']] for z in v if z['method'] == 'seedonly'}
    for z in read('B_scores'):
        if z['method'] == 'seedonly':
            assert seeds[z['case']] == [float(z[t]) for t in ('disc', 'recall')]
    lj = [{k: float(z[k]) for k in ('pct', 'cost', 'recall', 'disc', 'hL1', 'below', 'trials', 'q')}
          for z in v if z['case'] == 'livejournal8' and z['method'] in ('seedonly', 'control')]
    assert [r['pct'] for r in lj] == [-1, 1, 10, 50, 100]
    cells = read('D_cells')
    st = next(r for r in read('D_struct') if r['case'] == 'amazon5_mix')
    am = []
    for rule in ('P', 'C0', 'G', 'X'):
        r = next(z for z in cells if (z['case'], z['rule'], z['rep'], z['exe']) == ('amazon5_mix', rule, 'C', 'J'))
        assert r['scheduled'] == st[rule + '_scheduled'] and r['active'] == '1024' and r['size'] == '2048'
        am.append([int(r['scheduled']), float(r['wall']), int(r['acted'])])
    gaps = read('D_gaps')
    gap = {}
    for rule in ('P', 'X'):
        rows = [r for r in gaps if r['rule'] == rule]
        assert len({(r['case'], r['rep']) for r in rows}) == len(rows) == 14
        gap[rule] = [sum(int(r[key + '_within10']) for r in rows) for key in ['wall', 'service', 'joint']]
    return dict(seeds=seeds, lj=lj, am=am, gap=gap, sources=dig)


data.write_text(json.dumps(prepare(root.parent / 'sampling'), indent=2) + '\n')
v = json.loads(data.read_text())


# =========================================================================
# Figure 4: screening.pdf (506 x 119 bp)
# =========================================================================
def screen():
    fig = new_fig(506, 119)

    ax1 = fig.add_axes([0.125, 0.215, 0.260, 0.565])
    style_ax(ax1, grid_axis='x')
    cases = [
        ('astro10', 'AstroPh 10'), ('amazon5', 'Amazon 5'), ('dblp10', 'DBLP 10'),
        ('pokec8', 'Pokec 8'), ('pokec24', 'Pokec 24'), ('livejournal8', 'LiveJournal 8')
    ]
    ys = list(range(len(cases) - 1, -1, -1))
    for i, (k, l) in enumerate(cases):
        cov, rec = v['seeds'][k]
        y = ys[i]
        ax1.scatter([rec * 100], [y], facecolor='white', edgecolor=RED, marker='s', s=20, lw=1.0, zorder=4)
        ax1.scatter([cov * 100], [y], facecolor=TEAL, edgecolor=TEAL, marker='o', s=20, lw=0.8, zorder=4)
        if i == 5:
            ax1.text(rec * 100 + 3.2, y, '44/100', ha='left', va='center',
                     fontsize=6.0, fontweight='bold', color=RED, zorder=5,
                     bbox=dict(boxstyle='square,pad=0.06', fc='white', ec='none', alpha=0.88))
            ax1.text(cov * 100 - 3.2, y, '98.6%', ha='right', va='center',
                     fontsize=6.0, fontweight='bold', color=TEAL, zorder=5,
                     bbox=dict(boxstyle='square,pad=0.06', fc='white', ec='none', alpha=0.88))

    ax1.set_xlim(36, 104)
    ax1.set_xticks([40, 60, 80, 100])
    ax1.set_yticks(ys)
    ax1.set_yticklabels([c[1] for c in cases], fontsize=6.8)
    ax1.get_yticklabels()[-1].set_fontweight('bold')
    ax1.set_ylim(-0.6, len(cases) - 0.4)
    ax1.set_xlabel('Rate (%)', labelpad=1.6, fontsize=7.3)
    ax1.set_title('(a) First joint deficits', pad=13.5, loc='left', fontsize=8.0, color=INK)
    h1 = [
        Line2D([0], [0], color='none', marker='o', ms=4.0, mfc=TEAL, mec=TEAL, label='Hidden coverage'),
        Line2D([0], [0], color='none', marker='s', ms=4.0, mfc='white', mec=RED, mew=0.95, label='Top-100 recall'),
    ]
    ax1.legend(handles=h1, loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=2,
               fontsize=6.3, frameon=False, handletextpad=0.2, columnspacing=0.6)

    ax2 = fig.add_axes([0.455, 0.215, 0.245, 0.565])
    style_ax(ax2)
    ax2.axhspan(85, 108, color=TEAL, alpha=0.07, zorder=0)
    traj_x = [r['cost'] for r in v['lj'][1:]]
    traj_y = [r['recall'] * 100 for r in v['lj'][1:]]
    ax2.plot(traj_x, traj_y, color=SLATE, ls='--', lw=0.9, zorder=2)

    styles_lj = [B, E, D, A, C]
    labels_lj = ['Screen', '1%', '10%', '50%', 'All']
    offsets = [(6, 0), (6, -1), (6, -2), (-6, 3), (-6, -2)]
    aligns = ['left', 'left', 'left', 'right', 'right']
    for i, (r, sty, lab) in enumerate(zip(v['lj'], styles_lj, labels_lj)):
        x, y = r['cost'], r['recall'] * 100
        ax2.scatter([x], [y], facecolor=sty['mfc'], edgecolor=sty['mec'],
                    marker=sty['marker'], s=24, lw=1.0, zorder=4)
        ax2.annotate(lab, xy=(x, y), xytext=offsets[i], textcoords='offset points',
                     ha=aligns[i], va='center', fontsize=6.6, fontweight='bold',
                     color=sty['color'] if i != 2 else INK)

    ax2.set_xlim(488, 772)
    ax2.set_ylim(0, 108)
    ax2.set_xticks([500, 575, 650, 725])
    ax2.set_yticks([0, 25, 50, 75, 100])
    ax2.set_ylabel('Top-100 recall (%)', labelpad=1.8, fontsize=7.2)
    ax2.set_xlabel('Marginal time (ms)', labelpad=1.6, fontsize=7.3)
    ax2.set_title('(b) LiveJournal 8 recall', pad=13.5, loc='left', fontsize=8.0, color=INK)

    ax3 = fig.add_axes([0.768, 0.215, 0.220, 0.565])
    style_ax(ax3, grid_axis='x')
    ys3 = list(range(4, -1, -1))
    bar_cols = [RED, PURPLE, GOLD, BLUE, TEAL]
    bar_hatches = ['//', '..', 'xx', '\\\\', '']
    for i, (r, lab) in enumerate(zip(v['lj'], labels_lj)):
        val = 100.0 * r['hL1']
        y = ys3[i]
        if val > 0.05:
            ax3.barh(y, val, height=0.56, color=bar_cols[i], alpha=0.84,
                     hatch=bar_hatches[i], edgecolor=INK, lw=0.5, zorder=3)
            tx = val + 1.1
        else:
            ax3.scatter([0.0], [y], facecolor=TEAL, edgecolor=INK, marker='o', s=20, lw=0.6, zorder=5, clip_on=False)
            tx = 2.2
        ax3.text(tx, y, f'{val:.1f}%', ha='left', va='center',
                 fontsize=6.5, fontweight='bold' if i == 4 else 'normal',
                 color=TEAL if i == 4 else INK)

    ax3.set_xlim(0, 35)
    ax3.set_xticks([0, 10, 20, 30])
    ax3.set_yticks(ys3)
    ax3.set_yticklabels(labels_lj, fontsize=6.9)
    ax3.tick_params(axis='y', pad=5.0)
    ax3.get_yticklabels()[-1].set_fontweight('bold')
    ax3.get_yticklabels()[-1].set_color(TEAL)
    ax3.set_ylim(-0.6, 4.6)
    ax3.set_xlabel('Abs. error / mass (%)', labelpad=1.6, fontsize=7.2)
    ax3.set_title('(c) Hidden count error', pad=13.5, loc='left', fontsize=8.0, color=INK)

    save_pdf(fig, 'screening')


# =========================================================================
# Figure 3: attribution.pdf (506 x 113 bp)
# =========================================================================
def attribution():
    fig = new_fig(506, 113)
    stages = ['Raw', 'Corona', '+ Silent stars', '+ Active tests']
    bar_cols = [RED, PURPLE, GOLD, BLUE]
    bar_hatches = ['//', '..', 'xx', '']
    ys = [3, 2, 1, 0]

    # Panel (a): Scheduled branches (Amazon 5, log scale)
    ax1 = fig.add_axes([0.132, 0.22, 0.262, 0.575])
    style_ax(ax1, grid_axis='x')
    ax1.set_xscale('log')
    vals_a = [r[0] for r in v['am']]
    for i, val in enumerate(vals_a):
        y = ys[i]
        ax1.barh(y, val, height=0.55, color=bar_cols[i], alpha=0.92 if i == 3 else 0.82,
                 hatch=bar_hatches[i], edgecolor=INK, lw=0.52, zorder=3)
        ax1.text(val * 1.5, y, f'{val:,}', ha='left', va='center',
                 fontsize=6.3, fontweight='bold' if i == 3 else 'normal',
                 color=BLUE if i == 3 else INK)
    red_factor = vals_a[0] // vals_a[3]
    ax1.text(3.8e5, 0.0, f'{red_factor:,}× branch\nreduction', ha='center', va='center',
             fontsize=6.0, fontweight='bold', color=BLUE, linespacing=1.08,
             bbox=dict(boxstyle='square,pad=0.18', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.55))

    ax1.set_xlim(1, 1.5e9)
    ax1.set_xticks([1, 1e3, 1e6])
    ax1.set_xticklabels(['1', '1,000', '$10^6$'])
    ax1.minorticks_off()
    ax1.set_yticks(ys)
    ax1.set_yticklabels(stages, fontsize=6.9)
    ax1.get_yticklabels()[-1].set_fontweight('bold')
    ax1.get_yticklabels()[-1].set_color(BLUE)
    ax1.set_ylim(-0.65, 3.65)
    ax1.set_xlabel('Scheduled branches (log)', labelpad=1.6, fontsize=7.2)
    ax1.set_title('(a) Scheduled branches', pad=6.0, loc='left', fontsize=8.0, color=INK)

    # Panel (b): Process time (ms)
    ax2 = fig.add_axes([0.422, 0.22, 0.220, 0.575])
    style_ax(ax2, grid_axis='x')
    vals_b = [r[1] for r in v['am']]
    for i, val in enumerate(vals_b):
        y = ys[i]
        ax2.barh(y, val, height=0.55, color=bar_cols[i], alpha=0.92 if i == 3 else 0.82,
                 hatch=bar_hatches[i], edgecolor=INK, lw=0.52, zorder=3)
        ax2.text(val + 5.5, y, f'{val:.1f}', ha='left', va='center',
                 fontsize=6.3, fontweight='bold' if i == 3 else 'normal',
                 color=BLUE if i == 3 else INK)
    spd = vals_b[0] / vals_b[3]
    ax2.text(194, 0.0, f'{spd:.1f}× faster', ha='center', va='center',
             fontsize=6.2, fontweight='bold', color=BLUE,
             bbox=dict(boxstyle='square,pad=0.2', facecolor='#F0F5FB', edgecolor=BLUE, lw=0.55))

    ax2.set_xlim(0, 260)
    ax2.set_xticks([0, 100, 200])
    ax2.set_yticks(ys)
    ax2.set_yticklabels([])
    ax2.set_ylim(-0.65, 3.65)
    ax2.set_xlabel('Process time (ms)', labelpad=1.6, fontsize=7.2)
    ax2.set_title('(b) Process time', pad=6.0, loc='left', fontsize=8.0, color=INK)

    # Panel (c): Pairs within 1.10x
    ax3 = fig.add_axes([0.768, 0.22, 0.222, 0.575])
    style_ax(ax3, grid_axis='x')
    metrics = ['End to end', 'Profile+query', 'Joint loop']
    ys3 = [2, 1, 0]
    for i, m in enumerate(metrics):
        a, b = v['gap']['P'][i], v['gap']['X'][i]
        y = ys3[i]
        ax3.barh(y, b - a, left=a, height=0.34, color=BLUE, alpha=0.16, edgecolor='none', zorder=2)
        ax3.annotate('', xy=(b - 0.35, y), xytext=(a + 0.35, y),
                     arrowprops=dict(arrowstyle='->', color=BLUE, lw=1.15), zorder=3)
        ax3.scatter([a], [y], facecolor='white', edgecolor=RED, marker='s', s=21, lw=1.0, zorder=4)
        ax3.scatter([b], [y], facecolor=BLUE, edgecolor=BLUE, marker='o', s=22, lw=0.8, zorder=4)
        ax3.text(14.4, y, f'{a}→{b}', ha='left', va='center', fontsize=6.4, fontweight='bold', color=BLUE)

    ax3.set_xlim(0, 17.6)
    ax3.set_xticks([0, 4, 8, 12, 14])
    ax3.set_yticks(ys3)
    ax3.set_yticklabels(metrics, fontsize=6.7)
    ax3.set_ylim(-0.6, 2.6)
    ax3.set_xlabel('Bank–layout cells within 10% (of 14)', labelpad=1.6, fontsize=6.7)
    ax3.set_title('(c) Within 1.10×', pad=15.0, loc='left', fontsize=8.0, color=INK)
    h3 = [
        Line2D([0], [0], color='none', marker='s', ms=3.8, mfc='white', mec=RED, mew=0.95, label='Raw'),
        Line2D([0], [0], color='none', marker='o', ms=3.8, mfc=BLUE, mec=BLUE, label='Full cert.'),
    ]
    ax3.legend(handles=h3, loc='lower left', bbox_to_anchor=(0.0, 1.01), ncol=2,
               fontsize=6.2, frameon=False, handletextpad=0.2, columnspacing=0.6)

    save_pdf(fig, 'attribution')


screen()
attribution()
