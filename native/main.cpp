#include <iostream>
#include "midi_events.h"
#include "render.h"
#include <iomanip>
#include <string>
#include <stdexcept>
#ifdef C360_SDK
void render_plugin(const std::string&,const std::string&,int,int,int64_t,const std::string&,std::vector<c360::Event>,const std::string&);
void plugin_state(const std::string&,const std::string&,const std::string&,const std::string&,bool);
void inspect(const std::string& path);
void probe(const std::string& path,const std::string& cid);
#endif
int main(int argc,char** argv){
 try {
  if(argc==6 && (std::string(argv[1])=="--plugin-state"||std::string(argv[1])=="--plugin-window")){
#ifdef C360_SDK
 plugin_state(argv[2],argv[3],argv[4],argv[5],std::string(argv[1])=="--plugin-window");return 0;
#else
 throw std::runtime_error("SDK adapter not built");
#endif
 }
  if((argc==8||argc==9) && std::string(argv[1])=="--render-plugin"){
#ifdef C360_SDK
   std::vector<c360::Event> events;int64_t f;int k,c,n,v;while(std::cin>>f){if(!(std::cin>>k>>c>>n>>v)||events.size()>=4096)throw std::runtime_error("invalid event input");events.push_back({f,c360::Kind(k),c,n,v});}if(!std::cin.eof())throw std::runtime_error("invalid input");render_plugin(argv[2],argv[3],std::stoi(argv[4]),std::stoi(argv[5]),std::stoll(argv[6]),argv[7],events,argc==9?argv[8]:"");return 0;
#else
   throw std::runtime_error("SDK adapter not built");
#endif
  }
  if(argc==6 && std::string(argv[1])=="--render-reference"){
   int rate=std::stoi(argv[2]),block=std::stoi(argv[3]);int64_t total=std::stoll(argv[4]);std::vector<c360::Event> events;int64_t frame;int kind,ch,key,value;
   while(std::cin>>frame){if(!(std::cin>>kind>>ch>>key>>value)||events.size()>=4096)throw std::runtime_error("invalid event input");events.push_back({frame,c360::Kind(kind),ch,key,value});}if(!std::cin.eof())throw std::runtime_error("invalid event input");
   auto audio=c360::render(events,rate,block,total);c360::wav(argv[5],audio,rate);std::cout<<"C360/1\tREFERENCE_AUDIO\n"<<std::setprecision(12)<<audio.peak<<'\t'<<audio.rms<<'\n';return 0;
  }
  if(argc==4 && std::string(argv[1])=="--events"){
   int block=std::stoi(argv[2]); int64_t total=std::stoll(argv[3]); std::vector<c360::Event> events;
   int64_t frame; int kind,ch,key,value;
   while(std::cin>>frame){if(!(std::cin>>kind>>ch>>key>>value)||events.size()>=4096)throw std::runtime_error("invalid event input");events.push_back({frame,c360::Kind(kind),ch,key,value});}
   if(!std::cin.eof())throw std::runtime_error("invalid event input");
   auto points=c360::schedule(events,block,total);std::cout<<"C360/1\tEVENTS\n"<<std::setprecision(12);
   for(auto p:points)std::cout<<p.event.frame<<'\t'<<p.offset<<'\t'<<int(p.event.kind)<<'\t'<<p.event.channel<<'\t'<<p.event.key<<'\t'<<p.noteId<<'\t'<<p.normalized<<'\n';return 0;
  }
  if(argc==2 && std::string(argv[1])=="--status"){
#ifdef C360_SDK
   std::cout << "C360/1\tSDK\n";
#else
   std::cout << "C360/1\tCORE_ONLY\n";
#endif
   return 0;
  }
  if(argc==3 && std::string(argv[1])=="--inspect"){
#ifdef C360_SDK
   inspect(argv[2]); return 0;
#else
   throw std::runtime_error("SDK adapter not built");
#endif
  }
  if(argc==4 && std::string(argv[1])=="--probe"){
#ifdef C360_SDK
   probe(argv[2],argv[3]); return 0;
#else
   throw std::runtime_error("SDK adapter not built");
#endif
  }
  throw std::runtime_error("Usage: --status or --inspect PATH");
 } catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
}
