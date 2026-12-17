#include <sys/wait.h>
#include <sys/resource.h>
#include <unistd.h>
#include <cstdio>
#include <chrono>
#include <ctime>
int main(int argc,char**argv){
 if(argc<2)return 1;
 using namespace std::chrono;
 auto start=steady_clock::now();
 auto epoch=duration_cast<nanoseconds>(system_clock::now().time_since_epoch()).count();
 auto pid=fork();
 if(pid==0){execv(argv[1],argv+1);_exit(120);}
 if(pid<0)return 2;
 rusage u{};int code=0;
 if(wait4(pid,&code,0,&u)!=pid||!WIFEXITED(code)||WEXITSTATUS(code))return 3;
 auto wall=duration_cast<nanoseconds>(steady_clock::now()-start).count();
 auto sec=[](timeval tv){return tv.tv_sec+tv.tv_usec*1e-6;};
 printf("%d,%ld,%ld,%ld,%.6lf,%.6lf,%ld,%ld\n",pid,(long)epoch,(long)wall,u.ru_maxrss,sec(u.ru_utime),sec(u.ru_stime),u.ru_nvcsw,u.ru_nivcsw);
}
