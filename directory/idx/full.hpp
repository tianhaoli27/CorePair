static void real(const Store& x,const Directory& z,const string& workload){
    x.verify_integrity();
    Weights external;external.values=panel(z.m);
    auto qs=trace(workload);check(qs.size()==4096);
    Stats small;certify(x,z,qs,false,small);
    check(z.m==x.edges.size()&&z.k==I(x.identity.k)&&x.centers.size()+1==z.members.off.size());
    check(z.keys.size()==x.keys.size()&&z.singles.off==x.singles.off&&z.singles.v==x.singles.v);
    check(z.extras.off==x.extras.off&&z.extras.v==x.extras.v);
    check(z.stars.off==x.stars.off&&z.stars.v==x.stars.v);
    check(z.members.off==x.members.off);
    Frontier wave(x);
    vector<vector<I>> groups(x.singles.size());
    vector<Pair> stars(z.entries.size(),{nil,nil});
    for(I c=0;c<x.centers.size();++c){
        auto slot=z.members.row(c);
        I pos=0;
        for(auto e:x.members.row(c)){
            auto r=z.locate(e);
            check(r!=nil&&slot[pos++]==r);
            auto& ids=stars[r];if(ids[0]==nil)ids[0]=c|S;else{check(ids[1]==nil);ids[1]=c|S;}
        }
    }
    vector<unsigned char> as(z.entries.size());
    for(I i=0;i<x.keys.size();++i){
        auto key=x.keys[i];I f=key;
        if(f&S){I r=z.locate(f^S);check(r!=nil);as[r]=1;key=Store::key(key>>32,r|S);}
        check(z.keys[i]==key);
    }
    array<vector<Row>,4> truth;
    for(auto& d:truth)d.resize(x.nodes.size());
    array<Moment,4> totals{};
    auto wt=[&](I e){
        auto [u,v,a]=x.edges[e];
        auto r=splitmix(u64(e)^(u64(7117)<<32))%1000;
        return Weights4{1,max<I>(1,65536/(x.degrees[u]+x.degrees[v])),external.values[e],r<10?256u:r<100?16u:1u};
    };
    Digests proofs;
    I seq=0;u64 nz=0;
    vector<I> histogram(2*x.nodes.size()+1);
    for(I e=0;e<z.m;++e){
        auto [u,v,a]=x.edges[e];auto r=z.locate(e);I d=x.degrees[u]+x.degrees[v];
        if(r==nil)++histogram[d];
        else{
            check(r==seq++&&z.entries[r].deg==d);
            if(a&S)check(z.entries[r].first==stars[r][0] && z.entries[r].second==stars[r][1] && (as[r]||stars[r][0]!=nil));
        }
        span<const I> single1,single2;
        if(a&S)check(a==(e|S)&&(z.token(r)&S));
        else{
            check(z.token(r)==a&&r!=nil);
            single1=x.singles.row(a);single2=z.singles.row(a);
            groups.at(a).push_back(e);
        }
        auto& loss=wave.run(e);
        check(loss.empty()==bool(a&S));
        proofs.emit(e,nil,loss,single1,single2);
        auto w=wt(e);
        for(I p=0;p<4;++p){
            totals[p].add(w[p]);
            for(I v:loss){
                auto& t=truth[p][v];
                t.single+=w[p];t.total+=Wide(w[p])*w[p];
            }
        }
    }
    for(auto& g:groups)check(!g.empty());
    check(seq==z.entries.size());
    for(I d=0;d<histogram.size();d++)if(histogram[d]){
        auto bin=z.freq.at(nz++);check(bin.deg==d&&bin.count==histogram[d]);
    }
    check(nz==z.freq.size());
    completeness(x,z,wave);
    cerr<<"singleton and boundary identities verified\n";
    for(I p=0;p<4;++p)for(auto& t:truth[p]){
        auto w=totals[p];Moment left{w.sum-t.single,w.square-t.total};
        t.total=w.pairs()-left.pairs();
    }
    vector<I> old,now,scratch,expected;
    u64 Q=0,B=0,hits=0;
    auto pass=[&](I e,I f,span<const I> extra){
        check(!extra.empty());
        const auto& rows=wave.run(e,f);
        expected.clear();for(auto v:rows)expected.push_back(x.nodes[v]);
        x.decode(e,f,old,scratch);z.decode(e,f,now,scratch);
        proofs.emit(e,f,expected,old,now);
        z.decode(f,e,now,scratch);check(now==old);
        ++Q;hits+=rows.size();
        auto w=wt(e),b=wt(f);
        auto in=[&](I i,I v){auto g=x.edges[i].group;return !(g&S)&&ranges::binary_search(x.singles.row(g),v);};
        size_t t=0;
        for(auto v:rows)if(!in(e,v)&&!in(f,v)){
            check(t<extra.size()&&v==extra[t++]);++B;
            for(I j=0;j<4;j++){
                Wide mass=Wide(w[j])*b[j];
                truth[j][v].total+=mass;truth[j][v].excess+=mass;
            }
        }
        check(t==extra.size());
        if(!(Q%2000000))cerr<<"checked "<<Q<<" positives\n";
    };
    for(I k=0;k<x.keys.size();k++){
        I a=x.keys[k]>>32,b=x.keys[k];
        for(I e:groups.at(a)){
            if(b&S)pass(e,b^S,x.extras.row(k));
            else for(I f:groups.at(b))pass(e,f,x.extras.row(k));
        }
    }
    for(I c=0;c<x.centers.size();c++){
        auto row=x.members.row(c);
        for(I i=0;i<row.size();i++)for(I j=0;j<i;j++)pass(row[j],row[i],x.stars.row(c));
    }
    Hash trace_hash;
    for(auto [e,f]:qs){
        x.decode(e,f,old,scratch);z.decode(e,f,now,scratch);check(old==now);
        u64 n=now.size();trace_hash.update(&n,8);trace_hash.update(now.data(),n*4);
    }
    cout<<"{\"singletons\":"<<z.m<<",\"vertices\":"<<z.nodes.size()<<",\"eligible\":"<<seq
        <<",\"bins\":"<<nz<<",\"pairs\":"<<dec(c2(z.m))<<",\"Q\":"<<Q<<",\"B\":"<<B
        <<",\"positive_rows\":"<<hits<<",\"extra_keys\":"<<z.keys.size()<<",\"stars\":"<<x.centers.size()
        <<",\"default_pairs\":"<<dec(c2(z.m)-Q)<<",\"trace_plus_bank\":"<<small.checks
        <<",\"canonical_sha\":\""<<proofs.finish()<<"\",\"answers\":\""<<trace_hash.finish()<<"\"";
    for(auto p:{UNIT,INVERSE,EXTERNAL,SKEW}){
        auto t1=fused(x,{p},external),t2=project(z,{p},external),t3=dense(x,{p},external);
        equal_rows(truth[p],t1);equal_rows(t2,t1);equal_rows(t3,t1);
        auto hash=corepair_meta::array_digest(truth[p]);
        for(auto d:{&t1,&t2,&t3})check(corepair_meta::array_digest(*d)==hash);
        cout<<",\""<<labels[p]<<"_sha\":\""<<hash<<"\"";
    }
    cout<<",\"rss_kib\":"<<peak()<<",\"errors\":0}\n";
}
int main(int argc,char** argv){
    string op=argv[1];
    if(op=="atlas"){atlas();return 0;}
    Store x(argv[2]);x.verify_integrity();
    if(op=="prepare"){
        Directory p;p.pack(x);p.transfer<false>(argv[3]);
        ofstream file(argv[4]);
        for(auto q:workloads::sample(x,2048,7117,false))file<<q.a<<' '<<q.b<<'\n';
    }else{
        check(op=="check");Directory d;d.transfer<true>(argv[3]);real(x,d,argv[4]);
    }
}
