import argparse, csv, random, statistics, time
from game import Game
from agents import AGENTS

def main():
    p=argparse.ArgumentParser(); p.add_argument('--games',type=int,default=20); p.add_argument('--output',default='results.csv'); a=p.parse_args()
    if a.games < 1: p.error('games must be positive')
    with open(a.output,'w',newline='') as f:
        w=csv.writer(f); w.writerow(['agent','seed','score','max_tile','moves','seconds'])
        for name,agent in AGENTS.items():
            scores=[]
            for seed in range(a.games):
                random.seed(seed); g=Game(seed); start=time.perf_counter()
                while not g.over:
                    if not g.step(agent(g.board)): raise ValueError(f'{name} returned illegal move')
                w.writerow([name,seed,g.score,max(map(max,g.board)),g.moves,time.perf_counter()-start]); scores.append(g.score)
            print(f'{name}: mean={statistics.mean(scores):.1f}, median={statistics.median(scores):.1f}')

if __name__=='__main__': main()
