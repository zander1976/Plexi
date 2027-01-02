"""How good is the luck? luck( ) and chance.stream( ) of today next to packages/random (Philox4x32-10), numpy's PCG64 and one that is bad on purpose.

    nice python3 bench/luck.py            about 40 seconds. Needs numpy, seeds are fixed. Not one of the tests

The generators are written again in numpy; python/tests/test_package.py holds the Plexi ones to the same formulas. Every test gives a p-value: how often
good luck would look at least this odd. Of 525 tests about 5 are below 0.01, so only p < 0.01 / 525 says anything by itself, and then with fresh seeds again.
This is far less than TestU01's BigCrush or PractRand, which were not run."""
import math, numpy as np
U=np.uint32; np.seterr(over='ignore')
def u(x): return np.asarray(x).astype(np.int64).astype(U) if not (isinstance(x,np.ndarray) and x.dtype==U) else x
def fmix(x):
    x=(x^(x>>U(16)))*U(2246822507); x=(x^(x>>U(13)))*U(3266489909); return x^(x>>U(16))
def stream(s,r): return fmix(u(s)*U(2654435769)+u(r))
def luckw(a,b): return fmix(u(a)*U(2654435761)^(u(b)+U(2246822519))*U(3266489917))
def today(s,r,k): return luckw(stream(s,r),k)
def plain(s,r,k): return luckw(r,k)            # luck(i, k) with no stream: how most examples ask. seed unused
def philox(c0,c1,c2,c3,k0,k1,rounds=10):
    c0,c1,c2,c3,k0,k1=[u(x) for x in np.broadcast_arrays(c0,c1,c2,c3,k0,k1)]
    k0=k0.copy();k1=k1.copy()
    for _ in range(rounds):
        p=c0.astype(np.uint64)*np.uint64(0xD2511F53); q=c2.astype(np.uint64)*np.uint64(0xCD9E8D57)
        h=np.uint64(32)
        c0,c1,c2,c3=(q>>h).astype(U)^c1^k0,q.astype(U),(p>>h).astype(U)^c3^k1,p.astype(U)
        k0=k0+U(0x9E3779B9);k1=k1+U(0xBB67AE85)
    return c0,c1,c2,c3
def new(s,r,k):                                # as random.even asks
    s,r,k=np.broadcast_arrays(s,r,k); k=u(k)
    o=np.stack(philox(k>>U(2),r,0,1,s,0)); return np.take_along_axis(o,(k&U(3)).astype(np.int64)[None],0)[0]
def bad(s,r,k): return u(s)*U(2654435769)+u(r)*U(69069)+u(k)*U(1664525)   # a control the battery must fail
_r=np.random.default_rng(2027)
pcg=lambda s,r,k:_r.integers(0,1<<32,np.broadcast(s,r,k).shape,dtype=U)
GENS={"numpy pcg64":pcg,"today":today,"luck(i,k)":plain,"philox":new,"bad":bad}

def norm2(z): return math.erfc(abs(z)/math.sqrt(2))
def chi(obs,exp):
    c=float(((obs-exp)**2/exp).sum()); d=len(obs)-1
    z=((c/d)**(1/3)-(1-2/(9*d)))/math.sqrt(2/(9*d)); return .5*math.erfc(z/math.sqrt(2))
def poisson(n,l):
    lo=sum(math.exp(-l+i*math.log(l)-math.lgamma(i+1)) for i in range(n+1)); hi=1-lo+math.exp(-l+n*math.log(l)-math.lgamma(n+1))
    return min(1,2*min(lo,hi))
def chunks(a): return (a>>U(8))                 # the 24 bits
res={}
def add(g,t,p): res.setdefault(g,[]).append((max(p,0.0),t))
def pairs(g,name,a,b):
    a=chunks(a).ravel();b=chunks(b).ravel();n=len(a)
    x=a/2**24-.5;y=b/2**24-.5
    add(g,name+" correlation",norm2(float((x*y).sum())*12/math.sqrt(n)))
    add(g,name+" 64x64 high bits",chi(np.bincount((a>>U(18))*U(64)+(b>>U(18)),minlength=4096),n/4096))
    add(g,name+" 64x64 low bits",chi(np.bincount((a&U(63))*U(64)+(b&U(63)),minlength=4096),n/4096))
    d=a^b                                        # 24 bits of difference: each on half the time
    for i in range(24): add(g,f"{name} differ bit {i}",norm2((int(((d>>U(i))&U(1)).sum())-n/2)/math.sqrt(n/4)))
def spacings(g,name,w,bits=24,m=512):            # Marsaglia: m birthdays in 2^bits days, lambda = m^3 / 4 / 2^bits, many times
    w=w[:len(w)//m*m].reshape(-1,m).astype(np.int64)
    s=np.sort(np.diff(np.sort(w,1),axis=1,prepend=0),1); n=int((np.diff(s,axis=1)==0).sum())
    l=m**3/4/2**bits*len(w); add(g,name+" birthday spacings",norm2((n-l)/math.sqrt(l)))
def repeats(g,name,w,bits):
    n=len(w); c=np.bincount(w,minlength=1<<bits); got=float((c.astype(np.int64)*(c-1)//2).sum()); e=n*(n-1)/2/2**bits
    z=(got-e)/math.sqrt(e); add(g,f"{name} repeated values n={n}",norm2(z)); return z
def battery(g):
    f=GENS[g]; A=np.arange
    layouts={"long stream":lambda:f(1,7,A(1<<22)), "first number of 4M rows":lambda:f(1,A(1<<22),0),
             "2048 rows x 2048":lambda:f(3,A(2048)[:,None],A(2048)[None]).ravel()}
    if g!="luck(i,k)": layouts["2048 seeds x 2048"]=lambda:f(A(2048)[:,None],0,A(2048)[None]).ravel()
    for name,make in layouts.items():
        w=chunks(make());n=len(w)
        for i in range(24): add(g,f"{name} bit {i}",norm2((int(((w>>U(i))&U(1)).sum())-n/2)/math.sqrt(n/4)))
        for i in (0,8,16): add(g,f"{name} byte {i//8}",chi(np.bincount((w>>U(i))&U(255),minlength=256),n/256))
        add(g,name+" 65536 boxes",chi(np.bincount(w>>U(8),minlength=65536),n/65536))
        spacings(g,name,w); repeats(g,name,w,24)
    R,K=A(4096)[:,None],A(1024)[None]
    base=f(5,R,K)
    for lag in (1,2,3,4): pairs(g,f"k,k+{lag}",base,f(5,R,K+lag))
    for lag in (1,2,1024): pairs(g,f"row,row+{lag}",base,f(5,R+lag,K))
    if g!="luck(i,k)":
        for lag in (1,2,1000): pairs(g,f"seed,seed+{lag}",base,f(5+lag,R,K))
        pairs(g,"seed<->row",f(A(2048)[:,None]+10000,A(2048)[None],0),f(A(2048)[None],A(2048)[:,None]+10000,0))
    if g!="bad":
        for a,b in ((0,1),(1,2),(2,3),(7,8)): pairs(g,f"all rows: k={a},{b}",f(1,A(1<<23),a),f(1,A(1<<23),b))
G=2654435769; M=1<<32
def shared(seeds,R):
    """how many (seed,row) fall on a stream that another one has: stream() is a bijection of seed*G+row, so count the windows' overlap exactly"""
    st=np.sort(np.array([(int(s)*G)%M for s in seeds],dtype=np.int64)); 
    ev=np.concatenate([st,st+R]); 
    # cut at 2^32
    a=[];
    for x in st:
        a+= [(x,1),(min(x+R,M),-1)] + ([(0,1),(x+R-M,-1)] if x+R>M else [])
    a.sort(); cover=0;last=0;union=0
    for x,d in a:
        if cover>0: union+=x-last
        cover+=d; last=x
    return len(seeds)*R-union
def pairs_of_seeds(seeds,R):
    st=[(int(s)*G)%M for s in seeds]; c=0
    st=np.sort(np.array(st,dtype=np.int64))
    for i in range(1,len(st)): d=(st-np.roll(st,i))%M; c+=int((d<R).sum())
    return c
if __name__=="__main__":
    for g in GENS:
        battery(g); r=sorted(res[g]); n=len(r)
        print(f"\n{g}: {n} tests; p<0.01: {sum(p<.01 for p,_ in r)} (expected {n*.01:.1f}); p<0.001: {sum(p<.001 for p,_ in r)} ({n*.001:.1f}); Bonferroni 1%: p<{.01/n:.1e}")
        for p,t in r[:7]: print(f"   {p:.2e}  {t}")
    print("\nOne stream, long: 24 bit values repeated, in spreads from what is expected")
    for m in (20,22,24,25):
        for g in ("today","philox"): print(f"   2^{m} {g}: {repeats(g,'long',chunks(GENS[g](1,7,np.arange(1<<m))),24):+.1f}")
    print("\nRows that fall on a stream of another seed, for chance.stream. With packages/random: none, ever")
    rng=np.random.default_rng(2027)
    for R in (10_000,1_000_000):
        for S in (10,100,1000):
            near=shared(range(1,S+1),R)
            got=[];pr=[]
            for t in range(200 if S<1000 else 20):
                s=rng.integers(0,M,S); got.append(shared(s,R)); pr.append(pairs_of_seeds(s,R))
            print(f"rows {R:>9,} seeds {S:>5}: seeds 1..S share {near:,}; seeds at random: on average {np.mean(got):,.0f} rows, pairs of seeds {np.mean(pr):.3f} (expected {S*(S-1)/2*2*R/M:.3f}), some overlap in {np.mean(np.array(pr)>0):.0%}")
    # the first seed step where 1M rows meet
    for R in (10_000,1_000_000,2_073_600):
        d=next(d for d in range(1,10**7) if min(d*G%M,M-d*G%M)<R); print(f"rows {R:,}: seeds s and s+{d} are the first to share, {R-min(d*G%M,M-d*G%M):,} rows")
