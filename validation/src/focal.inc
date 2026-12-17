 if(mode=="focus"||mode=="focalmix"){
   VI z;vector<unsigned char> seen(g.edge.size());
   for(int v=0;v<g.n&&z.size()<1024;v++)if(g.degree(v)==k+1)g.each(v,[&](Arc x){
    if(!seen[x.e]&&g.degree(x.v)>k&&z.size()<1024){seen[x.e]=1;z.push_back(x.e);}
   });
   assert(z.size()==1024);
   if(mode=="focalmix"){
    for(int e:d)if(!silent(g,k,e)&&z.size()<2048)z.push_back(e);
    assert(z.size()==2048);
   }
   sort(z.begin(),z.end());return z;
 }
