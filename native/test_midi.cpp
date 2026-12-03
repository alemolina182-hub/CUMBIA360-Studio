#include "midi_events.h"
#include <cassert>
using namespace c360;
int main(){auto p=schedule({{512,Kind::Off,0,60,0},{511,Kind::On,0,60,100},{0,Kind::Bend,0,0,8192},{0,Kind::CC,0,1,127}},512,1024);if(p.size()!=4||p[2].offset!=511||p[3].offset!=0||p[2].noteId!=p[3].noteId||p[1].normalized!=1)return 1;try{schedule({{0,Kind::On,0,60,100}},512,1024);return 2;}catch(const std::invalid_argument&){}return 0;}
