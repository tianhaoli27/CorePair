#include "truss_api.hpp"
using namespace truss_query;

template<class T> static U payload(const vector<T>& v) {return v.capacity()*sizeof(T);}
template<class T> static U ridges(const vector<vector<T>>& v) {
    U n=0;
    for (const auto& r:v) n+=payload(r);
    return n;
}

// Counts refer to vector backing allocations. Process RSS also includes unrelated live
// allocations, unused pages, allocator metadata and the high water mark of temporary data.
int main(int argc,char** argv) {
    if(argc!=4)return 2;
    auto k=stoi(argv[2]), want=stoi(argv[3]);
    Truss g(read_input(argv[1]), k);
    auto d=choose(g,want);
    U live_t=count(g.ok.begin(),g.ok.end(),1);
    U tight=0, bank_tight=0;
    for(int e=0;e<g.m;e++)if(g.live[e]&&g.sup[e]==g.k)tight++;
    for(int e:d)bank_tight+=g.sup[e]==g.k;
    U edge_bytes=payload(g.es)+payload(g.adj)+payload(g.live)+payload(g.sup);
    U triangle_bytes=payload(g.ts)+payload(g.ok)+ridges(g.adj);
    U undo_bytes=payload(g.removed)+payload(g.broken);
    Bank b(g,d,"factor");
    auto ledger=b.census(0);
    U row_bytes=payload(b.post)+ridges(b.post), posts=0, max_degree=0;
    U candidates=0, overlap=0, common_ids=0, rejected=0, hits=0, nonempty=0;
    U largest_post=0, shared=0, f_ids=0;
    for(auto& a:b.members)shared+=a.size()>1;
    for(auto& f:b.F)f_ids+=f.size();
    for(int x=0;x<g.m;x++){
        auto& row=b.post[x];
        if(row.empty())continue;
        nonempty++;
        max_degree=max(max_degree,U(row.size()));
        posts+=row.size();
        int slack=g.sup[x]-g.k;
        for(const auto& a:row){
            row_bytes+=payload(a.second);
            largest_post=max(largest_post,U(a.second.size()));
        }
        for(size_t i=0;i<row.size();i++)for(size_t j=i+1;j<row.size();j++){
            auto& a=row[i].second;auto& c=row[j].second;
            int sum=int(a.size()+c.size());
            if(sum<=slack)break;
            ++candidates;
            size_t p=0,q=0;int both=0;
            while(p<a.size()&&q<c.size()){
                if(a[p]<c[q])++p;
                else if(a[p]>c[q])++q;
                else{++both;++p;++q;}
            }
            overlap+=both>0;
            common_ids+=both;
            if(sum-both<=slack){assert(both>0);++rejected;}
            else ++hits;
        }
    }
    assert(candidates==b.tested && hits==b.certs && hits+rejected==candidates);
    U extra_ids=0, extra_vectors=0;
    for(auto& [key,z]:b.extra){extra_ids+=z.size();extra_vectors+=payload(z);}
    U extra_pairs=b.extra.size()*sizeof(decltype(b.extra)::value_type);
    U other=payload(b.edges)+payload(b.rep)+payload(b.cl)+payload(b.F)+ridges(b.F)+payload(b.members)+ridges(b.members);
    cout<<"{";
    auto num=[&](const char* s,U x){cout<<'"'<<s<<"\":"<<x<<",";};
    num("m",g.m);num("k",k);num("core",g.csize);num("triangles",g.ts.size());num("live_triangles",live_t);
    num("bank",d.size());num("tight",tight);num("tight_in_bank",bank_tight);num("shared_groups",shared);num("groups",b.rep.size());
    num("edge_bytes",edge_bytes);num("triangle_bytes",triangle_bytes);num("undo_bytes",undo_bytes);
    num("edge_header_bytes",payload(g.adj));num("incidence_bytes",ridges(g.adj));
    num("edge_vectors",g.adj.size());num("edge_header_width",sizeof(VI));
    num("post_bytes",row_bytes);num("group_bytes",other);num("extra_ids",extra_ids);
    num("extra_vector_bytes",extra_vectors);num("extra_element_bytes",extra_pairs);
    num("singleton_ids",f_ids);num("labels",b.labels);num("posts",posts);num("nonempty_owners",nonempty);
    num("max_degree",max_degree);num("max_post",largest_post);
    num("candidates",candidates);num("with_overlap",overlap);num("common_ids",common_ids);num("rejected",rejected);num("events",hits);
    num("K",b.extra.size());num("Q",b.represented);num("B",b.nonzero);
    cout<<"\"bank_sha\":\""<<sha(d)<<"\",\"ledger_sha\":\""<<sha(ledger)<<"\"}\n";
    return 0;
}

