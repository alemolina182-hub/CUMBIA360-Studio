#pragma once
#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <vector>
#include <map>
#include <utility>
namespace c360 {
enum class Kind { On=0, Off=1, CC=2, Bend=3 };
struct Event { int64_t frame; Kind kind; int channel, key, value; };
struct Point { int offset; Event event; int noteId; double normalized; };
inline std::vector<Point> schedule(std::vector<Event> events,int block,int64_t total){
 if(block<1||block>8192||total<1||total>100000000||events.size()>4096)throw std::invalid_argument("invalid schedule bounds");
 std::stable_sort(events.begin(),events.end(),[](auto a,auto b){return a.frame<b.frame;});
 std::map<std::pair<int,int>,int> active; int next=0; std::vector<Point> out;
 for(auto e:events){
  if(e.frame<0||e.frame>=total||e.channel<0||e.channel>15||e.key<0||e.key>127||e.value<0||e.value>(e.kind==Kind::Bend?16383:127)||int(e.kind)<0||int(e.kind)>3)throw std::invalid_argument("invalid event");
  if(e.kind==Kind::On&&e.value==0)e.kind=Kind::Off;
  int id=-1; auto k=std::make_pair(e.channel,e.key);
  if(e.kind==Kind::On){if(active.count(k))throw std::invalid_argument("overlapping note");id=next++;active[k]=id;}
  if(e.kind==Kind::Off){if(!active.count(k))throw std::invalid_argument("unmatched note off");id=active[k];active.erase(k);}
  out.push_back({int(e.frame%block),e,id,e.value/(e.kind==Kind::Bend?16383.0:127.0)});
 }
 if(!active.empty())throw std::invalid_argument("unreleased note");return out;
}
}
