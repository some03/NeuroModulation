include(joinpath(@__DIR__, "../../Project_2026_Legacy_Cook279_Dynamics/scripts/run_worm_closed_loop.jl"))
using Random
const OBS_CELLS=split("ASHL ASHR SAADL SAADR SAAVL SAAVR RMDDL RMDDR RMDVL RMDVR SMDDL SMDDR SMDVL SMDVR RIVL RIVR SMBDL SMBDR SMBVL SMBVR AVAL AVAR AVBL AVBR")
const CTRL_CELLS=Dict("REV_DRIVE"=>split("AVAL AVAR AVDL AVDR AVEL AVER"),"D_PREP"=>split("SAADL SAADR"),"V_PREP"=>split("SAAVL SAAVR"),"D_TURN"=>split("SMDDL SMDDR RMDDL RMDDR"),"V_TURN"=>split("SMDVL SMDVR RMDVL RMDVR"))
sigmoid07(x)=x>=0 ? 1/(1+exp(-x)) : (y=exp(x);y/(1+y))
function odor_field(x,y; mode="boundary",width=.05,normal=(inv(sqrt(2.)),inv(sqrt(2.))),boundary=0.)
    all(isfinite,(x,y,width,normal[1],normal[2],boundary)) && width>0 || error("invalid odor field")
    mode=="zero" && return 0.;mode=="uniform" && return .5;mode=="boundary" || error("unknown odor field mode")
    abs(hypot(normal...)-1)<1e-12 || error("odor normal must be unit length")
    sigmoid07((2*log(9)/width)*(normal[1]*x+normal[2]*y-boundary))
end
odor_sense(q,b,gain=5.)=gain*max(q-.5*b,0.)
prob_ventral(d)=sigmoid07(4*d)
mutable struct OdorController
    state::String
    start_tick::Int
    above_ticks::Int
    events::Int
    side::String
    seed::Int
    rng::MersenneTwister
    eventlog::Vector{NamedTuple}
    forced_side::String
end
function OdorController(seed=1;forced_side="")
    forced_side in ("","D","V") || error("invalid forced side")
    OdorController("WAIT",0,0,0,"",seed,MersenneTwister(seed),NamedTuple[],forced_side)
end
function controller_tick!(c::OdorController,tick,aash,d,gamma;enabled=true)
    enabled || return
    if c.state=="WAIT"
        c.events>=1 && return
        c.above_ticks=aash>=.05 ? c.above_ticks+1 : 0
        if c.above_ticks>=11
            c.state="REV_DRIVE";c.start_tick=tick;c.events+=1
            push!(c.eventlog,(tick=tick,time_s=tick*.005,state=c.state,cause="ASH sustained",a_ASH=aash,above_ticks=c.above_ticks,d=missing,p_ventral=missing,u=missing,side="",forced_side=c.forced_side,seed=c.seed,gamma_D=gamma))
        end
    elseif c.state=="REV_DRIVE" && tick-c.start_tick>=100
        prob=prob_ventral(d);u=isempty(c.forced_side) ? rand(c.rng) : missing
        c.side=isempty(c.forced_side) ? (u<prob ? "V" : "D") : c.forced_side
        c.state="TURN_PREP";c.start_tick=tick
        push!(c.eventlog,(tick=tick,time_s=tick*.005,state=c.state,cause="direction selected",a_ASH=aash,above_ticks=c.above_ticks,d=d,p_ventral=prob,u=u,side=c.side,forced_side=c.forced_side,seed=c.seed,gamma_D=gamma))
    elseif c.state=="TURN_PREP" && tick-c.start_tick>=40
        c.state="TURN_DRIVE";c.start_tick=tick
        push!(c.eventlog,(tick=tick,time_s=tick*.005,state=c.state,cause="preparation complete",a_ASH=aash,above_ticks=c.above_ticks,d=d,p_ventral=missing,u=missing,side=c.side,forced_side=c.forced_side,seed=c.seed,gamma_D=gamma))
    elseif c.state=="TURN_DRIVE" && tick-c.start_tick>=150
        c.state="REFRACTORY";c.start_tick=tick
        push!(c.eventlog,(tick=tick,time_s=tick*.005,state=c.state,cause="turn drive complete",a_ASH=aash,above_ticks=c.above_ticks,d=d,p_ventral=missing,u=missing,side=c.side,forced_side=c.forced_side,seed=c.seed,gamma_D=gamma))
    elseif c.state=="REFRACTORY" && tick-c.start_tick>=400
        c.state="WAIT";c.start_tick=tick;c.above_ticks=0
        push!(c.eventlog,(tick=tick,time_s=tick*.005,state=c.state,cause="refractory complete",a_ASH=aash,above_ticks=0,d=d,p_ventral=missing,u=missing,side=c.side,forced_side=c.forced_side,seed=c.seed,gamma_D=gamma))
    end
end
function controller_current(c,names;enabled=true)
    current=zeros(length(names));(!enabled || c.state in ("WAIT","REFRACTORY")) && return current
    key=c.state=="REV_DRIVE" ? "REV_DRIVE" : c.side*(c.state=="TURN_PREP" ? "_PREP" : "_TURN")
    gain=c.state=="TURN_PREP" ? 5. : 10.
    for name in CTRL_CELLS[key]
        i=findfirst(==(name),names);isnothing(i) && error("controller cell missing: $name");current[i]=gain
    end
    current
end
function steering(body,p)
    g=body_geometry(body,p); dx=g.nx[1]-g.nx[end];dy=g.ny[1]-g.ny[end];hypot(dx,dy)>1e-12 || error("body endpoints coincide")
    head=atan(-sin(body[3]),-cos(body[3])); whole=atan(dy,dx); gamma=mod(whole-head+pi,2pi)-pi
    (;head,whole,gamma,head_x=g.nx[1],head_y=g.ny[1],com_x=sum(g.x)/24,com_y=sum(g.y)/24)
end
function odor_continuous(y,ctrl,sys,p;fieldmode="boundary",gain=5.,fixed_position=false,nmj_gain=1.,t=0.)
    length(y)==654 || error("expected 654 continuous states")
    v=@view y[1:279];body=@view y[559:610]; z=@view y[611:628]; b=y[629]; d=y[630];obs=@view y[631:654]
    steer=steering(body,p); x=fixed_position ? 0. : steer.head_x/24; yfield=fixed_position ? 0. : steer.head_y/24
    q=odor_field(x,yfield;mode=fieldmode); bdot=(q-b)/2; khead=sum(diff(body[3:6]))*24/3; ddot=((q-b)*khead-d)/2
    isfinite(gain) && gain>=0 && isfinite(nmj_gain) && nmj_gain>=0 || error("invalid odor or NMJ gain")
    sensory=zeros(279);for i in sys.ashindices;sensory[i]=odor_sense(q,b,gain);end
    fb_source,fb=feedback(body,z,sys,.1);a=muscle_activation(v,sys).*nmj_gain
    bd=body_rhs(body,a,p,t); dv=zeros(279);ds=zeros(279);leak=zeros(279);chem=zeros(279);gap=zeros(279)
    rhs_coupled!(dv,ds,v,@view(y[280:558]),sensory.+ctrl.+fb,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
    obsindices=sys.obsindices
    obsrate=[(clamp((v[i]-sys.v[i])/5,0,1)-obs[j])/.5 for (j,i) in enumerate(obsindices)]
    dy=[dv;ds;bd.rhs;(fb_source.-z)./.05;bdot;ddot;obsrate]
    all(isfinite,dy) || error("nonfinite coupled odor derivative")
    (;dy,q,b,d,khead,sensory,fb,a,leak,chem,gap,steer)
end
