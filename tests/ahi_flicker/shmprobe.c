/* shmprobe <shmid> <seconds> <logfile>
 * Attaches to msposd's SysV OSD frame segment, polls frame_ready every 0.2 ms and logs
 * one line per new frame: t_ms frame_ready y_main_line, where y_main_line is the brightness
 * centroid of pixels >128 in the column band x=690..730 (left part of the main AHI line). */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <sys/shm.h>
typedef struct { uint32_t width, height; volatile uint32_t frame_ready, current_frame; uint8_t pad[56]; uint8_t data[]; } Ctl;
static double now_ms(void){ struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts); return ts.tv_sec*1e3+ts.tv_nsec/1e6; }
int main(int argc,char**argv){
  if(argc<4){fprintf(stderr,"usage: shmprobe shmid seconds logfile\n");return 1;}
  Ctl *c=(Ctl*)shmat(atoi(argv[1]),0,SHM_RDONLY); if(c==(void*)-1){perror("shmat");return 1;}
  FILE*f=fopen(argv[3],"w"); double t0=now_ms(), tend=t0+atof(argv[2])*1000; uint32_t last=c->frame_ready;
  size_t fs=(size_t)c->width*c->height*4;
  fprintf(f,"# t_ms frame_ready y_centroid bright_px_band\n");
  while(now_ms()<tend){
    uint32_t fr=c->frame_ready;
    if(fr!=last){
      double t=now_ms()-t0; const uint8_t*p=c->data+(size_t)c->current_frame*fs;
      double sy=0,sw=0; long n=0;
      for(uint32_t y=100;y<c->height-100;y++) for(uint32_t x=690;x<730;x++){
        const uint8_t*px=p+((size_t)y*c->width+x)*4; int v=px[0]>px[1]?px[0]:px[1]; v=v>px[2]?v:px[2];
        if(v>128){sy+=(double)y*v; sw+=v; n++;}
      }
      fprintf(f,"%.2f %u %.2f %ld\n",t,fr,sw>0?sy/sw:-1.0,n); last=fr;
    }
    struct timespec s={0,200000}; nanosleep(&s,NULL);
  }
  fclose(f); return 0;
}
