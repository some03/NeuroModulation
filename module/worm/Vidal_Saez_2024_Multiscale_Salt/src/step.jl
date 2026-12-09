module VidalSaezSalt
export step
function step(dag, pkc, unc64, c, cprev, cexp, dt; derivative_scale=5.0, dag_tau=0.5, pkc_tau=2.0, pkc_width=20.0, unc_tau=2.0)
    dc = (c-cprev)/dt
    dag_target = clamp(-dc/derivative_scale,-1.0,1.0)
    dag += dt/dag_tau*(dag_target-dag)
    pkc_target = 1/(1+exp(-clamp((cexp-c)/pkc_width,-40.0,40.0)))
    pkc += dt/pkc_tau*(pkc_target-pkc)
    unc64 += dt/unc_tau*(pkc-unc64)
    return dag,pkc,unc64,dc
end
end
