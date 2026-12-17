#include "api.hpp"
#include <openssl/sha.h>
#include <sys/resource.h>
using namespace std;
using namespace cut;
template<class T> string hash_vector(const vector<T>& a){
    unsigned char b[32];
    SHA256((const unsigned char*)a.data(),a.size()*sizeof(T),b);
    ostringstream out;
    for(auto x:b)out<<setw(2)<<setfill('0')<<hex<<int(x);
    return out.str();
}
int main(int argc,char** argv){
    if(argc<5)return 1;
    Clock clk;vector<int> bank;
    auto a=evaluate(argv[1],stoi(argv[2]),stoi(argv[3]),stoi(argv[4]),clk,bank);
    clk.mark("release_ns");
    assert(a.data.size()%2==0);
    auto n=a.data.size()/2;
    cut::Num h=0, excess_vertices=0;
    for(size_t i=0;i<n;i++)if(a.data[n+i]){++excess_vertices;h+=a.data[i]==0;}
    assert(accumulate(a.data.begin(),a.data.begin()+n,Num(0))==a.single);
    assert(accumulate(a.data.begin()+n,a.data.end(),Num(0))==a.B);
    string sha=hash_vector(a.data),b=hash_vector(bank);
    if(argc==6){
        ofstream f(argv[5],ios::binary);f.exceptions(ios::badbit|ios::failbit);
        f.write((const char*)a.data.data(),a.data.size()*sizeof(Num));
    }
    clk.mark("check_ns");
    struct rusage u{};getrusage(RUSAGE_SELF,&u);
    cout<<"{\"n\":"<<n<<",\"bank\":"<<bank.size()<<",\"bank_sha\":\""<<b<<"\",\"sha\":\""<<sha<<"\",\"rss_kib\":"<<u.ru_maxrss;
    cout<<",\"Q\":"<<a.Q<<",\"B\":"<<a.B<<",\"K\":"<<a.K<<",\"M\":"<<a.single<<",\"extra_rows\":"<<excess_vertices<<",\"hidden\":"<<h;
    for(auto& [name,t]:clk.log)cout<<",\""<<name<<"\":"<<t;
    cout<<"}\n";
}
