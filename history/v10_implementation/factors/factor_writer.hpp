// Binary publication of the group map and all core-loss factors.
// Include after the frozen simulator header. All vertex IDs in list storage are dense.
#include <bit>
#include <limits>

static_assert(std::endian::native == std::endian::little);
struct Factors {
    const bool enabled;
    std::filesystem::path root;
    std::ofstream node, degree, edges, single_off, single_v, extra_keys, extra_off,
        extra_v, star_center, star_member_off, star_member, star_loss_off, star_loss;
    std::uint64_t single_count=0, extra_count=0, star_member_count=0, star_loss_count=0;
    std::vector<std::uint32_t> ordered;
    std::uint32_t next_group=0;

    explicit Factors(const char* name) : enabled(name!=nullptr), root(name ? name : "") {
        if (!enabled) return;
        std::filesystem::create_directories(root);
        for (auto [s,file] : std::initializer_list<std::pair<std::ofstream*,const char*>>{
            {&node,"nodes"},{&degree,"degrees"},{&edges,"edges"},
            {&single_off,"single_off"},{&single_v,"single_v"},
            {&extra_keys,"extra_keys"},{&extra_off,"extra_off"},{&extra_v,"extra_v"},
            {&star_center,"star_center"},{&star_member_off,"star_member_off"},
            {&star_member,"star_member"},{&star_loss_off,"star_loss_off"},{&star_loss,"star_loss"}}) {
            s->exceptions(std::ios::failbit|std::ios::badbit);
            s->open(root/(std::string(file)+".bin"),std::ios::binary|std::ios::trunc);
        }
        for(auto* stream:{&single_off,&extra_off,&star_member_off,&star_loss_off})
            put(*stream,std::uint64_t(0));
    }
    template<class T> static void put(std::ofstream& s, const T& x) {
        s.write(reinterpret_cast<const char*>(&x),sizeof(T));
    }
    void vertices(const Graph& graph,const std::vector<int>& ids) {
        for(int v=0;v<graph.n;++v) {
            put(node,static_cast<std::uint32_t>(ids[v]));
            put(degree,static_cast<std::uint32_t>(graph.degree(v)));
        }
    }
    void edge(std::uint32_t u,std::uint32_t v,std::uint32_t group) {
        const std::uint32_t record[]={u,v,group}; put(edges,record);
    }
    void append_sorted(std::ofstream& file,std::ofstream& off,std::uint64_t& count,
                       const std::vector<int>& values) {
        ordered.assign(values.begin(),values.end());
        std::sort(ordered.begin(),ordered.end());
        file.write(reinterpret_cast<const char*>(ordered.data()),ordered.size()*sizeof(std::uint32_t));
        count+=ordered.size();put(off,count);
    }
    void single(std::uint32_t group,const std::vector<int>& gone) {
        if (group!=next_group++) throw std::logic_error("single groups out of order");
        append_sorted(single_v,single_off,single_count,gone);
    }
    void extra(std::uint64_t key,const std::vector<int>& gone) {
        put(extra_keys,key);append_sorted(extra_v,extra_off,extra_count,gone);
    }
    void star(std::uint32_t v,const std::vector<Arc>& members,const std::vector<int>& gone) {
        put(star_center,v);
        for(auto a:members) put(star_member,static_cast<std::uint32_t>(a.e));
        star_member_count+=members.size(); put(star_member_off,star_member_count);
        append_sorted(star_loss,star_loss_off,star_loss_count,gone);
    }
    void flush() {
        if (!enabled) return;
        for (auto* stream:{&node,&degree,&edges,&single_off,&single_v,&extra_keys,
             &extra_off,&extra_v,&star_center,&star_member_off,&star_member,&star_loss_off,&star_loss})
            stream->close();
    }
};
