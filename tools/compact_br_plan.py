#!/usr/bin/env python3
"""Offline candidate manifest only. No editor calls, network, or asset-path guesses."""
import argparse, json, math
POIS=[('central_town',0,0,'town'),('northwest_woods',-.32,.30,'woodland'),('north_ridge',.06,.36,'mountain'),('northeast_outpost',.33,.30,'outpost'),('west_farm',-.36,-.03,'farm'),('east_ruins',.34,-.08,'ruins'),('southwest_crossing',-.28,-.31,'crossing'),('southeast_harbor',.28,-.33,'coastal')]
def make(size,cx,cy,tier):
    if size not in (1000,1250,1500): raise ValueError('unsupported footprint')
    points=[]
    def add(id,x,y,role,region,required=True):
        points.append(dict(id='FW_BR_'+id,xy_cm=[round(cx+x*size*100),round(cy+y*size*100)],role=role,region=region,required=required,placement='resolve existing actor first; snap to valid dry terrain; reject overlap; use actual prefab bounds'))
    for name,x,y,theme in POIS:
        add(name+'_anchor',x,y,'existing complete native prefab or existing POI',theme)
        if tier=='expanded': add(name+'_second',x+.045,y+.035,'complete complementary native prefab',theme,False)
        for i,(dx,dy) in enumerate([(-.035,.025),(.035,-.025)]):
            add(name+'_loot'+str(i),x+dx,y+dy,'native loot device on accessible surface',theme)
        for i,(dx,dy) in enumerate([(-.065,-.025),(.065,.025)]):
            add(name+'_cover'+str(i),x+dx,y+dy,'native natural or tactical cover cluster',theme,False)
    landing=[]
    for ring,n,r in [(0,10,.12),(1,16,.23),(2,24,.39)]:
        for i in range(n):
            a=2*math.pi*(i+.5*(ring%2))/n
            landing.append([round(cx+r*size*100*math.cos(a)),round(cy+r*size*100*math.sin(a))])
    return dict(status='offline_candidates_only',size_m=size,center_cm=[cx,cy],tier=tier,max_players_target=50,points=points,landing_candidate_xy_cm=landing,notes=['Replace themes with approved biome assets where applicable. Relocate invalid candidates, do not blindly place.','Preserve existing useful content; candidates are gaps to fill, not mandatory duplicates.','Resolve real prefab and device references in live UEFN. No fake asset paths or invented editor APIs.','Landing candidates do not implement spawning or aerial deployment.'])
def validate(p):
    cx,cy=p['center_cm']; limit=p['size_m']*50
    assert len({x['id'] for x in p['points']})==len(p['points'])
    coords=[tuple(x['xy_cm']) for x in p['points']]
    assert len(set(coords))==len(coords)
    assert len(p['landing_candidate_xy_cm'])==50
    assert len(set(map(tuple,p['landing_candidate_xy_cm'])))==50
    assert all(abs(x-cx)<limit and abs(y-cy)<limit for x,y in coords+p['landing_candidate_xy_cm'])
    assert sum(x['role'].startswith('existing complete') for x in p['points'])==8
    assert sum(x['role'].startswith('native loot') for x in p['points'])==16
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--size',type=int,choices=[1000,1250,1500],default=1500)
    a.add_argument('--center-x-cm',type=float,default=0); a.add_argument('--center-y-cm',type=float,default=0)
    a.add_argument('--tier',choices=['core','expanded'],default='core')
    a.add_argument('--self-test',action='store_true'); args=a.parse_args()
    if args.self_test:
        for s in (1000,1250,1500):
            for t in ('core','expanded'):
                for x,y in ((0,0),(12345,-98765)):
                    p=make(s,x,y,t); validate(p); assert p==make(s,x,y,t)
        print('12 deterministic candidate-plan checks passed; live UEFN not tested.')
    else:
        if not all(math.isfinite(v) for v in (args.center_x_cm,args.center_y_cm)): a.error('center must be finite')
        p=make(args.size,args.center_x_cm,args.center_y_cm,args.tier); validate(p); print(json.dumps(p,indent=2))
