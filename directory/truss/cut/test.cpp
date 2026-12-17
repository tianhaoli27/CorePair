#include "api.hpp"
#ifndef CERTIFY
#error Compile this checker with -DCERTIFY.
#endif
using namespace std;
using cut::Model;
using cut::Num;
using State=vector<unsigned char>;
using Event=array<int,3>;
static vector<Event> emitted;
static string label;
void check(bool ok,const string& why) {
    if(!ok) throw runtime_error(label+" "+why);
}
namespace cut {
void record(int a,int b,int row){
    emitted.push_back({min(a,b),max(a,b),row});
}
}

// Start every request at the top. Evaluate all clauses against the old state
// before committing any changes to the current frontier.
State recount(const Model& s,int x=-1,int y=-1) {
    State alive(s.n,1),next(s.n);
    while(true){
        next=alive;
        for(auto c:s.cs)if(alive[c.owner]){
            int sum=0;
            for(int i=c.start;i<c.end;i++){
                auto w=s.ws[i];
                if(w.input>=0&&(w.input==x||w.input==y))continue;
                if((w.a<0||alive[w.a])&&(w.b<0||alive[w.b]))sum++;
            }
            if(sum<c.need)next[c.owner]=0;
        }
        if(alive==next)return alive;
        alive.swap(next);
    }
}
struct Totals {
    Num models{},cases{},empty{},proper{},singles{},pairs{},singleton_cells{},pair_cells{};
    Num one{},q{},b{},events1{},events2{},savings{};
    void show(string title){
        cout<<"{\"family\":\""<<title<<"\",\"models\":"<<models<<",\"banks\":"<<cases
            <<",\"empty_banks\":"<<empty<<",\"proper_nonempty_banks\":"<<proper
            <<",\"singles\":"<<singles<<",\"pairs\":"<<pairs
            <<",\"singleton_row_cells\":"<<singleton_cells<<",\"pair_row_cells\":"<<pair_cells
            <<",\"single_loss\":"<<one<<",\"Q\":"<<q<<",\"B\":"<<b
            <<",\"mode1_events\":"<<events1<<",\"mode2_events\":"<<events2
            <<",\"mode2_reduction_in_K\":"<<savings<<",\"mismatches\":0}\n";
    }
};
static string show(Event x){
    return "("+to_string(x[0])+","+to_string(x[1])+","+to_string(x[2])+")";
}
void test(const Model&s,const vector<int>&bank,string caseid,Totals&counts){
    label=move(caseid);
    counts.cases++;counts.empty+=bank.empty();
    counts.proper+=!bank.empty()&&bank.size()<size_t(s.m);
    check(set<int>(bank.begin(),bank.end()).size()==bank.size(),"repeated inputs");
    vector<State> single;
    vector<Event> truth;
    vector<Num> ledger(2*s.n);
    Num Q=0,B=0,A=0;
    for(auto e:bank){
        check(e>=0&&e<s.m,"raw ID");
        auto lost=recount(s,e);
        for(int v=0;v<s.n;v++)if(!lost[v]){ledger[v]++;A++;}
        single.push_back(move(lost));
        counts.singleton_cells+=s.n;
        counts.singles++;
    }
    for(size_t i=0;i<bank.size();i++)for(size_t j=i+1;j<bank.size();j++){
        auto z=recount(s,bank[i],bank[j]);
        bool hit=false;
        for(int v=0;v<s.n;v++){
            check(!z[v]||(single[i][v]&&single[j][v]),"monotonicity");
            if(!z[v]&&single[i][v]&&single[j][v]){
                hit=true;
                truth.push_back({min(bank[i],bank[j]),max(bank[i],bank[j]),v});
                ledger[v+s.n]++;B++;
            }
        }
        Q+=hit;counts.pairs++;counts.pair_cells+=s.n;
    }
    sort(truth.begin(),truth.end());
    counts.one+=A;counts.q+=Q;counts.b+=B;
    for(int mode:{1,2}){
        label+=" mode="+to_string(mode);
        emitted.clear();cut::Clock watch;
        auto got=cut::solve(s,bank,mode,watch);
        sort(emitted.begin(),emitted.end());
        if(truth!=emitted){
            size_t a=0;
            while(a<min(truth.size(),emitted.size())&&truth[a]==emitted[a])++a;
            check(false,"first differing triple at "+to_string(a)+" expected "+
                (a<truth.size()?show(truth[a]):"EOF")+" actual "+
                (a<emitted.size()?show(emitted[a]):"EOF"));
        }
        check(got.data.size()==ledger.size(),"ledger width");
        for(size_t v=0;v<ledger.size();v++)if(ledger[v]!=got.data[v])
            check(false,"slot "+to_string(v)+" expected "+to_string(ledger[v])+" actual "+to_string(got.data[v]));
        check(got.single==A,"sum of singleton exits");
        check(got.Q==Q,"distinct pairs");
        check(got.B==B,"row excess");
        check(got.K<=Q&&Q<=B,"K,Q,B order");
        if(mode==1){counts.events1+=emitted.size();check(got.K==Q,"ungrouped K");}
        else{counts.events2+=emitted.size();counts.savings+=Q-got.K;}
        label.erase(label.size()-7);
    }
}
void cases(const Model&s,const string&name,Totals&counts,mt19937&rng,bool extras=false){
    counts.models++;
    label=name;
    for(auto c:s.cs){
        check(c.owner>=0&&c.owner<s.n&&c.need>=1&&c.need<=c.end-c.start,"clause");
        for(int i=c.start;i<c.end;i++){
            auto t=s.ws[i];
            check(t.input>=-1&&t.input<s.m&&t.a>=-1&&t.a<s.n&&t.b>=-1&&t.b<s.n,"atom");
        }
    }
    check(recount(s)==State(s.n,1),"baseline");
    vector<int> bank(s.m);iota(bank.begin(),bank.end(),0);
    test(s,bank,name+" full",counts);
    if(!bank.empty()){
        shuffle(bank.begin(),bank.end(),rng);
        bank.resize(rng()%bank.size());
        sort(bank.begin(),bank.end());
        test(s,bank,name+" subset",counts);
    }
    if(extras){
        test(s,{},name+" empty",counts);
        vector<int> reverse;
        for(int i=s.m-1;i>=0;i-=2)reverse.push_back(i);
        test(s,reverse,name+" reversed sparse",counts);
    }
}
void atlas(const char* path,Totals&counts,mt19937&rng) {
    ifstream in(path);
    int id,n,m,seen=0;
    while(in>>id>>n>>m){
        check(id==seen++&&n>=0&&n<=7,"atlas index");
        vector<pair<int,int>> edges(m);
        for(auto&[a,b]:edges)check(bool(in>>a>>b),"atlas edge");
        for(int k=1;k<=max(1,n);k++){
            State rows(n,1);
            for(;;){
                vector<int> d(n);
                for(auto [a,b]:edges)if(rows[a]&&rows[b]){++d[a];++d[b];}
                bool any=false;
                for(int a=0;a<n;a++)if(rows[a]&&d[a]<k){rows[a]=0;any=true;}
                if(!any)break;
            }
            vector<int> ix(n,-1);int nr=0;
            for(int a=0;a<n;a++)if(rows[a])ix[a]=nr++;
            vector<pair<int,int>> core;
            for(auto [a,b]:edges)if(rows[a]&&rows[b])core.emplace_back(ix[a],ix[b]);
            Model s(nr,int(core.size()));
            for(int v=0;v<nr;++v){
                s.clause(v,k);
                for(int e=0;e<s.m;e++){
                    auto [a,b]=core[e];
                    if(v==a)s.witness(e,b);
                    if(v==b)s.witness(e,a);
                }
            }
            cases(s,"atlas "+to_string(id)+" k="+to_string(k),counts,rng);
        }
    }
    check(seen==1253&&in.eof(),"incomplete graph sequence");
}
void handcrafted(Totals&c,mt19937&rng){
    vector<Model> samples{{0,0},{4,0},{0,4},{4,3}};
    Model taut(2,0);taut.clause(1,2);taut.witness(-1,0);taut.witness(-1,-1,1);samples.push_back(taut);
    // Two simultaneously broken antecedents disable a single witness ID.
    Model repeated(3,3);
    for(int v:{0,1}){repeated.clause(v,1);repeated.witness(0);}
    repeated.clause(2,1);repeated.witness(-1,0,1);repeated.witness(2);
    samples.push_back(repeated);
    // Equal first losses, distinct direct effects on the other surviving row.
    Model scar(2,3);
    scar.clause(0,2);scar.witness(0);scar.witness(1);
    scar.clause(1,1);scar.witness(1);scar.witness(2);
    samples.push_back(scar);
    // Two classes decompose a single hit into all member combinations.
    Model shared(6,6);
    for(int v=0;v<2;v++){
        shared.clause(v,3);for(int i=0;i<3;i++)shared.witness(v*3+i);
    }
    for(int v=2;v<6;v++){
        shared.clause(v,1);shared.witness(-1,0);shared.witness(-1,1);
        shared.clause(v,1);shared.witness(-1,v==5?2:v+1);
    }
    samples.push_back(shared);
    // A pair can be discovered by several obligations and along a positive cycle.
    Model cycle(3,5);
    for(int v=0;v<3;v++){
        cycle.clause(v,2);cycle.witness(0,v);cycle.witness(2);cycle.witness(-1);
        cycle.clause(v,1);cycle.witness(-1,(v+1)%3);
    }
    samples.push_back(cycle);
    for(size_t i=0;i<samples.size();i++)cases(samples[i],"fixture "+to_string(i),c,rng,true);
}
void generated(Totals&c,mt19937&rng){
    for(int z=0;z<5000;z++){
        int row_count=1+rng()%10;int inputs=rng()%11;
        Model s(row_count,inputs);
        for(int v=0;v<s.n;v++){
            int count=1+rng()%3;
            for(int i=0;i<count;i++){
                int width=1+rng()%6;
                s.clause(v,1+rng()%width);
                for(int j=0;j<width;j++){
                    int e=s.m&&rng()%4?int(rng()%s.m):-1;
                    int a=rng()%3?int(rng()%s.n):-1;
                    int b=rng()%2?int(rng()%s.n):-1;
                    if(i==0&&j==0&&z%3==0){a=(v+1)%s.n;b=(v+s.n-1)%s.n;}
                    s.witness(e,a,b);
                }
            }
        }
        cases(s,"random "+to_string(z),c,rng,z%7==0);
    }
}
int main(int argc,char**argv)try{
    if(argc!=2)throw runtime_error("input path required");
    mt19937 rng(20261213);
    Totals f,a,r;
    handcrafted(f,rng);f.show("fixtures");
    atlas(argv[1],a,rng);a.show("atlas");
    generated(r,rng);r.show("systems");
    cout<<"{\"seed\":20261213,\"atlas_graphs\":1253,\"modes\":[1,2],\"status\":\"PASS\"}\n";
}catch(const exception&e){
    cerr<<"FAIL "<<e.what()<<'\n';return 1;
}
