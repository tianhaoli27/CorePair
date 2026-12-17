#pragma once
#include <bits/stdc++.h>
#include <sys/resource.h>
#include <unistd.h>
#include <fcntl.h>
#include <malloc.h>
struct Tick {
 long long wall, cpu, delay, slices, minor, major, user, sys, voluntary, involuntary, arena, allocated, mapped;
};
static Tick readings[5];
static void record_tick(int slot){
 auto &v=readings[slot];
 timespec t{};
 clock_gettime(CLOCK_MONOTONIC,&t);v.wall=t.tv_sec*1000000000LL+t.tv_nsec;
 clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);v.cpu=t.tv_sec*1000000000LL+t.tv_nsec;
 rusage u{};getrusage(RUSAGE_THREAD,&u);v.minor=u.ru_minflt;v.major=u.ru_majflt;
 v.user=u.ru_utime.tv_sec*1000000LL+u.ru_utime.tv_usec;
 v.sys=u.ru_stime.tv_sec*1000000LL+u.ru_stime.tv_usec;
 v.voluntary=u.ru_nvcsw;v.involuntary=u.ru_nivcsw;
 char data[128]={};int fd=open("/proc/self/schedstat",O_RDONLY);
 if(fd>=0){
  if(read(fd,data,127)>0){long long run;sscanf(data,"%lld%lld%lld",&run,&v.delay,&v.slices);}
  close(fd);
 }
 if(!getenv("HEAP_COUNTS"))return;
 auto h=mallinfo2();v.arena=h.arena;v.allocated=h.uordblks;v.mapped=h.hblkhd;
}
struct Mark {
 int slot;
 ~Mark(){record_tick(slot);}
};
struct Save {
 ~Save(){
   if(!readings[0].wall)return;
   for(auto v:readings)fprintf(stderr,"%lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld\n",v.wall,v.cpu,v.delay,v.slices,v.minor,v.major,v.user,v.sys,v.voluntary,v.involuntary,v.arena,v.allocated,v.mapped);
 }
};
static Save emit;
