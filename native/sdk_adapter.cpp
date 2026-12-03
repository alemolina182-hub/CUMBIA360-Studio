// Optional adapter; requires validation against the installed SDK version.
#include "public.sdk/source/vst/hosting/module.h"
#include <iostream>
#include <stdexcept>
#include <string>
static std::string clean(std::string s){for(auto& c:s) if(c=='\t'||c=='\n'||c=='\r') c=' ';return s;}
void inspect(const std::string& path){
 std::string error;
 auto module=VST3::Hosting::Module::create(path,error);
 if(!module) throw std::runtime_error(error);
 auto factory=module->getFactory();
 std::cout<<"C360/1\tCLASSES\n";
 for(const auto& c:factory.classInfos())
  std::cout<<clean(c.ID().toString())<<'\t'<<clean(c.name())<<'\t'<<clean(c.category())<<'\n';
}

#include "pluginterfaces/vst/ivstcomponent.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include "public.sdk/source/vst/hosting/hostclasses.h"
#include "lifecycle.h"
// Experimental SDK adapter: no processing or GUI yet.
using namespace Steinberg;
using namespace Steinberg::Vst;
struct ComponentProbe:Lifecycle {
 IPtr<IComponent> component;
 IPtr<HostApplication> host;
 IPtr<IAudioProcessor> processor;
 IPtr<IEditController> controller;
 bool separate=false, controllerInitialized=false;
 int inputs=0,outputs=0,eventInputs=0;
 ComponentProbe(IPtr<IComponent> c):component(std::move(c)),host(owned(new HostApplication)){}
 bool initialize() override {return component->initialize(host.get())==kResultOk;}
 bool activate() override {
  FUnknownPtr<IAudioProcessor> p(component.get()); if(!p)return false; processor=p;
  inputs=component->getBusCount(kAudio,kInput); outputs=component->getBusCount(kAudio,kOutput);eventInputs=component->getBusCount(kEvent,kInput);
  FUnknownPtr<IEditController> c(component.get()); if(c)controller=c;
  ProcessSetup setup{};setup.processMode=kRealtime;setup.symbolicSampleSize=kSample32;setup.maxSamplesPerBlock=512;setup.sampleRate=44100;
  if(processor->canProcessSampleSize(kSample32)!=kResultTrue||processor->setupProcessing(setup)!=kResultOk)return false;
  return component->setActive(true)==kResultOk;
 }
 void deactivate() noexcept override {component->setActive(false);}
 void terminate() noexcept override {controller=nullptr;processor=nullptr;component->terminate();}
};
void probe(const std::string& path,const std::string& cid){
 std::string error;auto module=VST3::Hosting::Module::create(path,error);if(!module)throw std::runtime_error(error);
 auto factory=module->getFactory();
 for(const auto& c:factory.classInfos())if(c.ID().toString()==cid && c.category()=="Audio Module Class"){
  auto instance=factory.createInstance<IComponent>(c.ID());if(!instance)throw std::runtime_error("createInstance failed");
  ComponentProbe p(instance);p.run();
  std::cout<<"C360/1\tPROBE\n"<<p.inputs<<'\t'<<p.outputs<<'\t'<<p.eventInputs<<'\n';return;
 }
 throw std::runtime_error("Audio class not found");
}

#include "public.sdk/source/vst/hosting/eventlist.h"
#include "public.sdk/source/vst/hosting/parameterchanges.h"
#include "pluginterfaces/vst/ivstmidicontrollers.h"
#include "render.h"
#include <iomanip>
#include "public.sdk/source/vst/vstpresetfile.h"
#include "public.sdk/source/common/memorystream.h"
#include "public.sdk/source/vst/hosting/connectionproxy.h"
struct ControllerLink {
 IPtr<ConnectionProxy> a,b;
 void connect(IComponent* c,IEditController* ctrl,bool separate){
  if(!separate)return;
  FUnknownPtr<IConnectionPoint> x(c),y(ctrl);if(x&&y){a=owned(new ConnectionProxy(x));b=owned(new ConnectionProxy(y));if(a->connect(y)!=kResultOk||b->connect(x)!=kResultOk)throw std::runtime_error("connection failed");}
 }
 ~ControllerLink(){if(b)b->disconnect();if(a)a->disconnect();}
};
static void restore(const std::string& file,const VST3::UID& uid,IComponent* c,IEditController* ctrl){
 if(file.empty())return;auto stream=owned(FileStream::open(file.c_str(),"rb"));if(!stream||!PresetFile::loadPreset(stream,FUID::fromTUID(uid.data()),c,ctrl))throw std::runtime_error("preset restore failed");
}
#include "pluginterfaces/gui/iplugview.h"
#include <map>
struct EditHandler : IComponentHandler {
 std::map<ParamID,ParamValue> pending; uint32 refs=1; int32 restartFlags=0;
 tresult PLUGIN_API queryInterface(const TUID id,void** obj) override {if(FUnknownPrivate::iidEqual(id,IComponentHandler::iid)||FUnknownPrivate::iidEqual(id,FUnknown::iid)){*obj=static_cast<IComponentHandler*>(this);addRef();return kResultOk;}*obj=nullptr;return kNoInterface;}
 uint32 PLUGIN_API addRef() override{return ++refs;} uint32 PLUGIN_API release() override{auto n=--refs;if(!n)delete this;return n;}
 tresult PLUGIN_API beginEdit(ParamID) override{return kResultOk;}
 tresult PLUGIN_API performEdit(ParamID id,ParamValue v) override{if(!std::isfinite(v)||v<0||v>1)return kInvalidArgument;pending[id]=v;return kResultOk;}
 tresult PLUGIN_API endEdit(ParamID) override{return kResultOk;}
 tresult PLUGIN_API restartComponent(int32 flags) override{restartFlags|=flags;return kNotImplemented;}
};
static void apply_edits(IComponent* c,IEditController* ctrl,const std::map<ParamID,ParamValue>& edits){
 if(edits.empty())return;if(!ctrl)throw std::runtime_error("controller unavailable");
 FUnknownPtr<IAudioProcessor> p(c);if(!p)throw std::runtime_error("processor unavailable");
 ParameterChanges changes(4096);for(auto [id,v]:edits){bool found=false;for(int i=0;i<ctrl->getParameterCount();++i){ParameterInfo info{};if(ctrl->getParameterInfo(i,info)==kResultOk&&info.id==id){if(info.flags&ParameterInfo::kIsReadOnly)throw std::runtime_error("read-only parameter");if(info.stepCount>0&&std::abs(v*info.stepCount-std::round(v*info.stepCount))>1e-7)throw std::runtime_error("invalid discrete value");found=true;break;}}if(!found||!std::isfinite(v)||v<0||v>1)throw std::runtime_error("invalid parameter edit");if(ctrl->setParamNormalized(id,v)!=kResultOk)throw std::runtime_error("controller rejected edit");int32 idx;auto q=changes.addParameterData(id,idx);if(!q||q->addPoint(0,v,idx)!=kResultOk)throw std::runtime_error("parameter queue failed");}
 ProcessSetup setup{};setup.processMode=kOffline;setup.symbolicSampleSize=kSample32;setup.maxSamplesPerBlock=512;setup.sampleRate=44100;
 if(p->setupProcessing(setup)!=kResultOk||c->setActive(true)!=kResultOk)throw std::runtime_error("edit setup failed");
 struct Cleanup{IComponent* c;IAudioProcessor* p;bool processing=false;~Cleanup(){if(processing)p->setProcessing(false);c->setActive(false);}} cleanup{c,p.get()};
 if(p->setProcessing(true)!=kResultOk)throw std::runtime_error("edit processing failed");cleanup.processing=true;
 ProcessData data{};data.processMode=kOffline;data.symbolicSampleSize=kSample32;data.inputParameterChanges=&changes;
 if(p->process(data)!=kResultOk)throw std::runtime_error("parameter flush rejected");
}
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
struct NativeFrame : IPlugFrame {
 HWND window; IPlugView* view; uint32 refs=1;
 NativeFrame(HWND w,IPlugView* v):window(w),view(v){}
 tresult PLUGIN_API queryInterface(const TUID id,void** out) override {if(FUnknownPrivate::iidEqual(id,IPlugFrame::iid)||FUnknownPrivate::iidEqual(id,FUnknown::iid)){*out=static_cast<IPlugFrame*>(this);addRef();return kResultOk;}*out=nullptr;return kNoInterface;}
 uint32 PLUGIN_API addRef() override{return ++refs;}
 uint32 PLUGIN_API release() override{auto n=--refs;if(!n)delete this;return n;}
 tresult PLUGIN_API resizeView(IPlugView* v,ViewRect* r) override {if(v!=view||!r||r->getWidth()<1||r->getHeight()<1||r->getWidth()>8192||r->getHeight()>8192)return kInvalidArgument;RECT rect{0,0,r->getWidth(),r->getHeight()};if(!AdjustWindowRect(&rect,WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU,FALSE)||!SetWindowPos(window,nullptr,0,0,rect.right-rect.left,rect.bottom-rect.top,SWP_NOMOVE|SWP_NOZORDER))return kResultFalse;return view->onSize(r);}
};
static LRESULT CALLBACK editor_proc(HWND w,UINT m,WPARAM a,LPARAM b){if(m==WM_CLOSE){PostQuitMessage(0);return 0;}return DefWindowProcW(w,m,a,b);}
static void native_window(IEditController* ctrl){
 if(!ctrl)throw std::runtime_error("controller unavailable");auto view=owned(ctrl->createView(ViewType::kEditor));if(!view||view->isPlatformTypeSupported(kPlatformTypeHWND)!=kResultTrue)throw std::runtime_error("plugin has no HWND editor");
 WNDCLASSW wc{};wc.lpfnWndProc=editor_proc;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"C360PluginEditor";wc.hCursor=LoadCursorW(nullptr,MAKEINTRESOURCEW(32512));if(!RegisterClassW(&wc)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS)throw std::runtime_error("window registration failed");
 HWND w=CreateWindowW(wc.lpszClassName,L"CUMBIA 360 - Close to save preset",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU,CW_USEDEFAULT,CW_USEDEFAULT,640,480,nullptr,nullptr,wc.hInstance,nullptr);if(!w)throw std::runtime_error("window creation failed");
 auto frame=owned(new NativeFrame(w,view.get()));struct Cleanup{HWND w;IPlugView* v;bool attached=false;~Cleanup(){if(attached)v->removed();v->setFrame(nullptr);DestroyWindow(w);}} cleanup{w,view.get()};
 if(view->setFrame(frame.get())!=kResultOk)throw std::runtime_error("setFrame failed");ViewRect r;if(view->getSize(&r)!=kResultOk||frame->resizeView(view.get(),&r)!=kResultOk)throw std::runtime_error("editor size failed");if(view->attached(w,kPlatformTypeHWND)!=kResultOk)throw std::runtime_error("attach failed");cleanup.attached=true;ShowWindow(w,SW_SHOW);MSG msg;int result;while((result=GetMessageW(&msg,nullptr,0,0))>0){TranslateMessage(&msg);DispatchMessageW(&msg);}if(result<0)throw std::runtime_error("message loop failed");
}
#else
static void native_window(IEditController*){throw std::runtime_error("Native editor currently requires Windows");}
#endif
void plugin_state(const std::string& path,const std::string& cid,const std::string& input,const std::string& output,bool window=false){
 std::map<ParamID,ParamValue> edits;uint32 id;double value;while(std::cin>>id){if(!(std::cin>>value)||edits.size()>=4096||!edits.emplace(id,value).second)throw std::runtime_error("invalid edit input");}if(!std::cin.eof())throw std::runtime_error("invalid edit input");
 std::string error;auto module=VST3::Hosting::Module::create(path,error);if(!module)throw std::runtime_error(error);auto factory=module->getFactory();
 for(const auto& cls:factory.classInfos())if(cls.ID().toString()==cid&&cls.category()=="Audio Module Class"){
 auto c=factory.createInstance<IComponent>(cls.ID());auto host=owned(new HostApplication);if(!c||c->initialize(host.get())!=kResultOk)throw std::runtime_error("component init failed");
 struct Guard{IComponent* c;IPtr<IEditController> ctrl;bool separate=false;~Guard(){if(separate)ctrl->terminate();ctrl=nullptr;c->terminate();}}g{c.get()};
 FUnknownPtr<IEditController> embedded(c.get());if(embedded)g.ctrl=embedded;else{TUID id;if(c->getControllerClassId(id)==kResultOk){g.ctrl=factory.createInstance<IEditController>(VST3::UID(id));if(g.ctrl){if(g.ctrl->initialize(host.get())!=kResultOk)throw std::runtime_error("controller init failed");g.separate=true;}}}
 ControllerLink link;link.connect(c.get(),g.ctrl.get(),g.separate);
 if(g.ctrl){auto stream=owned(new MemoryStream);if(c->getState(stream)==kResultOk){stream->seek(0,IBStream::kIBSeekSet,nullptr);g.ctrl->setComponentState(stream);}}
 restore(input,cls.ID(),c.get(),g.ctrl.get());
 auto handler=owned(new EditHandler);if(g.ctrl)g.ctrl->setComponentHandler(handler.get());
 struct Detach{IEditController* c;~Detach(){if(c)c->setComponentHandler(nullptr);}} detach{g.ctrl.get()};
 apply_edits(c.get(),g.ctrl.get(),edits);
 if(window){native_window(g.ctrl.get());if(handler->restartFlags)throw std::runtime_error("plugin requested unsupported restart");apply_edits(c.get(),g.ctrl.get(),handler->pending);}
 if(!output.empty()){auto stream=owned(FileStream::open(output.c_str(),"wb"));if(!stream||!PresetFile::savePreset(stream,FUID::fromTUID(cls.ID().data()),c.get(),g.ctrl.get()))throw std::runtime_error("preset save failed");}
 std::cout<<"C360/1\tPARAMETERS\n";if(g.ctrl){int n=g.ctrl->getParameterCount();if(n<0||n>4096)throw std::runtime_error("parameter count invalid");for(int i=0;i<n;++i){ParameterInfo info{};if(g.ctrl->getParameterInfo(i,info)!=kResultOk)continue;std::string title;for(auto ch:info.title){if(!ch)break;title+=ch<128?char(ch):'?';}std::cout<<info.id<<'\t'<<clean(title)<<'\t'<<std::setprecision(12)<<g.ctrl->getParamNormalized(info.id)<<'\t'<<info.flags<<'\t'<<info.stepCount<<'\n';}}return;
 }throw std::runtime_error("audio class not found");
}
void render_plugin(const std::string& path,const std::string& cid,int rate,int block,int64_t total,const std::string& output,std::vector<c360::Event> events,const std::string& preset){
 if((rate!=22050&&rate!=44100&&rate!=48000&&rate!=96000)||total>int64_t(rate)*30)throw std::runtime_error("invalid render duration/rate");
 auto points=c360::schedule(events,block,total);
 std::string error;auto module=VST3::Hosting::Module::create(path,error);if(!module)throw std::runtime_error(error);
 auto factory=module->getFactory();
 for(const auto& cls:factory.classInfos())if(cls.ID().toString()==cid&&cls.category()=="Audio Module Class"){
  auto c=factory.createInstance<IComponent>(cls.ID());if(!c)throw std::runtime_error("component missing");
  auto host=owned(new HostApplication); FUnknownPtr<IAudioProcessor> p(c.get());if(!p)throw std::runtime_error("processor missing");
  auto check=[](tresult r,const char* msg){if(r!=kResultOk)throw std::runtime_error(msg);};
  check(c->initialize(host.get()),"initialize failed");
  struct Guard{IComponent* c;IAudioProcessor* p;IPtr<IEditController> ctrl;bool ci=false,active=false,processing=false;~Guard(){if(processing)p->setProcessing(false);if(active)c->setActive(false);if(ci)ctrl->terminate();ctrl=nullptr;c->terminate();}} g{c.get(),p.get()};
  FUnknownPtr<IEditController> embedded(c.get());if(embedded)g.ctrl=embedded;else{TUID id;if(c->getControllerClassId(id)==kResultOk){g.ctrl=factory.createInstance<IEditController>(VST3::UID(id));if(g.ctrl){check(g.ctrl->initialize(host.get()),"controller init failed");g.ci=true;}}}
  ControllerLink link;link.connect(c.get(),g.ctrl.get(),g.ci);
  restore(preset,cls.ID(),c.get(),g.ctrl.get());
  FUnknownPtr<IMidiMapping> mapping(g.ctrl.get());
  if(c->getBusCount(kAudio,kInput)!=0||c->getBusCount(kAudio,kOutput)!=1||c->getBusCount(kEvent,kInput)<1)throw std::runtime_error("requires instrument with no audio inputs and one audio output");
  SpeakerArrangement arrangement{};check(p->getBusArrangement(kOutput,0,arrangement),"output arrangement unavailable");
  int channels=SpeakerArr::getChannelCount(arrangement);if(channels<1||channels>2)throw std::runtime_error("only mono/stereo supported");
  check(p->setBusArrangements(nullptr,0,&arrangement,1),"bus arrangement rejected");
  check(c->activateBus(kAudio,kOutput,0,true),"audio bus activation failed");check(c->activateBus(kEvent,kInput,0,true),"event bus activation failed");
  ProcessSetup setup{};setup.processMode=kOffline;setup.symbolicSampleSize=kSample32;setup.maxSamplesPerBlock=block;setup.sampleRate=rate;
  check(p->canProcessSampleSize(kSample32),"float32 unsupported");check(p->setupProcessing(setup),"offline setup failed");check(c->setActive(true),"activation failed");g.active=true;check(p->setProcessing(true),"processing activation failed");g.processing=true;
  std::vector<float> left(block),right(block);float* buffers[]={left.data(),right.data()};AudioBusBuffers bus{};bus.numChannels=channels;bus.channelBuffers32=buffers;
  EventList list(4096),outEvents(4096);ParameterChanges params(256),outParams(256);size_t cursor=0;int mapped=0,unmapped=0;double sum=0;c360::Audio audio;audio.samples.reserve(total);
  for(int64_t base=0;base<total;base+=block){int n=int(std::min<int64_t>(block,total-base));list.clear();outEvents.clear();params.clearQueue();outParams.clearQueue();std::fill(left.begin(),left.end(),0);std::fill(right.begin(),right.end(),0);bus.silenceFlags=0;
   while(cursor<points.size()&&points[cursor].event.frame<base+n){auto pt=points[cursor++];auto e=pt.event;if(e.kind==c360::Kind::On||e.kind==c360::Kind::Off){Event v{};v.busIndex=0;v.sampleOffset=pt.offset;if(e.kind==c360::Kind::On){v.type=Event::kNoteOnEvent;v.noteOn.channel=e.channel;v.noteOn.pitch=e.key;v.noteOn.velocity=pt.normalized;v.noteOn.noteId=pt.noteId;}else{v.type=Event::kNoteOffEvent;v.noteOff.channel=e.channel;v.noteOff.pitch=e.key;v.noteOff.noteId=pt.noteId;v.noteOff.velocity=pt.normalized;}check(list.addEvent(v),"event list full");}else{ParamID id;int16 cc=e.kind==c360::Kind::Bend?kPitchBend:e.key;if(mapping&&mapping->getMidiControllerAssignment(0,e.channel,cc,id)==kResultOk){int32 index;auto q=params.addParameterData(id,index);if(!q)throw std::runtime_error("parameter queue full");check(q->addPoint(pt.offset,pt.normalized,index),"parameter point failed");++mapped;}else ++unmapped;}}
   ProcessData data{};data.processMode=kOffline;data.symbolicSampleSize=kSample32;data.numSamples=n;data.numOutputs=1;data.outputs=&bus;data.inputEvents=&list;data.outputEvents=&outEvents;data.inputParameterChanges=&params;data.outputParameterChanges=&outParams;check(p->process(data),"plugin process failed");
   for(int i=0;i<n;++i){double s=channels==2?(double(left[i])+right[i])*.5:left[i];if(!std::isfinite(s))throw std::runtime_error("nonfinite audio");audio.peak=std::max(audio.peak,std::abs(s));sum+=s*s;audio.samples.push_back(float(std::clamp(s,-1.,1.)));}
  }
  audio.rms=std::sqrt(sum/total);c360::wav(output,audio,rate);std::cout<<"C360/1\tPLUGIN_AUDIO\n"<<std::setprecision(12)<<audio.peak<<'\t'<<audio.rms<<'\t'<<channels<<'\t'<<mapped<<'\t'<<unmapped<<'\n';return;
 }
 throw std::runtime_error("audio class not found");
}
