#pragma once
#include <bits/stdc++.h>
namespace cut {
using Id=int;
using Num=uint64_t;
struct Clause {Id owner, need, start, end;};
struct Witness {Id input, a, b;};
struct Model {
    int n, m;
    std::vector<Clause> cs;
    std::vector<Witness> ws;
    Model(int rows,int inputs):n(rows),m(inputs) {}
    void clause(int row,int need){int t=int(ws.size());cs.push_back({row,need,t,t});}
    void witness(int input,int a=-1,int b=-1){ws.push_back({input,a,b});cs.back().end++;}
};
struct Answer{
    std::vector<Num> data;
    Num Q=0,B=0,K=0,single=0,mem=0;
};
struct Clock {
    static Num now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
    Num start=now();
    std::map<std::string,Num> log;
    void mark(std::string label){auto t=now();log[label]=t-start; start=t;}
};
Answer solve(const Model& s,const std::vector<int>& bank,int mode,Clock& clk);
Answer evaluate(std::string graph,int k,int want,int mode,Clock& clk,std::vector<int>& bank);
}
