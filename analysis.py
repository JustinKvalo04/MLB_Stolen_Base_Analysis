"""Rebuild the 2026 basestealing study from three Baseball Savant exports."""
from pathlib import Path
from math import cos, sin, pi, hypot
from functools import lru_cache
from matplotlib.patches import Rectangle, Polygon
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'xtick.major.size': 0, 'ytick.major.size': 0})


def read_split(base):
    raw = pd.read_csv(ROOT / "data" / (base + ".csv")).set_index("team_name", verify_integrity=True)
    assert len(raw) == 30 and raw.key_target_base.eq(base.title()).all()
    assert raw[['start_year','end_year']].eq(2026).all().all()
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


# Team artwork from https://github.com/frertommy/team-logos (MLB archive,
# big_square variant). Team marks belong to their respective owners.

INK, MUTED, GRID = '#102540', '#445e75', '#d5dfe7'
BLUE, RUST, AQUA = '#225a96', '#c64134', '#007767'
WIDTH = 1200
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK})


def label(ax, x, y, value, size=17, color=INK, bold=False, align='left', **kw):
    return ax.text(x,y,value,fontsize=size*.72,weight='bold' if bold else 'normal',
                   color=color,va='center',ha=align,**kw)


def rect(ax,x,y,w,h,color):
    ax.add_patch(Rectangle((x,y),w,h,fc=color,ec='none',zorder=0))


@lru_cache(None)
def artwork(team):
    return plt.imread(ROOT / 'logos' / f'{team}.png')


def logo(ax,team,x,y,size):
    r=size/2
    ax.imshow(artwork(team),extent=(x-r,x+r,y+r,y-r),interpolation='lanczos',
              aspect='auto',zorder=5)


def page(height,number,title,subtitle):
    fig=plt.figure(figsize=(12,height/100),dpi=100,facecolor='white')
    ax=fig.add_axes([0,0,1,1],xlim=(0,WIDTH),ylim=(height,0))
    ax.axis('off')
    for x,c in [(56,RUST),(76,INK),(96,INK)]:
        ax.add_patch(Polygon([(x-8,42),(x,34),(x+8,42),(x,50)],fc=c))
    label(ax,120,42,'MLB   /   2026 REGULAR SEASON',17,INK,True)
    label(ax,1150,42,f'BASESTEALING     /     0{number}',17,MUTED,True,'right')
    label(ax,48,100,title,42,INK,True)
    label(ax,50,151,subtitle,21,MUTED)
    rect(ax,50,height-68,1100,2,GRID)
    label(ax,50,height-35,'JUSTIN KVALO',16,INK,True)
    label(ax,1150,height-35,'Source: Baseball Savant  /  Statcast Basestealing Run Value',16,MUTED,False,'right')
    return fig,ax


def export(fig,name):
    fig.savefig(OUT/f'{name}.png',dpi=300)
    plt.close(fig)


def scatter(d,league):
    fig,ax=page(1120,1,'Steal frequency vs. success rate',
                f'Across 30 teams, attempt frequency had little linear association with success rate (r = {league.frequency_success_r:.2f}).')
    left,right,top,bottom=107,1140,244,923
    def X(v): return left+(v-.6)/1.5*(right-left)
    def Y(v): return bottom-(v-70)/19*(bottom-top)
    label(ax,left,206,'SUCCESS RATE',17,INK,True)
    for v in range(70,89,2):
        rect(ax,left,Y(v),right-left,1.2,GRID)
        label(ax,left-15,Y(v),f'{v}%',18,MUTED,False,'right')
    for v in range(6,21,2):
        rect(ax,X(v/10),top,1,bottom-top,'#e9eff4')
        label(ax,X(v/10),bottom+24,f'{v/10:.1f}%',18,MUTED,False,'center')
    label(ax,(left+right)/2,990,'ATTEMPTS PER ELIGIBLE PITCH',17,INK,True,'center')
    mx,my=X(100*league.attempt_rate),Y(100*league.success_rate)
    ax.plot([mx,mx],[top,bottom],ls=(0,(5,4)),lw=1.3,c=BLUE)
    ax.plot([left,right],[my,my],ls=(0,(5,4)),lw=1.3,c=BLUE)
    label(ax,mx,221,f'MLB  {league.attempt_rate:.2%}',17,BLUE,True,'center')
    label(ax,1138,my+19,f'MLB  {league.success_rate:.1%}',17,BLUE,True,'right')
    # Place crowded marks at the nearest open position. Keep the
    # true coordinates visible and use identical rules for every club.
    anchors={i:(X(100*r.attempt_rate),Y(100*r.success_rate)) for i,r in d.iterrows()}
    placed=[]
    for i,(x,y) in sorted(anchors.items()):
        positions=[(x,y)]+[(x+radius*cos(theta*pi/12),y+radius*sin(theta*pi/12))
                           for radius in range(32,156,4) for theta in range(24)]
        def clear(a,b):
            return (left+20<a<right-20 and top+20<b<bottom-20
                    and all(hypot(a-u,b-v)>53 for u,v in placed)
                    and all(hypot(a-u,b-v)>28 for k,(u,v) in anchors.items() if k!=i))
        a,b=next(pt for pt in positions if clear(*pt))
        if (a,b)!=(x,y):
            ax.plot([x,a],[y,b],color=MUTED,lw=1.1,zorder=3)
            ax.plot(x,y,'o',ms=3.3,c=INK,zorder=4)
        placed.append((a,b))
        logo(ax,i,a,b,47)
    label(ax,600,1025,'Dashed lines show MLB rates. Short lines point to exact values where logos would overlap.',16,MUTED,False,'center')
    export(fig,'frequency_vs_success')


def rankings(d):
    fig,ax=page(1770,2,'Who created the most value?',
                'All 30 clubs ranked by Statcast Runner Stealing Runs, from highest to lowest.')
    rect(ax,48,190,1104,56,INK)
    for x,t in [(65,'RK'),(115,'TEAM'),(380,'ATTEMPT RATE'),(660,'SUCCESS RATE'),(933,'STEALING RUNS')]:
        label(ax,x,218,t,17,'white',True)
    for j,(i,r) in enumerate(d.sort_values('runs',ascending=False).iterrows()):
        y=271+j*45
        if j%2==0:
            rect(ax,48,y-22,1104,45,'#f1f5f9')
        label(ax,78,y,str(j+1),17,MUTED,False,'center')
        logo(ax,i,131,y,37)
        label(ax,164,y,r.club,20,INK,True)
        for x,v,m,fmt,c in [(380,r.attempt_rate,.023,'.2%',BLUE),(660,r.success_rate,1,'.1%',AQUA)]:
            rect(ax,x,y-6,142,12,'#dce5eb')
            rect(ax,x,y-6,142*v/m,12,c)
            label(ax,x+221,y,format(v,fmt),19,INK,True,'right')
        rect(ax,1004,y-14,1.4,28,'#94a6b8')
        rect(ax,1004,y-6,r.runs*9,12,BLUE if r.runs>0 else RUST)
        label(ax,1134,y,f'{r.runs:+.1f}',19,INK,True,'right')
    label(ax,50,1635,'Blue bars in the last column show runs gained. Red bars show runs lost.',18,MUTED)
    label(ax,50,1669,'Attempt rate measures attempts per eligible pitch. Success rate measures steals per attempt.',18,MUTED)
    export(fig,'rankings')


def splits(second,third):
    fig,ax=page(1800,3,'Stealing second vs. stealing third',
                'Success rates for all 30 clubs. Shorter samples produce wider intervals for most steals of third.')
    teams=second.sort_values('club').index
    for j,i in enumerate(teams):
        y=314+j*45
        if j%2==0:
            rect(ax,48,y-22,1104,45,'#f1f5f9')
        logo(ax,i,80,y,38)
        label(ax,115,y,second.loc[i,'club'],19,INK,True)
    for x,d,title,c in [(283,second,'SECOND BASE',BLUE),(730,third,'THIRD BASE',AQUA)]:
        avg=summarize(d)['success_rate']
        def scale(v): return x+232*v
        label(ax,x,214,title,20,c,True)
        label(ax,x+403,214,f'MLB  {avg:.1%}',18,c,True,'right')
        for v in [0,.25,.5,.75,1]:
            label(ax,scale(v),265,f'{v:.0%}',15,MUTED,False,'center')
            rect(ax,scale(v),292,1,1350,GRID)
        label(ax,x+318,265,'Rate',16,MUTED,True,'right')
        label(ax,x+403,265,'SB / Att',16,MUTED,True,'right')
        ax.plot([scale(avg)]*2,[292,1642],c=c,lw=1.2,ls=(0,(4,4)))
        for j,i in enumerate(teams):
            r=d.loc[i]
            y=314+j*45
            ax.plot([scale(r.low95),scale(r.high95)],[y,y],lw=3,color=c,alpha=.6,solid_capstyle='round')
            ax.plot(scale(r.success_rate),y,'o',ms=9,mec='white',mew=1.2,color=c)
            label(ax,x+318,y,f'{r.success_rate:.1%}',17,INK,True,'right')
            label(ax,x+403,y,f'{r.steals}/{r.attempts}',16,MUTED,False,'right')
    label(ax,50,1673,'Dots show success rates. Horizontal lines show 95% Wilson intervals. Dashed lines mark MLB rates.',18,MUTED)
    label(ax,50,1707,'Counts show steals / attempts. Wider intervals indicate greater uncertainty.',18,MUTED)
    export(fig,'base_comparison')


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
