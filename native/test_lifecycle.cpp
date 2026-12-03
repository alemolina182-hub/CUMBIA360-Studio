#include "lifecycle.h"
#include <string>
#include <iostream>
struct Mock:Lifecycle {std::string log; int fail=0; bool initialize() override {log+='I';return fail!=1;} bool activate() override {log+='A';return fail!=2;} void deactivate() noexcept override {log+='D';} void terminate() noexcept override {log+='T';}};
int main(){for(int i=0;i<3;++i){Mock m;m.fail=i;bool failed=false;try{m.run();}catch(...){failed=true;}if(failed!=(i!=0)||m.log!=(i==0?"IADT":i==1?"I":"IAT")||m.active||m.initialized)return 1;}std::cout<<"Lifecycle mock: 3 scenarios passed\n";}
