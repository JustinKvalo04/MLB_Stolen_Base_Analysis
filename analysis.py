"""Rebuild the 2025 basestealing study from three Baseball Savant exports."""
from pathlib import Path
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
    label(ax,120,42,'MLB   /   2025 REGULAR SEASON',17,INK,True)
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
                f'Across 30 teams, attempt frequency had almost no relationship with success rate (r = {league.frequency_success_r:.2f}).')
    left,right,top,bottom=107,1140,244,923
    def X(v): return left+(v-.6)/1.7*(right-left)
    def Y(v): return bottom-(v-72)/27*(bottom-top)
    label(ax,left,206,'SUCCESS RATE',17,INK,True)
    for v in range(72,100,4):
        rect(ax,left,Y(v),right-left,1.2,GRID)
        label(ax,left-15,Y(v),f'{v}%',18,MUTED,False,'right')
    for v in range(6,23,2):
        rect(ax,X(v/10),top,1,bottom-top,'#e9eff4')
        label(ax,X(v/10),bottom+24,f'{v/10:.1f}%',18,MUTED,False,'center')
    label(ax,(left+right)/2,990,'ATTEMPTS PER ELIGIBLE PITCH',17,INK,True,'center')
    mx,my=X(100*league.attempt_rate),Y(100*league.success_rate)
    ax.plot([mx,mx],[top,bottom],ls=(0,(5,4)),lw=1.3,c=BLUE)
    ax.plot([left,right],[my,my],ls=(0,(5,4)),lw=1.3,c=BLUE)
    label(ax,mx,221,f'MLB  {league.attempt_rate:.2%}',17,BLUE,True,'center')
    label(ax,1138,my+19,f'MLB  {league.success_rate:.1%}',17,BLUE,True,'right')
    # Offsets are in layout units. Small anchors retain the true positions.
    shifts={'CHC':(-30,17),'SEA':(33,-20),'CLE':(-42,8),'BAL':(63,2),
            'KC':(42,27),'TEX':(67,-24),'CIN':(18,30),'SD':(-24,-34),
            'AZ':(-44,-43),'MIN':(-9,35)}
    placed={}
    for i,r in d.iterrows():
        x,y=X(100*r.attempt_rate),Y(100*r.success_rate)
        dx,dy=shifts.get(i,(0,0))
        if dx or dy:
            ax.plot([x,x+dx],[y,y+dy],color=MUTED,lw=1.1,zorder=3)
            ax.plot(x,y,'o',ms=3.3,c=INK,zorder=4)
        placed[i]=(x+dx,y+dy)
        logo(ax,i,x+dx,y+dy,47)
    for team,caption in [('NYM','Mets   /   126 of 130'),('TB','Rays   /   2.20% attempt rate')]:
        x,y=placed[team]
        if team=='NYM':
            label(ax,x+35,y,caption,19,INK,True)
        else:
            label(ax,x+38,y-63,caption,18,INK,True,'right')
    label(ax,600,1025,'Dashed lines show MLB rates. Short lines point to exact values where logos would overlap.',16,MUTED,False,'center')
    export(fig,'frequency_vs_success')


def rankings(d):
    fig,ax=page(1770,2,'Who created the most value?',
                'The Mets led MLB in stealing runs despite ranking 14th in attempt frequency.')
    rect(ax,48,190,1104,56,INK)
    for x,t in [(65,'RK'),(115,'TEAM'),(380,'ATTEMPT RATE'),(660,'SUCCESS RATE'),(933,'STEALING RUNS')]:
        label(ax,x,218,t,17,'white',True)
    for j,(i,r) in enumerate(d.sort_values('runs',ascending=False).iterrows()):
        y=271+j*45
        if i=='MIL' or j%2==0:
            rect(ax,48,y-22,1104,45,'#fff3d4' if i=='MIL' else '#f1f5f9')
        label(ax,78,y,str(j+1),17,MUTED,False,'center')
        logo(ax,i,131,y,37)
        label(ax,164,y,r.club,20,INK,True)
        for x,v,m,fmt,c in [(380,r.attempt_rate,.023,'.2%',BLUE),(660,r.success_rate,1,'.1%',AQUA)]:
            rect(ax,x,y-6,142,12,'#dce5eb')
            rect(ax,x,y-6,142*v/m,12,c)
            label(ax,x+221,y,format(v,fmt),19,INK,True,'right')
        rect(ax,966,y-14,1.4,28,'#94a6b8')
        rect(ax,966,y-6,r.runs*5.5,12,BLUE if r.runs>0 else RUST)
        label(ax,1134,y,f'{r.runs:+.1f}',19,INK,True,'right')
    label(ax,50,1635,'Ranked by Statcast Runner Stealing Runs. Red bars show runs lost. Gold highlights Milwaukee.',18,MUTED)
    label(ax,50,1669,'Attempt rate measures attempts per eligible pitch. Success rate measures steals per attempt.',18,MUTED)
    export(fig,'rankings')


def splits(second,third):
    fig,ax=page(850,3,'Stealing second vs. stealing third',
                'Milwaukee went 19 for 22 at third. With fewer attempts, its success rate is harder to pin down.')
    for j,i in enumerate(['NYM','CHC','TB','WSH','MIL']):
        y=327+j*77
        if j%2==0: rect(ax,48,y-38,1104,76,'#fff3d4' if i=='MIL' else '#f1f5f9')
        logo(ax,i,88,y,52)
        label(ax,130,y,second.loc[i,'club'],21,INK,True)
    for x,d,title,c in [(285,second,'SECOND BASE',BLUE),(737,third,'THIRD BASE',AQUA)]:
        avg=summarize(d)['success_rate']
        def scale(v): return x+278*(v-.4)/.6
        label(ax,x,214,title,20,c,True)
        label(ax,x+393,214,f'MLB  {avg:.1%}',18,c,True,'right')
        for v in [.4,.6,.8,1]:
            label(ax,scale(v),265,f'{v:.0%}',17,MUTED,False,'center')
            rect(ax,scale(v),289,1,384,GRID)
        ax.plot([scale(avg)]*2,[289,673],c=c,lw=1.3,ls=(0,(4,4)))
        for j,i in enumerate(['NYM','CHC','TB','WSH','MIL']):
            r=d.loc[i]
            y=327+j*77
            ax.plot([scale(r.low95),scale(r.high95)],[y,y],lw=4,color=c,alpha=.6,solid_capstyle='round')
            ax.plot(scale(r.success_rate),y,'o',ms=12,mec='white',mew=1.4,color=c)
            label(ax,x+393,y-10,f'{r.success_rate:.1%}',21,INK,True,'right')
            label(ax,x+393,y+15,f'{r.steals} / {r.attempts}',16,MUTED,False,'right')
    label(ax,50,711,'Dots show success rates. Horizontal lines show 95% Wilson intervals. Dashed lines mark MLB rates.',18,MUTED)
    label(ax,50,746,'Counts show steals / attempts. Wider intervals indicate greater uncertainty.',18,MUTED)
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
