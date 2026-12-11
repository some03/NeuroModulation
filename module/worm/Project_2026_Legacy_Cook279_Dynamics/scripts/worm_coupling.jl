include("worm_membrane_core.jl")
using NPZ

"""Convert pre-row/post-column chemical and raw gap matrices into conductances."""
function convert_coupling(A,B,mask,gchem,ggap)
    size(A)==size(B)==size(mask) || error("matrix dimensions differ")
    n=size(A,1); size(A,2)==n || error("matrices must be square")
    all(isfinite,A) && all(isfinite,B) && all(>=(0),A) && all(>=(0),B) || error("invalid raw weights")
    all(x->x==0 || x==1,mask) || error("mask must contain only 0 and 1")
    isfinite(gchem) && gchem>=0 && isfinite(ggap) && ggap>=0 || error("invalid gain")
    W=zeros(n,n); E=-48.0.*mask; totals=vec(sum(A;dims=1))
    for j in 1:n, i in 1:n
        totals[i]>0 && (W[j,i]=gchem*A[j,i]/totals[i])
    end
    S=(B+transpose(B))/2
    for i in 1:n; S[i,i]=0; end
    d=vec(sum(S;dims=2)); H=zeros(n,n)
    for i in 1:n, j in 1:n
        max(d[i],d[j])>0 && (H[i,j]=ggap*S[i,j]/max(d[i],d[j]))
    end
    W,H,E
end
function edges_for(W,H,E)
    n=size(W,1); chem=NamedTuple{(:pre,:post,:g,:E),Tuple{Int,Int,Float64,Float64}}[]; gap=NamedTuple{(:a,:b,:g),Tuple{Int,Int,Float64}}[]
    for j in 1:n, i in 1:n
        W[j,i]>0 && push!(chem,(pre=j,post=i,g=W[j,i],E=E[j,i]))
        j<i && H[j,i]>0 && push!(gap,(a=j,b=i,g=H[j,i]))
    end
    chem,gap
end
function reference_state(C,g,EL,ar,ad,W,H,E)
    n=length(g); s=ar./(ar.+2 .*ad); L=zeros(n,n); b=g.*EL
    for i in 1:n
        L[i,i]=g[i]+sum(H[i,:])+sum(W[:,i].*s)
        b[i]+=sum(W[:,i].*s.*E[:,i])
        for j in 1:n; L[i,j]-=H[i,j]; end
    end
    v=L\b; v,s
end
function currents!(leak,chem,gap,v,s,g,EL,ce,ge)
    @. leak=g*(v-EL)
    fill!(chem,0); fill!(gap,0)
    for e in ce; chem[e.post]+=e.g*s[e.pre]*(v[e.post]-e.E); end
    for e in ge
        x=e.g*(v[e.a]-v[e.b]); gap[e.a]+=x; gap[e.b]-=x
    end
end
function rhs_coupled!(dv,ds,v,s,I,C,g,EL,theta,ar,ad,beta,ce,ge,leak,chem,gap)
    currents!(leak,chem,gap,v,s,g,EL,ce,ge)
    for i in eachindex(v)
        dv[i]=(I[i]-leak[i]-chem[i]-gap[i])/C[i]
        r=1/(1+exp(-beta[i]*(v[i]-theta[i])))
        ds[i]=ar[i]*r*(1-s[i])-ad[i]*s[i]
    end
end
function simulate_coupled(C,g,EL,ar,ad,beta,theta,v0,s0,W,H,E,dt,nsteps,stride,stimuli)
    n=length(C); ce,ge=edges_for(W,H,E)
    all(isfinite,vcat(C,g,EL,ar,ad,beta,theta,v0,s0)) && all(>(0),C) && all(>(0),g) && all(>(0),ar) && all(>(0),ad) && all(>(0),beta) || error("invalid cell parameters")
    rate=max(maximum((g.+vec(sum(W;dims=1)).+2 .*vec(sum(H;dims=2)))./C),maximum(ar.+ad))
    isfinite(dt) && dt>0 && dt*rate<=0.25 || error("dt violates coupled rate limit: $(dt*rate)")
    nsteps>0 && stride>0 && nsteps%stride==0 || error("invalid timing")
    nr=div(nsteps,stride)+1; t=zeros(nr); V=zeros(nr,n); S=zeros(nr,n); II=zeros(nr,n); L=zeros(nr,n); Q=zeros(nr,n); G=zeros(nr,n)
    v=copy(v0); s=copy(s0); I=zeros(n); leak=zeros(n); chem=zeros(n); gap=zeros(n)
    kv=[zeros(n) for _ in 1:4]; ks=[zeros(n) for _ in 1:4]; tmpv=zeros(n); tmps=zeros(n)
    for step in 0:nsteps
        fill!(I,0)
        for e in stimuli; e.start<=step<e.stop && (I[e.index]+=e.amplitude); end
        if step%stride==0
            z=div(step,stride)+1; t[z]=step*dt; currents!(leak,chem,gap,v,s,g,EL,ce,ge)
            V[z,:]=v; S[z,:]=s; II[z,:]=I; L[z,:]=leak; Q[z,:]=chem; G[z,:]=gap
        end
        step==nsteps && break
        rhs_coupled!(kv[1],ks[1],v,s,I,C,g,EL,theta,ar,ad,beta,ce,ge,leak,chem,gap)
        @. tmpv=v+dt/2*kv[1]; @. tmps=s+dt/2*ks[1]
        rhs_coupled!(kv[2],ks[2],tmpv,tmps,I,C,g,EL,theta,ar,ad,beta,ce,ge,leak,chem,gap)
        @. tmpv=v+dt/2*kv[2]; @. tmps=s+dt/2*ks[2]
        rhs_coupled!(kv[3],ks[3],tmpv,tmps,I,C,g,EL,theta,ar,ad,beta,ce,ge,leak,chem,gap)
        @. tmpv=v+dt*kv[3]; @. tmps=s+dt*ks[3]
        rhs_coupled!(kv[4],ks[4],tmpv,tmps,I,C,g,EL,theta,ar,ad,beta,ce,ge,leak,chem,gap)
        @. v+=dt/6*(kv[1]+2*kv[2]+2*kv[3]+kv[4]); @. s+=dt/6*(ks[1]+2*ks[2]+2*ks[3]+ks[4])
        all(isfinite,v) && all(isfinite,s) || error("non-finite state at step $step")
        all(x->-1e-10<=x<=1+1e-10,s) || error("gate out of range at step $step")
    end
    (time=t,V=V,S=S,I=II,leak=L,chem=Q,gap=G,rate=rate)
end
