from pathlib import Path
import hashlib, json, subprocess
source=Path('../base/recursive/src')
out=Path('build')
out.mkdir(exist_ok=True)
def generated():
    s=(source/'oracle.cpp').read_text()
    s='#include "gate.hpp"\n'+s
    marker='    struct Cash{Wide single=0,extra=0,total=0;};'
    assert s.count(marker)==1
    s=s.replace(marker,r"""
    if(!oracle.core){
      for(auto route:{pilot::Mode::Plain,pilot::Mode::Bit,pilot::Mode::Adaptive,pilot::Mode::Force}){
        Stats st;Builder build(s,st,false,false);
        auto choice=pilot::profile(build,input?*input:unit,route);
        if(route==pilot::Mode::Adaptive){
          opened+=choice.open;checked++;
          auto redundant=build.active_inputs-classcount;
          if(choice.upper<redundant)throw std::logic_error("compression ceiling");
        }
        if(route==pilot::Mode::Bit)classcount=build.active_classes;
        if((route==pilot::Mode::Force||choice.open)&&build.active_classes!=classcount)
          throw std::logic_error("partition size");
        build.join("IMPLICIT");build.quiet_join();build.replay();
        routes.emplace_back(std::move(build.index));
      }
    }
"""+marker).replace("    if(!oracle.core){\n      for(auto route","    U64 classcount=0;\n    if(!oracle.core){\n      for(auto route")
    s=s.replace("struct Counts{","U64 opened=0,checked=0;\nstruct Counts{")
    s=s.replace('    c.print();return 0;',r'''    c.print();std::cout<<"{\"tested\":"<<checked<<",\"group\":"<<opened<<",\"bypass\":"<<checked-opened<<"}\n";return 0;''')
    (out/'check.cpp').write_text(s)
    p=(source/'pokec_input.cpp').read_text().replace('argc!=3','argc!=5')
    p=p.replace('std::filesystem::path dest=argv[2];std::filesystem::create_directories(dest);','')
    for n,arg in zip(('source-ids.u32','graph.db','unit.w'),(2,3,4)):
        p=p.replace('dest/"'+n+'"','argv['+str(arg)+']')
    (out/'input.cpp').write_text(p)
generated()
signature={'compiler':subprocess.check_output(['g++','--version'],text=True).splitlines()[0],'recipe':[],'source':{}}
for p in [Path('run.cpp'),Path('gate.hpp'),out/'check.cpp',out/'input.cpp',source/'oracle.cpp',source/'pokec_input.cpp',source/'ablate.cpp',source/'pairs.hpp',source/'role.cpp',source/'view.hpp',source/'store.hpp',source/'width.hpp',source/'residual.hpp']:
    signature['source'][str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
for f,target in [('run.cpp','run'),(out/'input.cpp','input'),(out/'check.cpp','check'),(source/'ablate.cpp','reference')]:
    command=['g++','-std=c++20','-O3','-DNDEBUG','-I.', '-I'+str(source),str(f),'-o',str(out/target)]
    if target=='input':command+=['-lz']
    signature['recipe'].append(command);subprocess.run(command,check=True)
    signature.setdefault('executables',{})[target]=hashlib.sha256((out/target).read_bytes()).hexdigest()
Path('logs').mkdir(exist_ok=True)
Path('logs/compiler.json').write_text(json.dumps(signature,indent=2)+'\n')

