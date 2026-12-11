include(joinpath(@__DIR__, "../../Project_2026_Legacy_Cook279_Dynamics/scripts/run_worm_closed_loop.jl"))
using Statistics

const FOOD_AIA = ["AIAL","AIAR"]
const FOOD_PDF = ["AVBL","AVBR","PVPL","PVPR"]
const FOOD_Q = split("RIBL RIBR RIAL RIAR RIML RIMR AIYL AIYR")
const FOOD_MOD1 = split("AIYL AIYR RIFL RIFR ASIL ASIR")
const FOOD_PDFR = FOOD_Q
const FOOD_NSM_STATE_NAMES = ["n_NSML","n_NSMR","z_NSML","z_NSMR","h_5HT","p_PDF","rho_MOD1","rho_PDF","c_obs_NSML","c_obs_NSMR"]
food_sigmoid(x)=x>=0 ? 1/(1+exp(-x)) : (e=exp(x);e/(1+e))
function ingestion_proxy(c_f;p_eat=1.,K_f=.5)
    all(isfinite,(c_f,p_eat,K_f)) && c_f>=0 && 0<=p_eat<=1 && K_f>0 || error("invalid food parameters")
    p_eat*c_f/(K_f+c_f)
end
function neural_activity_proxy(s,ar,ad)
    length(s)==length(ar)==length(ad) || error("activity proxy dimensions differ")
    all(isfinite,s) && all(isfinite,ar) && all(isfinite,ad) && all(>(0),ar) && all(>(0),ad) || error("invalid activity proxy inputs")
    out=similar(s)
    for i in eachindex(s)
        ss=ar[i]/(ar[i]+2ad[i]); sm=ar[i]/(ar[i]+ad[i]); out[i]=clamp((s[i]-ss)/(sm-ss),0,1)
    end
    out
end
function food_pools(names,s,ar,ad)
    a=neural_activity_proxy(s,ar,ad); ix(ids)=[only(findall(==(id),names)) for id in ids]
    mean(a[ix(FOOD_AIA)]),mean(a[ix(FOOD_PDF)]),mean(a[ix(FOOD_Q)])
end
function food_rhs(y,qing,aAIA,aPDF,aQ)
    length(y)==10 || error("food state must have ten entries")
    all(isfinite,y) && all(isfinite,(qing,aAIA,aPDF,aQ)) && all(x->0<=x<=1,(qing,aAIA,aPDF,aQ)) || error("invalid food state/drive")
    n=@view y[1:2];z=@view y[3:4];h=y[5];p=y[6];rh=y[7];rp=y[8];co=@view y[9:10]
    dn=[(-n[k]+food_sigmoid(-1.5+3qing+.5aAIA-2aQ-2z[k]))/5 for k in 1:2]
    dz=(n.-z)./120;dh=(sum(n)/2-h)/10;dp=(aPDF-p)/30
    drh=food_rho_rhs(rh,h);drp=food_rho_rhs(rp,p)
    dco=(n.-co)./.5
    [dn;dz;dh;dp;drh;drp;dco]
end
food_release_rhs(release,activity,tau)= (activity-release)/tau
food_rho_rhs(rho,release;K=.5,tau=5.)=(release/(K+release)-rho)/tau
function food_currents(names,v,rhoH,rhoP;gH=.05,AP=2.,ECl=-48.)
    isfinite(gH) && gH>=0 && isfinite(AP) && AP>=0 && isfinite(ECl) || error("invalid neuromodulator gain")
    length(names)==length(v)==279 || error("modifier current requires the selected 279 cells")
    ih=zeros(279);ip=zeros(279)
    for id in FOOD_MOD1; i=only(findall(==(id),names)); ih[i]=-gH*rhoH*(v[i]-ECl); end
    for id in FOOD_PDFR; i=only(findall(==(id),names)); ip[i]=AP*rhoP; end
    ih,ip
end
function food_diagnostics()
    function nsteady(q)
        n=.5
        for _ in 1:2000;n=food_sigmoid(-1.5+3q-2n);end
        n
    end
    Dict("q_ing_low"=>ingestion_proxy(.1),"q_ing_high"=>ingestion_proxy(1.),"q_ing_p_eat_zero"=>ingestion_proxy(1.;p_eat=0.),
      "steady_n_low_aAIA_aQ_zero"=>nsteady(ingestion_proxy(.1)),"steady_n_high_aAIA_aQ_zero"=>nsteady(ingestion_proxy(1.)),
      "current_5HT_at_minus35_rho_half"=>-.05*.5*(-35-(-48)),"current_PDF_at_rho_half"=>2*.5)
end
