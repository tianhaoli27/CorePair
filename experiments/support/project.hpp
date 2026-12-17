#pragma once
using I=factors::Id;
using Store=factors::Index;
constexpr I S=factors::quiet_tag, nil=~I(0);
struct SupportRecord {I first=nil,second=nil,deg=0;};
struct Frequency {I deg,count;};
static_assert(sizeof(SupportRecord)==12 && sizeof(Frequency)==8);
struct List {
    vector<u64> off;
    vector<I> v;
    auto row(I i) const {return span<const I>(v).subspan(off[i],off[i+1]-off[i]);}
    void copy(const factors::Rows& x){off=x.off;v=x.v;}
};
struct Directory {
    I m=0,k=0;
    array<char,64> snapshot;
    vector<I> nodes,degrees,rank0;
    vector<u64> bits,keys;
    vector<SupportRecord> entries;
    vector<Frequency> freq;
    List singles,extras,members,stars;
    I locate(I e)const {
        auto mask=1ULL<<(e&63);
        auto word=bits[e>>6];
        return (word&mask)?rank0[e>>6]+popcount(word&(mask-1)):nil;
    }
    I token(I r)const{
        if(r==nil)return nil;
        I a=entries[r].first;
        return (a&S)?(r|S):a;
    }
    void pack(const Store& x) {
        check(x.identity.snapshot.size()==64 && x.edges.size()<S && x.centers.size()<S);
        m=x.edges.size();k=x.identity.k;
        copy_n(x.identity.snapshot.data(),64,snapshot.data());
        nodes=x.nodes;degrees=x.degrees;keys=x.keys;
        singles.copy(x.singles);extras.copy(x.extras);members.copy(x.members);stars.copy(x.stars);
        bits.resize((size_t(m)+63)/64);
        auto mark=[&](I e){bits[e/64]|=1ULL<<(e%64);};
        for(I e=0;e<m;e++)if(!(x.edges[e].group&S))mark(e);
        for(auto a:keys)if(I(a)&S)mark(I(a)^S);
        for(I e:members.v)mark(e);
        I c=0;
        for(auto word:bits){rank0.push_back(c);c+=popcount(word);}
        entries.resize(c);
        // The complement enters the degree policy through a frequency table.
        vector<I> hist(2ULL*nodes.size()+1);
        for(I e=0,j=0;e<m;++e){
            auto [u,v,a]=x.edges[e];
            I d=degrees[u]+degrees[v];
            if((bits[e>>6]>>(e&63))&1){
                auto& row=entries[j++];
                row.deg=d;
                if(!(a&S))row.first=a;
                else check(a==(S|e));
            }else ++hist[d];
        }
        for(I d=0;d<hist.size();d++)if(hist[d])freq.push_back({d,hist[d]});
        for(I i=0;i<x.centers.size();++i){
            for(u64 j=members.off[i];j<members.off[i+1];++j){
                I r=locate(members.v[j]);check(r!=nil);
                members.v[j]=r;
                auto& a=entries[r];
                if(a.first==nil)a.first=i|S;
                else {check((a.first&S) && a.second==nil);a.second=i|S;}
            }
        }
        for(auto& key:keys)if(I(key)&S){
            I r=locate(I(key)^S);check(r!=nil);
            key=(key&0xffffffff00000000ULL)|(S|r);
        }
        check(is_sorted(keys.begin(),keys.end()));
    }
    template<bool read> void transfer(const string& file) {
        fstream f;f.exceptions(ios::failbit|ios::badbit);
        f.open(file,ios::binary|(read?ios::in:ios::out|ios::trunc));
        auto put=[&](void* ptr,u64 n){
            if(n==0)return;
            if(read)f.read((char*)ptr,n);else f.write((char*)ptr,n);
        };
        u64 magic=0x5050535550504f52ULL;
        put(&magic,8);check(magic==0x5050535550504f52ULL);
        put(&m,4);put(&k,4);put(snapshot.data(),64);
        auto array=[&](auto& v){
            u64 length=v.size();put(&length,8);
            check(length<(1ULL<<36));
            if(read)v.resize(length);
            put(v.data(),length*sizeof(v[0]));
        };
        array(nodes);array(degrees);array(bits);array(rank0);array(entries);array(freq);array(keys);
        for(auto x:{&singles,&extras,&members,&stars}){array(x->off);array(x->v);}
        f.close();
    }
    void decode(I e,I f,vector<I>& out,vector<I>& temp)const{
        if(e==f||e>=m||f>=m)throw invalid_argument("pair");
        auto r=locate(e),s=locate(f);
        I a=token(r),b=token(s);
        out.clear();
        if(a>b)swap(a,b);
        if(a&S){
            if(r==nil||s==nil)return;
            auto x=entries[r],y=entries[s];
            I c=nil;
            if(x.first!=nil&&(x.first==y.first||x.first==y.second))c=x.first;
            else if(x.second!=nil&&(x.second==y.first||x.second==y.second))c=x.second;
            if(c==nil)return;
            auto z=stars.row(c^S);out.assign(z.begin(),z.end());
        }else{
            auto left=singles.row(a);
            if((b&S)||a==b)out.assign(left.begin(),left.end());
            else{
                auto right=singles.row(b);
                set_union(left.begin(),left.end(),right.begin(),right.end(),back_inserter(out));
            }
            if(b!=nil&&a!=b){
                auto pos=Store::lookup(keys,Store::key(a,b));
                if(pos!=factors::absent){
                    auto y=extras.row(pos);temp.clear();
                    merge(out.begin(),out.end(),y.begin(),y.end(),back_inserter(temp));
                    out.swap(temp);
                }
            }
        }
        for(auto& u:out)u=nodes[u];
    }
};
struct Row {Wide single,excess,total;};
static_assert(sizeof(Row)==48);
enum Policy {UNIT,INVERSE,EXTERNAL,SKEW};
constexpr const char* labels[]={"unit","inverse","supplied","skew"};
struct Spec{Policy type;I scale=65536,seed=7117;};
static I given(I e){return (e%97==0)?nil:((e&1)?0:I(splitmix(e+7117)));}
static vector<I> panel(I m) {
    vector<I> x(m);
    for(I i=0;i<m;++i)x[i]=given(i);
    return x;
}
static vector<Row> dense(const Store& idx,Spec p,Weights& ext) {
    Weights own;
    if(p.type==EXTERNAL) {
        ext.all={};for(I x:ext.values)ext.all.add(x);
    }else own=make_weights(idx.edges,idx.degrees,Plan{"",labels[p.type],p.scale,p.seed,100});
    const auto& w=p.type==EXTERNAL?ext:own;
    auto ledger=project_open_index(idx,w);
    vector<Row> out(idx.nodes.size());
    auto all=w.all.pairs();
    for(I i=0;i<out.size();++i) {
        auto a=ledger.single[i];auto b=ledger.excess[i];
        Moment surv{w.all.sum-a.sum,w.all.square-a.square};
        out[i]={a.sum,b,all-surv.pairs()+b};
    }
    return out;
}
static vector<Row> project(const Directory& z,Spec p,const Weights& ext) {
    Wide total=0;
    auto price=[&](I degree){return max<I>(1,p.scale/degree);};
    vector<I> weight(z.entries.size());
    if(p.type==INVERSE){
        for(auto d:z.freq) total+=u64(price(d.deg))*d.count;
        for(I j=0;j<weight.size();++j)total+=(weight[j]=price(z.entries[j].deg));
    }else if(p.type==UNIT){
        total=z.m;fill(weight.begin(),weight.end(),1U);
    }else if(p.type==EXTERNAL){
        total=accumulate(ext.values.begin(),ext.values.end(),u64(0));
        I j=0,b=0;
        for(u64 word:z.bits){
            for(auto t=word;t;t&=t-1)weight[j++]=ext.values[b+countr_zero(t)];
            b+=64;
        }
    }else{
        u64 sum=0;
        for(I i=0,j=0;i<z.m;++i){
            auto h=splitmix(u64(i)^(u64(p.seed)<<32))%1000;
            I w=h<10?256:h<100?16:1;
            sum+=w;
            if((z.bits[i>>6]>>(i&63))&1)weight[j++]=w;
        }
        total=sum;
    }
    vector<Moment> group(z.singles.off.size()-1);
    for(I r=0;r<z.entries.size();++r){
        I a=z.entries[r].first;
        if(!(a&S))group[a].add(weight[r]);
    }
    vector<Row> ans(z.nodes.size());
    for(I i=0;i<group.size();i++){
        auto w=group[i];
        for(I v:z.singles.row(i)){ans[v].single+=w.sum;ans[v].total+=w.square;}
    }
    auto get=[&](I token)->Wide{return token&S?Wide(weight[token^S]):group[token].sum;};
    for(I p=0;p<z.keys.size();++p){
        auto key=z.keys[p];auto product=get(I(key>>32))*get(I(key));
        for(I v:z.extras.row(p))ans[v].excess+=product;
    }
    for(I i=0;i+1<z.members.off.size();++i){
        Moment w;
        for(I r:z.members.row(i))w.add(weight[r]);
        Wide mass=w.pairs();
        for(I v:z.stars.row(i))ans[v].excess+=mass;
    }
    for(Row& r:ans)r.total=total*r.single-((r.single*r.single+r.total)>>1)+r.excess;
    return ans;
}

// Dense control with identical row algebra and no generated weight vector.
static vector<Row> fused(const Store& x,Spec p,const Weights& ext) {
    auto weight=[&](I e)->I{
        if(p.type==UNIT)return 1;
        if(p.type==INVERSE){
            auto r=x.edges[e];
            return max<I>(1,p.scale/(x.degrees[r.u]+x.degrees[r.v]));
        }
        if(p.type==EXTERNAL)return ext.values[e];
        auto t=splitmix(u64(e)^(u64(p.seed)<<32))%1000;
        return t<10?256:t<100?16:1;
    };
    vector<Moment> group(x.singles.size());
    u64 total=0;
    for(I e=0;e<x.edges.size();++e){
        I w=weight(e),a=x.edges[e].group;
        total+=w;
        if(!(a&S))group[a].add(w);
    }
    vector<Row> ans(x.nodes.size());
    for(I i=0;i<group.size();i++){
        auto w=group[i];
        for(I v:x.singles.row(i)){ans[v].single+=w.sum;ans[v].total+=w.square;}
    }
    auto get=[&](I token)->Wide{return token&S?Wide(weight(token^S)):group[token].sum;};
    for(I j=0;j<x.keys.size();++j){
        auto key=x.keys[j];auto product=get(I(key>>32))*get(I(key));
        for(I v:x.extras.row(j))ans[v].excess+=product;
    }
    for(I i=0;i<x.members.size();++i){
        Moment w;
        for(I e:x.members.row(i))w.add(weight(e));
        Wide mass=w.pairs();
        for(I v:x.stars.row(i))ans[v].excess+=mass;
    }
    for(Row& r:ans)r.total=Wide(total)*r.single-((r.single*r.single+r.total)>>1)+r.excess;
    return ans;
}
