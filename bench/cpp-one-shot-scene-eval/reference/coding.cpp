#include <algorithm>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <map>
#include <queue>
#include <string>
#include <utility>
#include <vector>
using namespace std;
int main(int argc,char**argv){
 if(argc!=2)return 2;
 string k=argv[1]; int n,m;
 if(k=="clock"){long long t;cin>>t;t=(t%1440+1440)%1440;cout<<setfill('0')<<setw(2)<<t/60<<':'<<setw(2)<<t%60;}
 else if(k=="span"){cin>>n;vector<pair<long long,long long>> v(n);for(auto&x:v)cin>>x.first>>x.second;sort(v.begin(),v.end());long long end=-1000000001LL,z=0;for(auto[l,r]:v){z+=max(0LL,r-max(l,end));end=max(end,r);}cout<<z;}
 else if(k=="runs"){string s;getline(cin,s);for(size_t i=0;i<s.size();){size_t j=i+1;while(j<s.size()&&s[j]==s[i])++j;if(i)cout<<' ';cout<<s[i]<<':'<<j-i;i=j;}}
 else if(k=="shelf"){map<string,int> c;cin>>n;while(n--){string s;cin>>s;++c[s];}int best=-1;string item;for(const auto&[s,cnt]:c)if(cnt>best){best=cnt;item=s;}cout<<item<<' '<<best;}
 else if(k=="window"){int w;long long t,z=0;cin>>n>>w>>t;vector<long long>v(n);int out=0;for(int i=0;i<n;++i){cin>>v[i];z+=v[i];if(i>=w)z-=v[i-w];if(i+1>=w&&z>=t)++out;}cout<<out;}
 else if(k=="image-box"){int h,w;cin>>h>>w;int y0=h,x0=w,y1=-1,x1=-1;for(int y=0;y<h;++y){string s;cin>>s;for(int x=0;x<w;++x)if(s[x]=='#'){x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y);}}if(y1<0)cout<<"EMPTY";else cout<<y0<<' '<<x0<<' '<<y1<<' '<<x1;}
 else if(k=="glob"){string p,s;getline(cin,p);getline(cin,s);vector<bool>d(s.size()+1);d[0]=true;for(size_t i=0;i<p.size();++i){char c=p[i];bool esc=c=='\\'&&i+1<p.size();if(esc)c=p[++i];vector<bool>e(s.size()+1);if(!esc&&c=='*'){e[0]=d[0];for(size_t j=1;j<e.size();++j)e[j]=d[j]||e[j-1];}else{for(size_t j=1;j<e.size();++j)e[j]=d[j-1]&&((!esc&&c=='?')||s[j-1]==c);}d=move(e);}cout<<(d.back()?"YES":"NO");}
 else if(k=="brackets"){string s,open;getline(cin,s);size_t z=0;for(char c:s){if(c=='('||c=='['||c=='{'){open.push_back(c);z=max(z,open.size());}if(c==')'||c==']'||c=='}'){char t=c==')'?'(':c==']'?'[':'{';if(open.empty()||open.back()!=t){cout<<"INVALID";return 0;}open.pop_back();}}if(open.empty())cout<<z;else cout<<"INVALID";}
 else if(k=="dag"){cin>>n>>m;vector<long long>w(n),z(n);for(auto &v:w)cin>>v;z=w;vector<vector<int>>e(n);vector<int>d(n);while(m--){int u,v;cin>>u>>v;e[u].push_back(v);d[v]++;}queue<int>q;for(int i=0;i<n;++i)if(d[i]==0)q.push(i);int done=0;while(!q.empty()){int u=q.front();q.pop();done++;for(int v:e[u]){z[v]=max(z[v],z[u]+w[v]);if(--d[v]==0)q.push(v);}}if(done<n)cout<<"CYCLE";else cout<<*max_element(z.begin(),z.end());}
 else return 2;
 cout<<'\n';
}
