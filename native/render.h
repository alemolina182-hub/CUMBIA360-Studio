#pragma once
#include "midi_events.h"
#include <array>
#include <cmath>
#include <fstream>
namespace c360 {
struct Voice {int channel,key; double phase=0, gain=0, env=0; bool released=false;};
struct Audio {std::vector<float> samples; double peak=0,rms=0;};
inline Audio render(std::vector<Event> events,int rate,int block,int64_t total){
 if((rate!=22050&&rate!=44100&&rate!=48000&&rate!=96000)||total>int64_t(rate)*30)throw std::invalid_argument("render limit: 30 seconds");
 auto points=schedule(events,block,total); Audio out;out.samples.reserve(total);std::map<int,Voice> voices;std::array<int,16> bend,mod{},volume; bend.fill(8192);volume.fill(127);size_t cursor=0;double sum=0;constexpr double pi=3.141592653589793;
 for(int64_t base=0;base<total;base+=block)for(int64_t f=base;f<std::min(total,base+block);++f){
  while(cursor<points.size()&&points[cursor].event.frame==f){auto p=points[cursor++];auto e=p.event;if(e.kind==Kind::On){if(voices.size()>=128)throw std::runtime_error("voice limit");voices.emplace(p.noteId,Voice{e.channel,e.key,0,e.value/127.0,0,false});}else if(e.kind==Kind::Off)voices.at(p.noteId).released=true;else if(e.kind==Kind::Bend)bend[e.channel]=e.value;else if(e.key==1)mod[e.channel]=e.value;else if(e.key==7)volume[e.channel]=e.value;}
  double y=0;for(auto it=voices.begin();it!=voices.end();){auto &v=it->second; if(v.released)v.env=std::max(0.,v.env-1./(.08*rate));else v.env=std::min(1.,v.env+1./(.005*rate));if(v.released&&v.env==0){it=voices.erase(it);continue;}double semis=2.*(bend[v.channel]-8192)/(bend[v.channel]>=8192?8191.:8192.)+.25*mod[v.channel]/127.*std::sin(2*pi*5*f/rate);double hz=440*std::pow(2.,(v.key-69+semis)/12.);y+=.35*v.gain*v.env*volume[v.channel]/127.*std::sin(v.phase);v.phase=std::fmod(v.phase+2*pi*hz/rate,2*pi);++it;}
  float s=float(std::max(-1.,std::min(1.,y)));out.samples.push_back(s);out.peak=std::max(out.peak,std::abs(double(s)));sum+=double(s)*s;
 }out.rms=std::sqrt(sum/total);return out;
}
inline void wav(const std::string& path,const Audio& a,int rate){std::ofstream f(path,std::ios::binary|std::ios::trunc);if(!f)throw std::runtime_error("WAV open failed");auto u=[&](uint32_t v,int n){for(int i=0;i<n;++i)f.put(char((v>>(8*i))&255));};uint32_t bytes=uint32_t(a.samples.size()*2);f.write("RIFF",4);u(36+bytes,4);f.write("WAVEfmt ",8);u(16,4);u(1,2);u(1,2);u(rate,4);u(rate*2,4);u(2,2);u(16,2);f.write("data",4);u(bytes,4);for(float s:a.samples)u(uint16_t(int16_t(std::lround(s*32767))),2);f.close();if(!f)throw std::runtime_error("WAV write failed");}
}
