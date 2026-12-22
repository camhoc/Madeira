# SPDX-License-Identifier: MIT
from pathlib import Path
import subprocess, sys
source=Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
path=source/'Source/Windows/WOW64/Module.cpp'
text=path.read_text()
a=text.index('  {\n    // All threads construct')
b=text.index('\n#endif',a)
fragment=text[a:b]
cpp='''#include "nf7_l1.h"
#include <cassert>
#include <cstdlib>
#include <optional>
#include <cstdio>
namespace cfg {
static std::string_view APP_CONFIG_NAME;
static std::optional<bool> chosen;
static bool DYNAMICL1CACHE = true;
}
namespace FEXCore::Config {
constexpr int CONFIG_DYNAMICL1CACHE=10;
bool Exists(int opt) {return cfg::chosen.has_value();}
void Set(int opt,const char *s){cfg::DYNAMICL1CACHE=(s[0]!='0');}
}
namespace LogMan::Msg {template<typename... T> void EFmt(const char*, T...){} }
#define FEX_CONFIG_OPT(name, option) auto name = []{return cfg::option;}
int main() {
 int n=0;
 for(auto app:{"NFSW.EXE","nfsw.exe","NfSw.ExE","other.exe","nfsw.exe.old","nfsw.ex",""}) {
   cfg::APP_CONFIG_NAME=app;
   bool target=cfg::APP_CONFIG_NAME=="NFSW.EXE"||cfg::APP_CONFIG_NAME=="nfsw.exe"||cfg::APP_CONFIG_NAME=="NfSw.ExE";
   for(auto setting:{"UNSET","","0","1","2","off","true","00"}) {
      auto val=std::string_view{setting};
      if(val=="UNSET") unsetenv("MADEIRA_NFSW_FEX");
      else setenv("MADEIRA_NFSW_FEX",setting,1);
      const bool active=target && (val=="UNSET" || val=="" || val=="1");
      for(int flag=-1;flag<=1;flag++) {
        cfg::chosen.reset();
        if(flag>=0)cfg::chosen=flag;
        cfg::DYNAMICL1CACHE=cfg::chosen.value_or(true);
''' +fragment+'''
        assert(Nfsw7::Enabled==active);
        assert(Nfsw7::FixedL1==(active && flag!=1));
        assert(cfg::DYNAMICL1CACHE==cfg::chosen.value_or(!active));
        n++;
      }
   }
 }
 printf("%d mock config cases checked\\n",n);
}
'''
tmp=Path('guardtest')
tmp.mkdir(exist_ok=True)
(tmp/'g.cpp').write_text(cpp)
subprocess.run(['c++','-std=c++20','-I'+str(source/'FEXCore/Source/Interface/Core'),str(tmp/'g.cpp'),'-o',str(tmp/'g')],check=True)
subprocess.run([str(tmp/'g')],check=True)
