#pragma once
#include <stdexcept>
#include <utility>
// Cleanup in reverse order, including on exceptions.
struct Lifecycle {
 bool initialized=false, active=false;
 virtual bool initialize()=0;
 virtual bool activate()=0;
 virtual void deactivate() noexcept=0;
 virtual void terminate() noexcept=0;
 virtual ~Lifecycle()=default;
 void run(){
  struct Guard { Lifecycle& p; ~Guard(){if(p.active){p.deactivate();p.active=false;}if(p.initialized){p.terminate();p.initialized=false;}} } guard{*this};
  if(!(initialized=initialize())) throw std::runtime_error("initialize failed");
  if(!(active=activate())) throw std::runtime_error("activate failed");
 }
};
