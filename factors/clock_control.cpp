#include <chrono>
#include <iostream>
#include <map>
int main(){
    using Clock=std::chrono::steady_clock;
    std::map<long long,unsigned> histogram;
    for(int t=0;t<100000;++t){
        auto a=Clock::now(),b=Clock::now();
        auto d=std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
        ++histogram[d];
    }
    std::cout<<"ns,count\n";for(auto [ns,n]:histogram)std::cout<<ns<<','<<n<<'\n';
}
