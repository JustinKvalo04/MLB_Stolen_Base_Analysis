"""Rebuild the 2025 basestealing study from three Baseball Savant exports."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
NAVY, TEAL, GOLD, RED = "#102944", "#007970", "#c27700", "#bd493a"
plt.rcParams.update({"text.color": NAVY, "axes.labelcolor": NAVY,
                     "xtick.color": NAVY, "ytick.color": NAVY, "axes.spines.top": False,
                     "axes.spines.bottom": False, "axes.spines.left": False,
                     "axes.spines.right": False, "ytick.major.size": 0, "xtick.major.size": 0})


def read_split(base):
    raw = pd.read_csv(ROOT / "data" / (base + ".csv")).set_index("team_name", verify_integrity=True)
    assert len(raw) == 30 and raw.key_target_base.eq(base.title()).all()
    assert raw[['start_year','end_year']].eq(2025).all().all()
    d = raw[['player_name','n_init','n_sb','n_cs','runs_stolen_on_running_act']].copy()
    d.columns = ['club','opportunities','steals','caught','runs']
    d.index.name = 'team'
    d['attempts'] = d.steals + d.caught
    assert (d.attempts.between(1, d.opportunities)).all()
    d['attempt_rate'] = d.attempts / d.opportunities
    d['success_rate'] = d.steals / d.attempts
    assert (d.attempt_rate - raw.rate_sbx).abs().max() < 1e-10
    # Wilson interval for a binomial proportion, conditional on observed attempts.
    p, n, z = d.success_rate, d.attempts, 1.96
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    margin = z * (p*(1-p)/n + z*z/(4*n*n))**0.5 / (1 + z*z/n)
    d['low95'], d['high95'] = (center-margin).clip(0,1), (center+margin).clip(0,1)
    return d.sort_values('attempt_rate', ascending=False)


def summarize(d):
    return dict(opportunities=d.opportunities.sum(), attempts=d.attempts.sum(),
                steals=d.steals.sum(), attempt_rate=d.attempts.sum()/d.opportunities.sum(),
                success_rate=d.steals.sum()/d.attempts.sum(),
                frequency_success_r=d.attempt_rate.corr(d.success_rate),
                frequency_runs_r=d.attempt_rate.corr(d.runs))


def finish(fig, filename, title, detail):
    fig.text(.065,.94,title,weight='bold',fontsize=21)
    fig.text(.065,.897,detail,fontsize=11)
    fig.text(.065,.028,'JUSTIN KVALO     /     MLB  2025     •     Regular season     /     Source: Baseball Savant, Statcast',fontsize=9)
    fig.savefig(OUT / (filename+'.png'), dpi=165, facecolor='white')
    plt.close(fig)


def rankings(d):
    fig, axes = plt.subplots(1,3,figsize=(13,11))
    fig.subplots_adjust(left=.09,right=.97,top=.825,bottom=.07,wspace=.30)
    for ax,key,label in zip(axes,['attempt_rate','success_rate','runs'],
                            ['Attempts per eligible pitch','Success per attempt','Runner Stealing Runs']):
        t = d.sort_values(key)
        colors = [GOLD if i=='MIL' else RED if v<0 else TEAL for i,v in t[key].items()]
        ax.barh(t.index,t[key],color=colors,height=.64)
        ax.set_title(label,loc='left',weight='bold',pad=12,color=NAVY)
        ax.set_xticks([])
        if key=='runs':
            ax.set_xlim(-9,21)
            ax.axvline(0,color=NAVY,lw=.6)
        else:
            ax.set_xlim(0,1.25*t[key].max())
        for i,v in t[key].items():
            ax.annotate(f'{v:+.1f}' if key=='runs' else format(v,'.2%' if key=='attempt_rate' else '.1%'),
                        (v,i),xytext=(4 if v>=0 else -4,0),textcoords='offset points',
                        va='center',ha='left' if v>=0 else 'right',fontsize=9)
        ax.margins(y=.01)
    finish(fig,'rankings','Three ways to rank the running game',
           'Each column ranks teams independently. Gold marks Milwaukee. Red marks negative run value.')


def scatter(d, league):
    fig, ax = plt.subplots(figsize=(11,7))
    fig.subplots_adjust(left=.105,right=.965,top=.84,bottom=.16)
    ax.axvline(100*league.attempt_rate,ls='--',color='#9baebd')
    ax.axhline(100*league.success_rate,ls='--',color='#9baebd')
    ax.set(xlim=(.55,2.43),ylim=(71,100),xlabel='Attempts per 100 eligible pitches',
           ylabel='Successful attempts (%)')
    for i,row in d.iterrows():
        x,y = 100*row.attempt_rate,100*row.success_rate
        color = GOLD if i=='MIL' else TEAL if row.runs>=0 else RED
        ax.scatter(x,y,s=100,color=color,edgecolor='white',zorder=3)
        if i in ['MIL','TB','NYM','WSH','DET','STL','SEA','COL','ATH','CHC','CWS']:
            offset = {'MIL':(-13,-17),'SEA':(6,9),'CHC':(-30,6),'COL':(5,-10),'CWS':(-28,4)}.get(i,(7,3))
            ax.annotate(i,(x,y),xytext=offset,textcoords='offset points',weight='bold')
    finish(fig,'frequency_vs_success','Do aggressive teams steal more efficiently?',
           f'Each dot is one team. Dashed lines mark MLB rates. Red indicates negative run value. Gold marks Milwaukee.   r = {league.frequency_success_r:.2f}')


def splits(second, third):
    fig, axes = plt.subplots(1,2,figsize=(11,7))
    fig.subplots_adjust(left=.11,right=.96,top=.80,bottom=.17,wspace=.27)
    for ax,d,title in zip(axes,[second,third],['Stealing second','Stealing third']):
        ax.axvline(100*summarize(d)['success_rate'],ls='--',color='#9baebd')
        for j,i in enumerate(['MIL','WSH','TB','CHC','NYM']):
            row=d.loc[i]
            color=GOLD if i=='MIL' else TEAL
            ax.plot([100*row.low95,100*row.high95],[j,j],lw=3,color=color,alpha=.48)
            ax.scatter(100*row.success_rate,j,s=80,color=color)
            ax.text(100*row.success_rate,j+.18,f'{row.steals}/{row.attempts}',ha='center',weight='bold')
        ax.set(yticks=range(5),yticklabels=['MIL','WSH','TB','CHC','NYM'],xlim=(30,105),ylim=(-.5,4.65),xlabel='Success rate (%)')
        ax.set_title(title,weight='bold',color=NAVY)
    finish(fig,'base_comparison','How certain are the success rates?',
           'Five selected clubs  /  Labels show steals per attempt. Lines show 95% Wilson intervals. Dashes mark MLB rates.')


if __name__ == '__main__':
    tables = {k:read_split(k) for k in ['all','2B','3B']}
    combined, second, third = tables.values()
    for key in ['opportunities','steals','caught','runs']:
        pd.testing.assert_series_equal(combined[key].sort_index(), (second[key]+third[key]).sort_index(),
                                       check_exact=False, atol=1e-9)
    summary = pd.DataFrame({k:summarize(d) for k,d in tables.items()}).T
    # Give every team the league mix of second- and third-base opportunities.
    w = second.opportunities.sum()/combined.opportunities.sum()
    combined['standardized_rate'] = w*second.attempt_rate + (1-w)*third.attempt_rate
    for k,d in tables.items():
        d.to_csv(OUT / f'teams_{k}.csv',float_format='%.8f')
    summary.to_csv(OUT / 'league.csv',index_label='target',float_format='%.8f')
    print(summary.to_string())
    print(combined.standardized_rate.sort_values(ascending=False).head(10))
    rankings(combined)
    scatter(combined,summary.loc['all'])
    splits(second,third)
