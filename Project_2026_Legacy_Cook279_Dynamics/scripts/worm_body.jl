using LinearAlgebra

"""Uniform 24-element rod; source equations from fixed modWorm body_dynamics.py."""
function body_parameters(;force_gain=1.0)
    isfinite(force_gain) && force_gain>=0 || error("force gain must be finite and nonnegative")
    n=24; h=ones(n); a=fill(.325,n); b=copy(a); E=600000.; rho=2.; alpha=1.; rho_f=2.; mu=.01; damping=0.; cn=2.
    area=pi.*a.^2; mass=rho.*area.*h; inertia=pi.*a.^4 ./4; J=Diagonal(rho.*inertia.*h); EI=E.*inertia
    vbar=E*pi*alpha^3/8; stiff=alpha.*a.^2 .* vbar; width=alpha.*a
    d=-(1 ./mass[1:end-1].+1 ./mass[2:end]); o=1 ./mass[2:end-1]
    trans=zeros(n,n); trans[1:end-1,1:end-1]=Matrix(Tridiagonal(o,d,o))\Matrix{Float64}(I,n-1,n-1)
    (;n,h,a,b,E,rho,alpha,rho_f,mu,damping,cn,area,mass,inertia,J,EI,vbar,stiff,width,trans,force_gain,force_scale=6000.)
end
function body_geometry(y,p)
    length(y)==52 || error("body state must have 52 elements")
    phi=@view y[3:26]; omega=@view y[29:52]; x=zeros(24); yy=zeros(24); vx=zeros(24); vy=zeros(24)
    x[1]=y[1]; yy[1]=y[2]; vx[1]=y[27]; vy[1]=y[28]
    for i in 2:24
        x[i]=x[i-1]+.5*p.h[i-1]*cos(phi[i-1])+.5*p.h[i]*cos(phi[i])
        yy[i]=yy[i-1]+.5*p.h[i-1]*sin(phi[i-1])+.5*p.h[i]*sin(phi[i])
        vx[i]=vx[i-1]-.5*p.h[i-1]*sin(phi[i-1])*omega[i-1]-.5*p.h[i]*sin(phi[i])*omega[i]
        vy[i]=vy[i-1]+.5*p.h[i-1]*cos(phi[i-1])*omega[i-1]+.5*p.h[i]*cos(phi[i])*omega[i]
    end
    nx=zeros(25); ny=zeros(25); nx[1]=x[1]-.5*p.h[1]*cos(phi[1]); ny[1]=yy[1]-.5*p.h[1]*sin(phi[1])
    for i in 1:24; nx[i+1]=x[i]+.5*p.h[i]*cos(phi[i]);ny[i+1]=yy[i]+.5*p.h[i]*sin(phi[i]);end
    (;x,y=yy,vx,vy,nx,ny)
end
function body_rhs(y,activity,p,t=0.)
    length(activity)==48 && all(isfinite,activity) && all(x->0<=x<=1,activity) || error("invalid 48-channel activation at time $t")
    all(isfinite,y) || error("nonfinite body state at time $t")
    phi=@view y[3:26]; omega=@view y[29:52]; maximum(abs.(diff(phi)))<=pi/2 || error("body angle difference exceeds pi/2 at time $t")
    geo=body_geometry(y,p); ct=cos.(phi); st=sin.(phi); vt=ct.*geo.vx.+st.*geo.vy; vn=.-st.*geo.vx.+ct.*geo.vy
    forces=activity.*(p.force_scale*p.force_gain); fd=(forces[1:23].+forces[2:24])./2; fv=(forces[25:47].+forces[26:48])./2
    b0=8 .*p.stiff[1:23].*p.width[1:23].^2; den=b0.-(fd.+fv).*p.h[1:23].^2
    i=findfirst(den .<= 0.1 .* b0); isnothing(i) || error("body bending denominator violates safety bound at t=$t interval=$i dorsal=$(fd[i]) ventral=$(fv[i])")
    target=4 .* (fd.-fv).*p.width[1:23]./den
    moment=zeros(24); moment[1:23]=p.EI[1:23].*(diff(phi).-target).+(2 .*p.b[1:23].^2 .*p.damping).*diff(omega)./p.h[1:23]
    md=[moment[1];diff(moment)]
    fn=(p.a.*p.rho_f.*p.cn.*abs.(vn)).*vn.+sqrt.(8 .*p.rho_f.*p.a.*p.mu.*abs.(vn)).*vn
    ft=2.7 .*sqrt.(2 .*p.rho_f.*p.a.*p.mu.*abs.(vn)).*vt
    wx=.-ft.*ct.+fn.*st; wy=.-ft.*st.-fn.*ct
    xd=[p.h[1:23]./p.mass[1:23].*wx[1:23].-p.h[2:24]./p.mass[2:24].*wx[2:24];0.]
    yd=[p.h[1:23]./p.mass[1:23].*wy[1:23].-p.h[2:24]./p.mass[2:24].*wy[2:24];0.]
    hh=Bidiagonal(p.h,p.h[2:end],:U); gh=Bidiagonal(p.h,p.h[2:end],:L)
    gc=(gh./2).*Bidiagonal(ct,ct[2:end],:L); gs=(gh./2).*Bidiagonal(st,st[2:end],:L)
    hc=(hh./2).*Bidiagonal([ct[1:end-1];0.],ct[2:end],:U); hs=(hh./2).*Bidiagonal([st[1:end-1];0.],st[2:end],:U)
    num=((-gc*p.trans)*hs+(gs*p.trans)*hc)*(omega.^2)+md+(gc*p.trans)*yd-(gs*p.trans)*xd
    denom=Matrix(p.J)-(gc*p.trans)*hc-(gs*p.trans)*hs
    ddphi=denom\num; cx=zeros(24); cy=zeros(24)
    for j in 2:24
        c1=ct[j-1]*omega[j-1]^2+st[j-1]*ddphi[j-1]; c2=ct[j]*omega[j]^2+st[j]*ddphi[j]
        s1=st[j-1]*omega[j-1]^2-ct[j-1]*ddphi[j-1]; s2=st[j]*omega[j]^2-ct[j]*ddphi[j]
        cx[j]=cx[j-1]-.5*p.h[j]*(c1+c2);cy[j]=cy[j-1]-.5*p.h[j]*(s1+s2)
    end
    ax=sum(p.h.*wx.-p.mass.*cx)/sum(p.mass); ay=sum(p.h.*wy.-p.mass.*cy)/sum(p.mass)
    rhs=[y[27:52];ax;ay;ddphi]; all(isfinite,rhs) || error("nonfinite body derivative at time $t")
    (;rhs,forces,target,denratio=den./b0,geo,curvature=diff(phi)./((p.h[1:23].+p.h[2:24])./2))
end
function body_step(y,activity,p,t,dt)
    k1=body_rhs(y,activity,p,t).rhs; k2=body_rhs(y.+dt/2 .*k1,activity,p,t+dt/2).rhs
    k3=body_rhs(y.+dt/2 .*k2,activity,p,t+dt/2).rhs; k4=body_rhs(y.+dt.*k3,activity,p,t+dt).rhs
    z=y.+dt/6 .* (k1.+2 .*k2.+2 .*k3.+k4);all(isfinite,z) || error("nonfinite body state at time $(t+dt)"); z
end
