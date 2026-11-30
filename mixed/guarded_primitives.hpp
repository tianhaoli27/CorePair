// Unmodified residual-core operations from residual/residual_guarded.cpp.
struct SparseDSU {
    vector<int> parent,stamp;
    int epoch=0;
    explicit SparseDSU(int n):parent(n),stamp(n,-1){}
    int root(int u) {
        if(stamp[u]!=epoch) {stamp[u]=epoch;parent[u]=-1;}
        return parent[u]<0 ? u : parent[u]=root(parent[u]);
    }
    void join(int x,int y) {
        x=root(x);y=root(y);
        if(x==y) return;
        if(parent[x]>parent[y]) std::swap(x,y);
        parent[x]+=parent[y];parent[y]=x;
    }
};

struct Residual {
    const Graph& g;
    int k;
    vector<unsigned char> first_lost;
    vector<int> missing;
    vector<u64> stamp,dead;
    vector<int> loss,queue;
    u64 epoch=0,visited_arcs=0;
    Residual(const Graph& graph,int degree):g(graph),k(degree),first_lost(g.n),missing(g.n),
        stamp(g.n),dead(g.n),loss(g.n){}
    int degree(int u) const {return g.degree(u)-missing[u];}
    void install(const Scenario& sc) {
        for(int u:sc.fell) first_lost[u]=1;
        for(const Record& rec:sc.boundary) missing[rec.node]=int(rec.unavailable.size());
    }
    void undo(const Scenario& sc) {
        for(int u:sc.fell) first_lost[u]=0;
        for(const Record& rec:sc.boundary) missing[rec.node]=0;
    }
    const vector<int>& peel(int e) {
        ++epoch;queue.clear();
        auto decrement=[&](int u) {
            if(stamp[u]!=epoch) {stamp[u]=epoch;loss[u]=0;}
            if(++loss[u]==degree(u)-k+1) {dead[u]=epoch;queue.push_back(u);}
        };
        auto [u,v]=g.edge[e];
        if(first_lost[u] || first_lost[v]) throw std::logic_error("deleted residual representative");
        decrement(u);decrement(v);
        for(size_t head=0;head<queue.size();++head) {
            int x=queue[head];visited_arcs+=g.degree(x);
            g.each(x,[&](Arc a){
                if(a.e!=e && !first_lost[a.v] && dead[a.v]!=epoch) decrement(a.v);
            });
        }
        return queue;
    }
};

