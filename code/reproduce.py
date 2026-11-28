"""Reconstruct the article's numerical results from the distributed study tables."""
from pathlib import Path
from datetime import date
from itertools import product
from collections import Counter, defaultdict
from statistics import median
import csv, json, argparse
base=Path(__file__).resolve().parents[1]/"data"
args=argparse.ArgumentParser()
args.add_argument('--out',type=Path,default=base/'reconstructed');dest=args.parse_args().out
dest.mkdir(parents=True,exist_ok=True)
def read(file):
 with (base/file).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def sheet(name):return read('tables/'+name+'.csv')
def write(name,header,rows):
 with (dest/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(rows)
def elapsed(a,b):return (date.fromisoformat(b)-date.fromisoformat(a)).days
plans=sheet('Plans');cases=sheet('Case evidence');comp=sheet('Comparisons');cap=sheet('Capacity')
events=sheet('Decisions');land=sheet('Land and resources');fin=sheet('Financial decisions');histories=read('commitments.csv')
sites={r['Plan ID'] for r in histories};byplan={r['Plan ID']:r for r in plans}
assert len(sites)==34 and len(histories)==37
assert sites=={r['Plan or comparison ID'] for r in comp if r['Category']!='Comparison only'}
event_ids={r['Event ID'] for r in events}
assert len(event_ids)==len(events)
for h in histories:assert all(k in event_ids for k in h['Linked event IDs'].split(' | ') if k),h
frame={}
for place in ['Lübeck','Mengen','Struppen','Großmaischeid','Schweitenkirchen']:
 rr=[r for r in comp if r['Municipality']==place and (r['Eligible in principal group (1/0)']=='1' or r['Group']=='Schweitenkirchen agenda five')]
 def totals(rr):
  return (len(rr),*[sum(int(r[k]) for r in rr) for k in ['Continued (1/0)','Adopted (1/0)','Effect (1/0)']])
 frame[place,'Principal']=totals(rr)
 if place=='Mengen':frame[place,'Exclude Falkenweg']=totals([r for r in rr if r['Plan or comparison ID']!='P422'])
 if place=='Schweitenkirchen':
  n,c,a,e=totals(rr);frame[place,'Include candidate successor']=(n,c+1,a+1,e+1)
write('municipal-groups.csv',['Municipality','Identity rule','Eligible','Procedural continuation','New adoption','New effect'],[(*k,*v) for k,v in frame.items()])
state=defaultdict(list)
for r in plans:state[r['Land']].append(r)
weights={'Plans':[1]*len(cap),'Planned dwellings':[int(r['Planned dwellings']) for r in cap],'City affordability category':[int(r['City affordability category']) for r in cap]}
assert [r['Plan ID'] for r in cap]==['P348','P349','P416','P417','P418']
observed=[int(r['Adoption']=='Documented')+int(r['Legal effect']=='Documented') for r in cap]
def amounts(w,states):return (sum(v for v,s in zip(w,states) if s>=1),sum(v for v,s in zip(w,states) if s==2))
scenarios=[]
for b,k,s in product([1,2],range(3),range(3)):
 for label,w in weights.items():
  a,e=amounts(w,[2,2,b,k,s]);scenarios.append([b,k,s,label,a,e,a-e])
write('outcome-assignments.csv',['Bornkamp','Karkfeld','Schlutup','Weight','Adoption','Effect','Difference'],scenarios)
pairs=read('date-pairs.csv');intervals=[elapsed(r['adoption'],r['effect']) for r in pairs]
assert intervals==[int(r['calendar_days']) for r in pairs]
write('adoption-to-effect.csv',['Plan','Adoption','Effect','Calendar days'],[[r['plan'],r['adoption'],r['effect'],d] for r,d in zip(pairs,intervals)])
survey=sheet('Municipal survey')
# Published constants from S222, pp. 1–4, and S191, pp. 29–31. The repeat-use detail is independently summed.
survey_values={'Planning authorities contacted':170,'Responses':122,'Municipalities covered':1450,'Municipalities in Land':2301,'Single-use municipalities':313,'Reported stopped procedures':124}
survey_values['Repeat-use municipalities']=len(survey);survey_values['Repeat-use procedures']=sum(int(r['Reported procedures']) for r in survey)
survey_values['Municipalities reporting use']=313+len(survey);survey_values['Reported procedures']=313+survey_values['Repeat-use procedures']
survey_values['Repeat-use labels matched']=sum(int(r['Named register matches'])>0 for r in survey)
inputs={'Municipal potential':4.81,'Private potential':9.19,'Reserves':7.21,'Theoretical need':18.66}
checked=[]
for r in sheet('Results'):
 group,case,measure,basis=r['Analysis'],r['Case or scenario'],r['Measure'],r['Basis'];stage=1 if 'effect' in measure.lower() and 'less' not in measure else 0
 if group=='Coverage by Land':
  rr=state[case];v=len(rr) if measure=='Named plans' else sum(int(o[{'Later records':'Later record (1/0)','Complete relevant act':'Complete act (1/0)','Relevant passage':'Relevant passage (1/0)'}[measure]]) for o in rr)
 elif group=='Bounded frames':
  n,c,a,e=frame[case,'Principal'];v={'Named sites':sum(o['Municipality']==case for o in comp),'Eligible sites':n,'Continuation observed':c,'Adoption: lower bound':a,'Effect: lower bound':e,'Adoption: upper bound':n,'Effect: upper bound':n}[measure]
 elif group=='Identity sensitivity':
  place=case.split(' (')[0];code='Exclude Falkenweg' if 'excluded' in basis else 'Include candidate successor' if 'Uncertain' in basis else 'Principal'
  v=frame[place,code][{'Continued':1,'Adopted':2,'Legal effect':3}[measure]]
 elif group=='Lübeck capacity':
  w=weights[case];v=amounts(w,observed)[stage];v=v*100/sum(w) if 'coverage' in measure else v
 elif group=='Capacity sensitivity':
  w=weights['Planned dwellings'].copy();w[2]=0 if 'Exclude' in case else 245 if 'lower' in case else 345 if 'upper' in case else 349
  v=amounts(w,observed)[stage];v=v*100/sum(w) if 'coverage' in measure else v
 elif group in ['Missing-outcome bounds','Register-based bounds']:
  sel=[o for o in scenarios if o[3]==case and (group!='Register-based bounds' or o[0]==1)]
  j=6 if 'less' in measure else 4+stage;v=(min if 'lower' in measure else max)(o[j] for o in sel)
  if 'share' in measure:v=100*v/sum(weights[case])
 elif group=='Exact timing':
  row=next(x for x in pairs if case in x['plan'] or case.split(' (')[0] in x['plan'])
  v=elapsed(row['adoption'],row['effect'])
 elif group=='Mengen calculation inputs':v=inputs[measure]
 elif group=='Mengen assumptions':
  factor=float(case.split('%')[0])/100;available=4.81+factor*(9.19+7.21);v=available if measure=='Mobilizable area' else 18.66-available
 elif group=='Municipal survey':v=survey_values[measure]
 elif group=='Commitment sequence':v=elapsed('2024-09-12','2024-12-17')
 else:raise ValueError(r)
 assert abs(v-float(r['Value']))<.00001,(r,v)
 checked.append([group,case,measure,round(v,6)])
write('reconstructed-results.csv',['Analysis','Scope','Measure','Value'],checked)
summary={'candidates':len(plans),'explicit_original':sum('documented directly' in r['Original-route evidence'] for r in plans),'with_later_records':sum(int(r['Later record (1/0)']) for r in plans),'case_matrix':len(cases),'observations':len(events),'observations_on_named_plans':sum(r['Plan or comparison ID'] in byplan for r in events),'resource_records':len(land)+len(fin),'financial_observations':len(fin),'comparative_sites':len(sites),'site_subject_histories':len(histories),'municipalities':len({byplan[k]['Municipality'] for k in sites}),'states_in_comparison':len({byplan[k]['Land'] for k in sites}),'site_specific_affirmative':sum(r['Plan ID'] in sites and r['Commitment status']=='Affirmative' for r in cases),'explicit_land_obstacles':sum(r['Land-control obstacles']=='Affirmative' for r in cases),'within_frame_obstacles':sum(r['Plan ID'] in sites and r['Land-control obstacles']=='Affirmative' for r in cases),'complete_act_sites':sum(int(byplan[k]['Complete act (1/0)']) for k in sites),'intervals':[len(intervals),min(intervals),median(intervals),max(intervals)],'burwiesenstrasse_days':elapsed('2023-06-30','2025-04-03'),'gross_engineering_award_eur':float(next(r['Amount'] for r in fin if r['Observation ID']=='FR448')),'steinrader_north':[32+13,round(100*13/(32+13),2)],'steinrader_all':[32+13+4,round(100*13/(32+13+4),2)],'burwiesenstrasse_broader_continuation':len({r['Plan or comparison ID'] for r in comp if r['Municipality']=='Großmaischeid' and r['Continued (1/0)']=='1'} | {r['Plan ID'] for r in fin if r['Observation ID']=='FR448'}),'explicit_municipal_budget_condition_struppen':sum(r['Finding']=='Municipal cost sharing specified; budget condition added' for r in histories),'owner_financing_retained_struppen':sum(r['Finding']=='Owner financing retained and specified' for r in histories),'agreement_advanced_struppen':sum(r['Finding']=='Agreement advanced to approval' for r in histories),'later_terms_unconfirmed_struppen':sum(r['Municipality']=='Struppen' and r['Finding']=='Prior obligation only' for r in histories),'data_s1_results_verified':len(checked)}
from decimal import Decimal
components=[Decimal(r['EUR']) for r in read('bornkamp-costs.csv')]
earlier=next(Decimal(r['Amount']) for r in fin if r['Observation ID']=='FR4162023')
later=next(Decimal(r['Amount']) for r in fin if r['Observation ID']=='FR4162026')
assert sum(components)==earlier
summary['bornkamp_expenses']={'item_sum_eur':str(sum(components)),'later_approximate_total_eur':str(later),'approximate_change_thousand_eur':round((later-earlier)/1000),'quota_examples_2023_and_2026':[round(130*.3),round(280*.3),round(350*.3)]}
assert (summary['with_later_records'],summary['site_specific_affirmative'],summary['within_frame_obstacles'])==(170,27,4)
(dest/'summary.json').write_bytes((json.dumps(summary,indent=2,ensure_ascii=False)+'\n').encode('utf-8'))
print(json.dumps(summary,ensure_ascii=False))
