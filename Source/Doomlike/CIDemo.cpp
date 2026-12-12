// Trailer recorder: run the game with  -CIDemo -benchmark -fps=30  and it plays a scripted fight in every map,
// writing each frame (HUD included) to Saved/Demo/f00000.jpg ... and the scene cuts to Saved/Demo/scenes.txt.
// Fixed time step (-benchmark -fps=30) makes every frame exactly 1/30 s of game time however slow the capture is.
#include "CIPlayerController.h"
#include "CIWeaponComponent.h"
#include "CIRun.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "HAL/PlatformFileManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Widgets/SWindow.h"

namespace
{
	struct FDemoScene
	{
		const TCHAR* Map;
		int32 Weapon;
		const TCHAR* Enemies;   // comma separated BP_Enemy_ names
		float Length;           // seconds of footage
		int32 Ability;          // -1 none, else ability index used mid-scene
	};

	const FDemoScene Scenes[] = {
		{ TEXT("MAP_Arena"),       3, TEXT("Kultist,PasDevi,Kultist,Kultist"), 6.5f, -1 },
		{ TEXT("MAP_04_Sehir"),    1, TEXT("Kosucu,Kosucu,Kultist,Kosucu,Kosucu"), 6.0f, -1 },
		{ TEXT("MAP_05_Surlar"),   2, TEXT("Bombaci,Kultist,Bombaci,Kultist"), 6.0f, -1 },
		{ TEXT("MAP_06_Meydan"),   3, TEXT("Golge,PasDevi,Golge,Kultist,Golge"), 6.5f, 0 },
		{ TEXT("MAP_07_Mahzen"),   4, TEXT("Yarasa,Rahibe,Yarasa"), 6.5f, -1 },
		{ TEXT("MAP_08_Sarnic"),   3, TEXT("Golge,PasRahibi,Golge,PasRahibi"), 6.0f, 1 },
		{ TEXT("MAP_09_Katedral"), 2, TEXT("Kultist,Kolos,Kultist"), 6.5f, -1 },
		{ TEXT("MAP_10_Taht"),     4, TEXT("Golge,KisKrali,Golge"), 8.0f, 2 },
	};

	int32 DemoScene = -1;      // survives level loads
	int32 DemoFrame = 0;
	FString DemoLog;
}

bool ACIPlayerController::IsDemoMode()
{
	static const bool bDemo = FParse::Param(FCommandLine::Get(), TEXT("CIDemo"));
	return bDemo;
}

void ACIPlayerController::TickDemo(float DeltaTime)
{
	UWorld* World = GetWorld();
	APawn* Walker = GetPawn();
	if (!World || !Walker)
	{
		return;
	}
	const FString Level = FCIRun::LevelName(this);
	constexpr int32 NumScenes = UE_ARRAY_COUNT(Scenes);
	if (DemoScene < 0 || !Level.Equals(Scenes[DemoScene].Map, ESearchCase::IgnoreCase))
	{
		// First tick ever, or a level we did not ask for (main menu): go to the next scene's map.
		if (DemoScene < 0)
		{
			DemoScene = 0;
		}
		if (!Level.Equals(Scenes[DemoScene].Map, ESearchCase::IgnoreCase))
		{
			ConsoleCommand(FString::Printf(TEXT("open %s"), Scenes[DemoScene].Map));
			return;
		}
	}
	const FDemoScene& Scene = Scenes[DemoScene];
	DemoTime += DeltaTime;
	Walker->SetCanBeDamaged(false);

	if (!bDemoSetup && DemoTime > 0.3f)
	{
		bDemoSetup = true;
		DemoYaw = GetControlRotation().Yaw;
		for (int32 i = 0; i < FCIRun::NumAbilities; ++i)
		{
			FCIRun::UnlockAbility(i);
		}
		CIArm(Scene.Weapon);
		TArray<FString> Names;
		FString(Scene.Enemies).ParseIntoArray(Names, TEXT(","));
		for (int32 i = 0; i < Names.Num(); ++i)
		{
			CISpawn(Names[i], 1250.0f + (i % 2) * 220.0f, (i - (Names.Num() - 1) * 0.5f) * 11.0f);
		}
	}
	// Footage starts once the level and enemies have settled; the camera drifts across the group.
	const float Lead = 2.8f;
	const float T = DemoTime - Lead;
	const float Sweep = FMath::Sin(T * 0.9f) * 14.0f;
	SetControlRotation(FRotator(-2.0f + FMath::Sin(T * 1.7f) * 1.5f, DemoYaw + Sweep, 0.0f));
	const bool bFire = (T > 0.6f && T < 2.4f) || (T > 3.0f && T < Scene.Length - 0.4f);
	if (bFire != bDemoFiring)
	{
		bDemoFiring = bFire;
		CIFire(bFire ? 1 : 0);
	}
	if (Scene.Ability >= 0 && !bDemoAbility && T > Scene.Length * 0.45f)
	{
		bDemoAbility = true;
		UseAbility(Scene.Ability);
	}

	if (T >= 0.0f)
	{
		if (DemoFrame == 0 || T < DeltaTime)
		{
			DemoLog += FString::Printf(TEXT("%d %s\n"), DemoFrame, Scene.Map);
		}
		CaptureDemoFrame();
	}
	if (T >= Scene.Length)
	{
		CIFire(0);
		bDemoFiring = false;
		bDemoSetup = false;
		bDemoAbility = false;
		DemoTime = 0.0f;
		++DemoScene;
		const FString Dir = FPaths::ProjectSavedDir() / TEXT("Demo");
		FFileHelper::SaveStringToFile(DemoLog + FString::Printf(TEXT("%d END\n"), DemoFrame), *(Dir / TEXT("scenes.txt")));
		if (DemoScene >= NumScenes)
		{
			FPlatformMisc::RequestExit(false);
			return;
		}
		ConsoleCommand(FString::Printf(TEXT("open %s"), Scenes[DemoScene].Map));
	}
}

void ACIPlayerController::CaptureDemoFrame()
{
	if (!FSlateApplication::IsInitialized() || !GEngine || !GEngine->GameViewport)
	{
		return;
	}
	TSharedPtr<SWindow> Window = GEngine->GameViewport->GetWindow();
	if (!Window.IsValid())
	{
		return;
	}
	TArray<FColor> Pixels;
	FIntVector Size;
	if (!FSlateApplication::Get().TakeScreenshot(Window.ToSharedRef(), Pixels, Size) || Pixels.Num() == 0)
	{
		return;
	}
	for (FColor& P : Pixels)
	{
		P.A = 255;
	}
	IImageWrapperModule& Wrappers = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
	TSharedPtr<IImageWrapper> Jpeg = Wrappers.CreateImageWrapper(EImageFormat::JPEG);
	if (Jpeg.IsValid() && Jpeg->SetRaw(Pixels.GetData(), Pixels.Num() * sizeof(FColor), Size.X, Size.Y, ERGBFormat::BGRA, 8))
	{
		const TArray64<uint8>& Data = Jpeg->GetCompressed(92);
		const FString Path = FPaths::ProjectSavedDir() / TEXT("Demo") / FString::Printf(TEXT("f%05d.jpg"), DemoFrame);
		FFileHelper::SaveArrayToFile(Data, *Path);
		++DemoFrame;
	}
}
