"""Highlight clips (MP4 + GIF) for each round-robin pairing, from saved games.

Reuses render_full.video (the broadcast renderer); no coach or LLM calls.
Each clip shows two whole points from one recorded game: a multi-throw
drive with a deep completion, and a point that starts with a turnover.

    python make_clips.py --survey   # re-derive the picks from the records
    python make_clips.py            # render PICKS into media/
"""
import argparse, json, subprocess, tempfile
from pathlib import Path
import numpy as np
import render_full as r

DATA=Path('outputs_dev/dom_rr')
OPUS_DATA=Path('outputs_dev/opus_rr')  # LLM_vs_*_games.json from the Opus runs (gitignored)
PAIRINGS=[('Calculator','Scripted'),('Dominator','Calculator'),('Dominator','Scripted'),('LLM','Calculator'),('LLM','Scripted'),('LLM','LLM'),('LLM','Dominator')]
# Output of --survey on the dom_rr records (seed 1700 runs, pressure 0.1, reach)
# and on the Opus records (games to 5, seeds 1700-1709).
PICKS={
    'Calculator_Scripted':dict(file='Calculator_vs_Scripted',game=8,seed=1708,points=[2,4]),   # 2: interception, Calculator scores; 4: Scripted 12-throw drive, 45-yd shot
    'Dominator_Calculator':dict(file='Dominator_vs_Calculator',game=18,seed=1718,points=[13,16]),  # 13: interception, Dominator scores; 16: Calculator 5-throw drive, 43-yd shot
    'Dominator_Scripted':dict(file='Scripted_vs_Dominator',game=16,seed=1716,points=[7,15]),    # 7: Scripted 12-throw drive, 45-yd shot; 15: interception, Dominator scores
    'Opus_Calculator':dict(file='LLM_vs_Calculator',game=6,seed=1706,points=[4,7]),  # 4: Opus drops a short throw, Calculator scores; 7: Opus 9-throw drive, 43-yd shot
    'Opus_Scripted':dict(file='LLM_vs_Scripted',game=9,seed=1709,points=[3,4]),      # 3: Opus thrown interception, Scripted scores; 4: Opus 9-throw drive, 32-yd shot
    'Opus_Opus':dict(file='LLM_vs_LLM',game=7,seed=1707,points=[1,8]),               # 1: interception, Opus 1 scores; 8: Opus 2 9-throw drive, 35-yd shot
    'Opus_Dominator':dict(file='LLM_vs_Dominator',game=4,seed=1704,points=[1,3]),    # 1: Opus 12-throw drive, 39-yd shot; 3: Opus thrown interception, Dominator scores
}


def name(coach):return 'Opus' if coach=='LLM' else coach


def load(data,file):
    """Games of one record file, with the LLM labelled by its model (both sides numbered in self-play)."""
    games=json.loads((data/f'{file}_games.json').read_text())
    for g in games:
        if g['teams']==['LLM','LLM']:g['teams']=['Opus 1','Opus 2']
        else:g['teams']=[name(t) for t in g['teams']]
    return games


def points(g):
    """Completed points of one game with the features used to pick moments."""
    groups={}
    for h in r.absolute_records(g):groups.setdefault(h['point'],[]).append(h)
    out=[]
    for p,rs in groups.items():
        if not rs[-1]['goal']:continue
        throws=[h for h in rs if h.get('receiver') is not None]
        caught=[h for h in throws if h.get('throw_result')=='caught']
        turns=[h['throw_result'] for h in throws if h.get('throw_result') in ('drop','interception')]
        lost=[g['teams'][h['team']] for h in throws if h.get('throw_result') in ('drop','interception')]
        deep=max((np.linalg.norm(np.array(h['receiver'])-h['thrower'])*5 for h in caught),default=0)
        out.append(dict(point=p,completions=len(caught),deep_yards=round(float(deep)),turnovers=turns,turned_over_by=lost,scorer=g['teams'][rs[-1]['team']]))
    return out


def seconds(g,chosen):
    return sum(n for *_,n in r.broadcast_schedule(r.absolute_records(g),3,points=chosen))/30


def source(pair,data,opus_data):return opus_data if 'LLM' in pair else data


def survey(data,opus_data,only=None):
    """Per pairing, the game whose drive + turnover pair scores best and fits 30-60 s."""
    picks={}
    for a,b in PAIRINGS:
        key=f'{name(a)}_{name(b)}'
        if only and key not in only:continue
        best=None;src=source((a,b),data,opus_data)
        for file in dict.fromkeys((f'{a}_vs_{b}',f'{b}_vs_{a}')):
            if not (src/f'{file}_games.json').exists():continue
            for gi,g in enumerate(load(src,file)):
                ps=points(g)
                drives=[p for p in ps if not p['turnovers'] and p['completions']>=4 and p['deep_yards']>=30]
                breaks=[p for p in ps if p['turnovers']]
                for d in drives:
                    for t in breaks:
                        if d['scorer']==t['scorer']:continue  # show both coaches scoring
                        # Against another coach, show Opus's own drive and its own turnover.
                        if 'LLM' in (a,b) and a!=b and (d['scorer']!='Opus' or 'Opus' not in t['turned_over_by']):continue
                        s=seconds(g,[d['point'],t['point']])
                        if not 30<=s<=60:continue
                        # Interceptions beat drops; then deeper shots; then shorter clips.
                        rank=('interception' in t['turnovers'],d['deep_yards'],-round(s),-gi)
                        if best is None or rank>best[0]:
                            best=(rank,dict(file=file,game=gi,seed=g['seed'],teams=g['teams'],final=g['score'],points=sorted([d['point'],t['point']]),drive=d,turnover=t,seconds=s))
        picks[key]=best and best[1]
        print(key,json.dumps(picks[key]))
    return picks


def render(key,pick,data,media,tmp):
    g=load(data,pick['file'])[pick['game']]
    raw=tmp/f"{pick['file']}_raw.mp4"
    r.video(g,raw,3,60,True,pick['points'])
    stem=media/(key+'_highlights')
    # 1280x720 re-encode keeps the flat broadcast graphics sharp under 4 MB.
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(raw),'-vf','scale=1280:-2','-c:v','libx264','-preset','slow','-crf','24','-tune','animation','-pix_fmt','yuv420p','-movflags','+faststart','-an',str(stem)+'.mp4'],check=True)
    pal='fps=10,scale=800:-1:flags=lanczos'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(raw),'-vf',f'{pal},split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',str(stem)+'.gif'],check=True)
    return stem


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=DATA);p.add_argument('--media',type=Path,default=Path('media'));p.add_argument('--opus-data',type=Path,default=OPUS_DATA);p.add_argument('--survey',action='store_true');p.add_argument('--only',nargs='+',metavar='KEY',help='Pairing keys to survey or render, e.g. Opus_Calculator')
    a=p.parse_args()
    if a.survey:return survey(a.data,a.opus_data,a.only)
    a.media.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for key,pick in PICKS.items():
            if a.only and key not in a.only:continue
            print(render(key,pick,a.opus_data if key.startswith('Opus') else a.data,a.media,Path(tmp)))
if __name__=='__main__':main()
