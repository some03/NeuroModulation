#include <cuda_runtime.h>
#include <cmath>

__global__ void kinematics_kernel(const double* x, const double* y, int nt, int ns,
                                  double dt, double body_length, double* out) {
    const int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= nt) return;
    double cx = 0.0, cy = 0.0;
    for (int s = 0; s < ns; ++s) {
        const int i = t * ns + s;
        cx += x[i]; cy += y[i];
    }
    cx /= ns; cy /= ns;
    out[3 * t + 1] = cx;
    out[3 * t + 2] = cy;
    if (t + 1 >= nt) { out[3 * t] = 0.0; return; }

    const int i0 = t * ns, i1 = (t + 1) * ns;
    double ax0 = -(x[i0 + 1] - x[i0]);
    double ay0 = -(y[i0 + 1] - y[i0]);
    double ax1 = -(x[i1 + 1] - x[i1]);
    double ay1 = -(y[i1 + 1] - y[i1]);
    double n0 = sqrt(ax0 * ax0 + ay0 * ay0);
    double n1 = sqrt(ax1 * ax1 + ay1 * ay1);
    ax0 /= n0; ay0 /= n0; ax1 /= n1; ay1 /= n1;
    double ax = ax0 + ax1, ay = ay0 + ay1;
    const double an = sqrt(ax * ax + ay * ay);
    ax /= an; ay /= an;
    double cx1 = 0.0, cy1 = 0.0;
    for (int s = 0; s < ns; ++s) {
        const int i = i1 + s;
        cx1 += x[i]; cy1 += y[i];
    }
    cx1 /= ns; cy1 /= ns;
    out[3 * t] = ((cx1 - cx) * ax + (cy1 - cy) * ay) / (dt * body_length);
}

extern "C" int cuda_body_axis_metrics(const double* hx, const double* hy, int nt, int ns,
                                      double dt, double body_length, double* hout) {
    if (nt < 2 || ns < 2 || dt <= 0.0 || body_length <= 0.0) return -1;
    const size_t nbytes = static_cast<size_t>(nt) * ns * sizeof(double);
    const size_t obytes = static_cast<size_t>(nt) * 3 * sizeof(double);
    double *dx = nullptr, *dy = nullptr, *dout = nullptr;
    cudaError_t e = cudaMalloc(&dx, nbytes);
    if (e != cudaSuccess) return static_cast<int>(e);
    e = cudaMalloc(&dy, nbytes); if (e != cudaSuccess) { cudaFree(dx); return static_cast<int>(e); }
    e = cudaMalloc(&dout, obytes); if (e != cudaSuccess) { cudaFree(dx); cudaFree(dy); return static_cast<int>(e); }
    e = cudaMemcpy(dx, hx, nbytes, cudaMemcpyHostToDevice);
    if (e == cudaSuccess) e = cudaMemcpy(dy, hy, nbytes, cudaMemcpyHostToDevice);
    if (e == cudaSuccess) {
        kinematics_kernel<<<(nt + 127) / 128, 128>>>(dx, dy, nt, ns, dt, body_length, dout);
        e = cudaGetLastError();
    }
    if (e == cudaSuccess) e = cudaDeviceSynchronize();
    if (e == cudaSuccess) e = cudaMemcpy(hout, dout, obytes, cudaMemcpyDeviceToHost);
    cudaFree(dx); cudaFree(dy); cudaFree(dout);
    return static_cast<int>(e);
}

extern "C" int cuda_body_axis_device_name(char* name, int capacity) {
    if (capacity < 2) return -1;
    int device = 0;
    cudaError_t e = cudaGetDevice(&device);
    if (e != cudaSuccess) return static_cast<int>(e);
    cudaDeviceProp prop;
    e = cudaGetDeviceProperties(&prop, device);
    if (e != cudaSuccess) return static_cast<int>(e);
    int i = 0;
    for (; i < capacity - 1 && prop.name[i] != '\0'; ++i) name[i] = prop.name[i];
    name[i] = '\0';
    return 0;
}
