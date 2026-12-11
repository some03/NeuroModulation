"""Save raw and computational 279x279 matrices for reproducibility."""
import csv,hashlib,json,os,sys
from pathlib import Path
import numpy as np
OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[1]
REF=ROOT/'output/locomotion08_1/reference/modWorm';os.chdir(REF);sys.path.insert(0,str(REF))
from modWorm import utils,predefined_classes_nv
names=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]
def load(p):
 with p.open(newline='') as f:r=list(csv.reader(f))
 assert [x[0] for x in r[1:]]==names
 return np.asarray([[float(x) for x in row[1:]] for row in r[1:]])
refconn=np.load(ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz')
Ar=refconn['conn_syn'].astype(float);Br=refconn['conn_gap'].astype(float)
Ac=load(ROOT/'output/cook279/chemical_raw_279.csv');Bc=load(ROOT/'output/cook279/gap_raw_279.csv')
conn_gap,conn_syn=utils.construct_connectome_Varshney(str(ROOT/'data/NeuronConnect.xls'))
np.random.seed(8202026);prototype=predefined_classes_nv.CelegansWorm_NervousSystem_Julia(conn_gap,conn_syn)
E=prototype.network_Chemical[1].copy();refG=prototype.network_Chemical[0].copy();refH=prototype.network_Electrical.copy()
def trans(A,B):
 inc=A.sum(0);c=np.divide(A,inc[None,:],out=np.zeros_like(A),where=inc[None,:]>0).T
 s=(B+B.T)/2;np.fill_diagonal(s,0);d=s.sum(1);den=np.maximum(d[:,None],d[None,:])
 g=np.divide(.5*s,den,out=np.zeros_like(s),where=den>0)
 return c,g
R1c,R1g=trans(Ar,Br);R3c,R3g=trans(Ac,Bc)
G={
 'R0':(refG,refH), 'R1':(R1c,R1g), 'R2':(.1*Ac.T,.1*Bc.T), 'R3':(R3c,R3g),
 'S3':((refG.sum()/Ac.sum())*Ac.T,(refH.sum()/Bc.sum())*Bc.T)}
arrays={'cell_order':np.asarray(names,dtype='U'),'cook_chemical_raw_pre_rows_post_cols':Ac,
 'cook_gap_raw_pre_rows_post_cols':Bc,'reference_chemical_raw_pre_rows_post_cols':Ar,
 'reference_gap_raw_pre_rows_post_cols':Br,'chemical_reversal_post_rows_pre_cols_mV':E}
for p,(c,g) in G.items():arrays[p+'_gchem_nS_post_rows_pre_cols']=c;arrays[p+'_ggap_nS_post_rows_pre_cols']=g
np.savez_compressed(OUT/'connectome_matrices.npz',**arrays)

def checksum(c,g):return hashlib.sha256(np.ascontiguousarray(np.stack((c,g,E))).tobytes()).hexdigest()
hash_check={}
for p,(c,g) in G.items():
 hash_check[p]=checksum(c,g)
 if p in ('R0','R1','R2','R3','S3'):
  m=json.loads((OUT/p/'PLM_2000pA/run_manifest.json').read_text())
  hash_check[p+'_matches_profile_manifest']=m['conductance_sha256']==hash_check[p]
(OUT/'matrix_hash_checks.json').write_text(json.dumps(hash_check,indent=2)+'\n')
print(json.dumps(hash_check,indent=2))
