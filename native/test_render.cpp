#include "render.h"
#include <iostream>
int main(){using namespace c360;std::vector<Event> e={{100,Kind::On,0,69,100},{1000,Kind::Off,0,69,0}};auto a=render(e,44100,512,6000),b=render(e,44100,127,6000);if(a.samples!=b.samples||a.samples.size()!=6000||a.peak<=0||a.rms<=0)return 1;for(int i=0;i<100;++i)if(a.samples[i]!=0)return 2;for(int i=5000;i<6000;++i)if(a.samples[i]!=0)return 3;auto c=e;c[0].value=50;auto d=render(c,44100,512,6000);if(std::abs(d.peak/a.peak-.5)>1e-5)return 4;return 0;}
