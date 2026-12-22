#include "Doomlike.h"
#include "CILoading.h"
#include "Modules/ModuleManager.h"

class FDoomlikeModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override { CILoading::Register(); }
	virtual void ShutdownModule() override { CILoading::Unregister(); }
};

IMPLEMENT_PRIMARY_GAME_MODULE(FDoomlikeModule, Doomlike, "Doomlike");
