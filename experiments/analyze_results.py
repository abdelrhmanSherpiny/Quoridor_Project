"""Generate descriptive statistics and publication-ready figures from final CSVs.

Run from repository root: python -m experiments.analyze_results --update-readme
No AI matches are started. Pilot/smoke-test CSVs are intentionally excluded.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SERIES = {
    'easy_vs_medium': ('Easy vs Medium', 'medium', 'easy'),
    'easy_vs_hard': ('Hard vs Greedy', 'hard', 'easy'),
    'medium_vs_hard': ('Hard vs Medium', 'hard', 'medium'),
    'hard_vs_random': ('Hard vs Random', 'hard', 'random'),
}
DISPLAY = {'easy': 'Easy (Greedy)', 'medium': 'Medium', 'hard': 'Hard', 'random': 'Random'}
OPPONENTS = ['Greedy', 'Medium', 'Random']
NAVY, BLUE, TEAL, AMBER, GRAY = '#15283E', '#2463A0', '#00847E', '#B36B14', '#A5AFBC'
INK, MUTED, GRID = '#20334A', '#586779', '#DFE6EE'
BEGIN = '<!-- BEGIN GENERATED EXPERIMENT FIGURES -->'
END = '<!-- END GENERATED EXPERIMENT FIGURES -->'


def load_data(folder: Path):
    parts = []
    for name, (_, a, b) in SERIES.items():
        frame = pd.read_csv(folder / f'{name}.csv')
        if len(frame) != 50 or set(frame['series']) != {name}:
            raise ValueError(f'{name}: expected 50 rows from the final series only')
        if frame['game'].duplicated().any() or set(frame['game']) != set(range(1, 51)):
            raise ValueError(f'{name}: duplicate or missing game numbers')
        expected = [(a, b) if i % 2 else (b, a) for i in range(1, 51)]
        actual = list(zip(frame.sort_values('game').p0_agent, frame.sort_values('game').p1_agent))
        # Either starting orientation is acceptable, but alternate and balance sides.
        if actual != expected and actual != [(y, x) for x, y in expected]:
            raise ValueError(f'{name}: unexpected agents or side assignment')
        if not set(frame.winner_agent.dropna()).issubset({a, b}):
            raise ValueError(f'{name}: unexpected winner')
        for row in frame.itertuples():
            if pd.isna(row.winner_agent):
                if not bool(row.draw):
                    raise ValueError(f'{name}: missing winner in non-draw')
            elif bool(row.draw) or row.winner_side not in (0, 1) or row.winner_agent != (row.p0_agent, row.p1_agent)[int(row.winner_side)]:
                raise ValueError(f'{name}: inconsistent winner/side')
            expected_moves = ((row.plies + 1)//2 if row.p0_agent == 'hard' else row.plies//2 if row.p1_agent == 'hard' else 0)
            if row.hard_moves != expected_moves or not 0 <= row.hard_timeout_moves <= row.hard_moves or not 0 <= row.hard_over_2s_moves <= row.hard_moves:
                raise ValueError(f'{name}: inconsistent Hard move counters')
        parts.append(frame)
    games = pd.concat(parts, ignore_index=True)
    pruning = pd.read_csv(folder / 'pruning.csv')
    if len(pruning) < 20 or pruning.position.duplicated().any() or pruning.depth.nunique() != 1:
        raise ValueError('Pruning requires at least 20 distinct position IDs and one depth')
    if not (pruning.minimax_score == pruning.alpha_beta_score).all():
        raise ValueError('Minimax/Alpha-beta score mismatch')
    if (pruning[['minimax_nodes','alpha_beta_nodes','minimax_time_sec','alpha_beta_time_sec']] <= 0).any().any():
        raise ValueError('Nonpositive pruning measurements')
    return games, pruning


def summarize(games, pruning):
    matchup_rows, hard_rows = [], []
    for name, (label, a, b) in SERIES.items():
        d = games[games.series == name]
        wins = int(d.winner_agent.eq(a).sum())
        losses = int(d.winner_agent.eq(b).sum())
        p0 = d[d.p0_agent == a]; p1 = d[d.p1_agent == a]
        matchup_rows.append(dict(series=name, matchup=label, focal_agent=DISPLAY[a], opponent=DISPLAY[b], games=len(d), wins=wins, losses=losses, draws=len(d)-wins-losses, win_rate_pct=100*wins/len(d), p0_games=len(p0), p0_wins=int(p0.winner_agent.eq(a).sum()), p1_games=len(p1), p1_wins=int(p1.winner_agent.eq(a).sum()), mean_plies=d.plies.mean(), median_plies=d.plies.median(), sd_plies=d.plies.std(), min_plies=d.plies.min(), max_plies=d.plies.max(), distinct_ply_counts=d.plies.nunique(), mean_duration_sec=d.duration_sec.mean(), total_duration_sec=d.duration_sec.sum()))
        if a == 'hard':
            hard_rows.append(hard_summary(d, {'easy':'Greedy','medium':'Medium','random':'Random'}[b]))
    hard_rows.append(hard_summary(games[games.hard_moves > 0], 'Overall'))
    p = dict(positions=len(pruning), depth=int(pruning.depth.iloc[0]), average_minimax_nodes=pruning.minimax_nodes.mean(), average_alpha_beta_nodes=pruning.alpha_beta_nodes.mean(), aggregate_node_reduction_pct=100*(1-pruning.alpha_beta_nodes.sum()/pruning.minimax_nodes.sum()), mean_position_reduction_pct=(100*(1-pruning.alpha_beta_nodes/pruning.minimax_nodes)).mean(), average_minimax_sec=pruning.minimax_time_sec.mean(), average_alpha_beta_sec=pruning.alpha_beta_time_sec.mean(), aggregate_speedup=pruning.minimax_time_sec.sum()/pruning.alpha_beta_time_sec.sum(), scores_matched=int(pruning.minimax_score.eq(pruning.alpha_beta_score).sum()))
    return pd.DataFrame(matchup_rows), pd.DataFrame(hard_rows), p


def hard_summary(d, label):
    moves = int(d.hard_moves.sum())
    return dict(opponent=label, games=len(d), moves=moves, depth_sum=int(d.hard_depth_sum.sum()), weighted_avg_depth=d.hard_depth_sum.sum()/moves, max_recorded_move_sec=d.hard_max_move_sec.max(), over_2s_moves=int(d.hard_over_2s_moves.sum()), interrupted_iterations_moves=int(d.hard_timeout_moves.sum()))


def setup_style():
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'axes.titlesize':16, 'axes.titleweight':'bold', 'axes.labelsize':11, 'axes.labelcolor':INK, 'text.color':INK, 'xtick.color':MUTED, 'ytick.color':MUTED, 'axes.edgecolor':GRID, 'axes.spines.top':False, 'axes.spines.right':False, 'figure.facecolor':'white', 'axes.facecolor':'white', 'grid.color':GRID, 'grid.alpha':0.8, 'axes.axisbelow':True, 'svg.fonttype':'none', 'savefig.facecolor':'white'})


def figure(title, subtitle, size=(9.5, 4.8)):
    fig, ax = plt.subplots(figsize=size)
    fig.subplots_adjust(left=.13, right=.94, bottom=.17, top=.77)
    fig.text(.06,.945,title,fontsize=19,fontweight='bold',color=NAVY,va='top')
    fig.text(.06,.86,subtitle,fontsize=10,color=MUTED,va='top')
    return fig, ax


def save(fig, folder, name):
    for ext in ('png', 'svg'):
        fig.savefig(folder / f'{name}.{ext}', dpi=240, bbox_inches='tight', pad_inches=.18)
    plt.close(fig)


def charts(games, pruning, matchups, hard, p, folder):
    setup_style()
    # Full game counts including draws, rather than just wins by the stronger agent.
    fig, ax = figure('Tournament outcomes', '200 games • 50 per matchup • 25 on each side', (10,4.8))
    fig.subplots_adjust(left=.25,right=.94,bottom=.21,top=.75)
    y = np.arange(len(matchups))
    wins = matchups.win_rate_pct.to_numpy(); losses = 100*matchups.losses/matchups.games; draws = 100*matchups.draws/matchups.games
    ax.barh(y,wins,color=TEAL,height=.55,label='Focal AI wins')
    ax.barh(y,losses,left=wins,color=AMBER,height=.55,label='Opponent wins')
    ax.barh(y,draws,left=wins+losses,color=GRAY,height=.55,label='Draws')
    for i,r in enumerate(matchups.itertuples()):
        if r.win_rate_pct >= 20:
            ax.text(r.win_rate_pct/2,i,f'{r.focal_agent}: {r.wins}/{r.games} ({r.win_rate_pct:.0f}%)',ha='center',va='center',color='white',fontweight='bold')
        else:
            ax.text(r.win_rate_pct+1,i,f'{r.wins}/{r.games}',va='center')
        target = {'easy_vs_hard':70,'hard_vs_random':90}.get(r.series)
        if target is not None:
            ax.vlines(target,i-.34,i+.34,color=NAVY,linewidth=2.4,linestyle='--')
            ax.text(target,i-.36,f'{target}% target',ha='center',va='bottom',fontsize=8,color=NAVY)
    ax.set_yticks(y,matchups.matchup); ax.invert_yaxis(); ax.set_xlim(0,100); ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.set_xlabel('Share of all games'); ax.grid(axis='x'); ax.legend(loc='upper center',bbox_to_anchor=(.5,-.23),ncol=3,frameon=False,fontsize=9)
    save(fig,folder,'01_win_rates')

    fig, ax = figure('Match length distribution', 'Each point is one game; boxes show median and interquartile range.', (10,5))
    labels=matchups.matchup.tolist(); arrays=[games.loc[games.series.eq(s),'plies'].to_numpy() for s in SERIES]
    bp=ax.boxplot(arrays,positions=np.arange(4),widths=.48,patch_artist=True,showfliers=False,medianprops={'color':NAVY,'linewidth':2},boxprops={'facecolor':'#DCEAF5','edgecolor':BLUE},whiskerprops={'color':BLUE},capprops={'color':BLUE})
    rng=np.random.default_rng(42)
    for i,values in enumerate(arrays):
        ax.scatter(i+rng.uniform(-.17,.17,len(values)),values,s=17,alpha=.40,color=TEAL,zorder=3,edgecolors='none')
        ax.text(i,max(values)+2.4,f'Mean {values.mean():.1f}',ha='center',fontsize=9,color=NAVY,fontweight='bold')
    ax.set_xticks(range(4),labels); ax.set_ylabel('Plies (individual player turns)'); ax.set_ylim(0,max(max(a) for a in arrays)+10); ax.grid(axis='y')
    save(fig,folder,'02_match_length')

    fig,ax=figure('Hard AI: completed search depth','Move-weighted means; dots show per-game mean depth (50 games per opponent).')
    h=hard[hard.opponent!='Overall']; x=np.arange(3)
    ax.bar(x,h.weighted_avg_depth,color=[BLUE,TEAL,BLUE],width=.55,alpha=.88)
    for i, name in enumerate(['easy_vs_hard','medium_vs_hard','hard_vs_random']):
        d=games[games.series==name]; v=d.hard_depth_sum/d.hard_moves
        ax.scatter(i+rng.uniform(-.16,.16,len(v)),v,s=14,color=NAVY,alpha=.30,edgecolors='none',zorder=3)
        ax.text(i,h.weighted_avg_depth.iloc[i]+.18,f'{h.weighted_avg_depth.iloc[i]:.3f}',ha='center',fontweight='bold',bbox={'facecolor':'white','edgecolor':'none','alpha':.85,'pad':2},zorder=4)
    overall=hard.iloc[-1].weighted_avg_depth; ax.axhline(overall,color=AMBER,linestyle='--',linewidth=1.7,label=f'Overall move-weighted mean: {overall:.3f}')
    ax.set_xticks(x,h.opponent); ax.set_ylabel('Search depth (plies)'); ax.set_ylim(bottom=0); ax.grid(axis='y'); ax.legend(frameon=False,loc='upper left',fontsize=9)
    save(fig,folder,'03_search_depth')

    fig,ax=figure('Hard AI: deadline compliance','Each point is the maximum Hard move time recorded in one game; not a per-move distribution.')
    h=hard[hard.opponent!='Overall']; x=np.arange(3)
    for i,name in enumerate(['easy_vs_hard','medium_vs_hard','hard_vs_random']):
        values=games.loc[games.series.eq(name),'hard_max_move_sec'].to_numpy()
        ax.scatter(i+rng.uniform(-.17,.17,len(values)),values,color=TEAL,alpha=.5,s=22,edgecolors='none')
        ax.scatter(i,max(values),marker='D',color=NAVY,s=38,zorder=4)
        ax.annotate(f'{max(values):.4f} s',(i,max(values)),xytext=(0,12),textcoords='offset points',ha='center',fontweight='bold',fontsize=9)
    ax.axhline(2,color=AMBER,linestyle='--',linewidth=2,label='2.000 s deadline')
    ax.set_xticks(x,h.opponent); ax.set_ylabel('Maximum move duration per game (s)'); ax.set_ylim(min(1.90,games.loc[games.hard_moves>0,'hard_max_move_sec'].min()-.01),max(2.015,hard.max_recorded_move_sec.max()+.02)); ax.grid(axis='y'); ax.legend(loc='upper left',frameon=False,fontsize=9)
    fig.text(.13,.045,f"{int(hard.iloc[-1].moves):,} Hard moves • {int(hard.iloc[-1].over_2s_moves)} recorded deadline violations",color=MUTED,fontsize=10)
    save(fig,folder,'04_deadline_compliance')

    fig,ax=figure('Alpha-beta: search nodes by position',f"{p['positions']} reachable positions • full-width depth {p['depth']} • all evaluation scores matched",(10,5))
    x=pruning.position.to_numpy(); ax.plot(x,pruning.minimax_nodes,marker='o',markersize=4,color=BLUE,linewidth=2,label='Plain Minimax'); ax.plot(x,pruning.alpha_beta_nodes,marker='o',markersize=4,color=TEAL,linewidth=2,label='Alpha-beta')
    ax.set_xticks(x); ax.set_xlabel('Position ID'); ax.set_ylabel('Nodes visited'); ax.set_ylim(bottom=0); ax.grid(axis='y'); ax.legend(frameon=False,loc='upper right')
    save(fig,folder,'05_pruning_by_position')

    fig,ax=figure('Alpha-beta: average search work',f"Same depth, evaluation, action order and candidate validation • {p['aggregate_node_reduction_pct']:.2f}% fewer nodes")
    vals=[p['average_minimax_nodes'],p['average_alpha_beta_nodes']]; bars=ax.barh([0,1],vals,color=[BLUE,TEAL],height=.5)
    ax.set_yticks([0,1],['Plain Minimax','Alpha-beta']); ax.invert_yaxis(); ax.set_xlabel('Average nodes per search'); ax.set_xlim(0,max(vals)*1.23); ax.grid(axis='x')
    for bar,val in zip(bars,vals): ax.text(val+max(vals)*.02,bar.get_y()+bar.get_height()/2,f'{val:,.1f}',va='center',fontweight='bold')
    save(fig,folder,'06_pruning_average_nodes')

    fig,ax=figure('Alpha-beta: average execution time',f"Controlled depth-{p['depth']} comparison • {p['aggregate_speedup']:.2f}× speedup (ratio of mean times)")
    vals=[p['average_minimax_sec']*1000,p['average_alpha_beta_sec']*1000]; bars=ax.barh([0,1],vals,color=[BLUE,TEAL],height=.5)
    ax.set_yticks([0,1],['Plain Minimax','Alpha-beta']); ax.invert_yaxis(); ax.set_xlabel('Average time per search (ms)'); ax.set_xlim(0,max(vals)*1.25); ax.grid(axis='x')
    for bar,val in zip(bars,vals): ax.text(val+max(vals)*.02,bar.get_y()+bar.get_height()/2,f'{val:,.2f} ms',va='center',fontweight='bold')
    save(fig,folder,'07_pruning_average_time')


def export_tables(matchups, hard, p, folder):
    matchups.to_csv(folder/'matchup_summary.csv',index=False,float_format='%.6f')
    hard.to_csv(folder/'hard_summary.csv',index=False,float_format='%.6f')
    pd.DataFrame([p]).to_csv(folder/'pruning_summary.csv',index=False,float_format='%.6f')
    lines=['# Statistical summary — final experiments','', 'Source: four final 50-game tournament CSVs and pruning.csv. Pilot and smoke-test data excluded.','', '| Matchup | Focal AI wins | Losses | Draws | Mean plies | Median plies | SD plies | Min–max plies |', '|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in matchups.itertuples():
        lines.append(f'| {r.matchup} | {r.wins}/{r.games} | {r.losses} | {r.draws} | {r.mean_plies:.2f} | {r.median_plies:.1f} | {r.sd_plies:.2f} | {r.min_plies}–{r.max_plies} |')
    lines+=['','| Hard opponent | Moves | Move-weighted mean depth | Max recorded move (s) | Over 2s |', '|---|---:|---:|---:|---:|']
    for r in hard.itertuples(): lines.append(f'| {r.opponent} | {r.moves:,} | {r.weighted_avg_depth:.3f} | {r.max_recorded_move_sec:.4f} | {r.over_2s_moves} |')
    lines+=['',f"Pruning: {p['positions']} positions at depth {p['depth']}; average nodes {p['average_minimax_nodes']:,.2f} → {p['average_alpha_beta_nodes']:,.2f}; aggregate node reduction {p['aggregate_node_reduction_pct']:.2f}%; mean search times {p['average_minimax_sec']:.6f} s → {p['average_alpha_beta_sec']:.6f} s; speedup {p['aggregate_speedup']:.2f}×; {p['scores_matched']}/{p['positions']} matching scores.", '', '## Interpretation and limitations', '', '- Win rates include all games; capped draws, if present, remain in the denominator. Side-specific counts are in matchup_summary.csv.', '- Hard depth is weighted by the number of Hard moves, not by game or series. The deadline chart uses per-game maxima, because per-move times are not logged.', '- Pruning reduction is computed from total nodes (equivalent to the ratio of mean nodes), and speedup from total times; these are not the arithmetic means of per-position ratios.', '- Repeated game lengths and deterministic strategies limit independence. No inferential tests, confidence intervals or claims of universal strength are made.', '- All recorded pruning positions have player index 0 to move in the submitted dataset; this limits generalization.', '- Pathfinding timing was a separate console-only development benchmark and is not included in these CSV-derived figures. The README records it separately.', '']
    (folder/'statistics_summary.md').write_text('\n'.join(lines),encoding='utf-8')


def readme_block():
    return f'''{BEGIN}
### Experiment visualizations

Generated directly from the final CSV results using Pandas, NumPy and Matplotlib. Pilot and smoke-test data are excluded.

![Tournament win rates across four matchups](assets/statistics/01_win_rates.png)

![Hard AI weighted search depth by opponent](assets/statistics/03_search_depth.png)

![Average minimax and alpha-beta node counts](assets/statistics/06_pruning_average_nodes.png)

![Average minimax and alpha-beta search times](assets/statistics/07_pruning_average_time.png)

<details>
<summary>Additional statistical plots: match length, deadline compliance and per-position pruning</summary>

![Game length distribution](assets/statistics/02_match_length.png)

![Hard AI maximum move time per game](assets/statistics/04_deadline_compliance.png)

![Nodes searched on each pruning position](assets/statistics/05_pruning_by_position.png)

</details>

[Statistical summary](experiments/results/statistics/statistics_summary.md) · [Matchup CSV](experiments/results/statistics/matchup_summary.csv) · [Hard CSV](experiments/results/statistics/hard_summary.csv) · [Pruning CSV](experiments/results/statistics/pruning_summary.csv)

Regenerate the figures and tables without rerunning any AI games:

```bash
python -m pip install -r requirements-analysis.txt
python -m experiments.analyze_results --update-readme
```

{END}'''


def update_readme(path):
    text=path.read_text(encoding='utf-8'); block=readme_block()
    if BEGIN in text or END in text:
        if text.count(BEGIN)!=1 or text.count(END)!=1 or text.index(BEGIN)>text.index(END):
            raise ValueError('README generated-section markers are inconsistent')
        text=re.sub(re.escape(BEGIN)+r'.*?'+re.escape(END),lambda _:block,text,flags=re.S)
    else:
        anchor='### Reproduce the experiments'
        if anchor in text: text=text.replace(anchor,block+'\n\n'+anchor,1)
        else: text=text.rstrip()+'\n\n'+block+'\n'
    # Reveal only screenshots that actually exist; preserve other README edits.
    def uncomment(m):
        return m.group(1) if (path.parent/m.group(2)).is_file() else m.group(0)
    text=re.sub(r'<!--\s*(!\[[^\n]*?\]\((assets/screenshots/[^\n)]+)\))\s*-->',uncomment,text)
    path.write_text(text,encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results',type=Path,default=ROOT/'experiments/results')
    parser.add_argument('--figures',type=Path,default=ROOT/'assets/statistics')
    parser.add_argument('--tables',type=Path,default=ROOT/'experiments/results/statistics')
    parser.add_argument('--update-readme',action='store_true')
    args=parser.parse_args()
    games, pruning=load_data(args.results); matchups, hard, p=summarize(games,pruning)
    args.figures.mkdir(parents=True,exist_ok=True); args.tables.mkdir(parents=True,exist_ok=True)
    charts(games,pruning,matchups,hard,p,args.figures); export_tables(matchups,hard,p,args.tables)
    if args.update_readme:
        if args.figures.resolve() != (ROOT/'assets/statistics').resolve() or args.tables.resolve() != (ROOT/'experiments/results/statistics').resolve():
            parser.error('--update-readme requires the default figure/table paths')
        update_readme(ROOT/'README.md')
    print(matchups[['matchup','wins','losses','draws','win_rate_pct','mean_plies','median_plies']].to_string(index=False))
    print('\n'+hard.to_string(index=False)); print(f"\nPruning: {p['aggregate_node_reduction_pct']:.2f}% fewer nodes; {p['aggregate_speedup']:.2f}x speedup")
    print(f'Figures: {args.figures}\nTables: {args.tables}')


if __name__=='__main__':
    main()
