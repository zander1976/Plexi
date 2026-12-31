// 21k: a sum of 784 floats, 25,600 times, as the first layer of examples/five. In order, in 8 lanes, and in 8 lanes with NEON.
// The last two give the same bits. cc -O2 -ffp-contract=off bench/lanes.c -o /tmp/lanes && /tmp/lanes

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <arm_neon.h>
#define R 25600
#define N 784
static float x[100*N], w[256*(N+1)], out[R];
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
__attribute__((noinline)) void seq(void){for(int i=0;i<R;i++){const float*a=x+i/256*N,*b=w+(i%256)*(N+1);float t=b[N];for(int j=0;j<N;j++)t=t+a[j]*b[j];out[i]=t;}}
__attribute__((noinline)) void lanes(void){for(int i=0;i<R;i++){const float*a=x+i/256*N,*b=w+(i%256)*(N+1);float t[8]={0};for(int j=0;j<N;j+=8)for(int k=0;k<8;k++)t[k]=t[k]+a[j+k]*b[j+k];out[i]=b[N]+(((t[0]+t[1])+(t[2]+t[3]))+((t[4]+t[5])+(t[6]+t[7])));}}
__attribute__((noinline)) void neon(void){for(int i=0;i<R;i++){const float*a=x+i/256*N,*b=w+(i%256)*(N+1);float32x4_t p=vdupq_n_f32(0),q=p;for(int j=0;j<N;j+=8){p=vaddq_f32(p,vmulq_f32(vld1q_f32(a+j),vld1q_f32(b+j)));q=vaddq_f32(q,vmulq_f32(vld1q_f32(a+j+4),vld1q_f32(b+j+4)));}
 float t[8];vst1q_f32(t,p);vst1q_f32(t+4,q);out[i]=b[N]+(((t[0]+t[1])+(t[2]+t[3]))+((t[4]+t[5])+(t[6]+t[7])));}}
int main(){for(int i=0;i<100*N;i++)x[i]=(rand()%256)/255.f;for(int i=0;i<256*(N+1);i++)w[i]=(rand()/(float)RAND_MAX-.5f)*.1f;
 void(*f[3])(void)={seq,lanes,neon};const char*n[3]={"in order","8 lanes, plain C","8 lanes, NEON"};float keep[R];
 for(int k=0;k<3;k++){f[k]();double b=now();for(int r=0;r<20;r++)f[k]();double ms=(now()-b)/20;
  if(k==1)for(int i=0;i<R;i++)keep[i]=out[i]; int same=1; if(k==2)for(int i=0;i<R;i++)same&=keep[i]==out[i];
  printf("%-18s %6.2f ms%s\n",n[k],ms,k==2?(same?"  same bits as plain lanes":"  DIFFERENT"):"");}}
