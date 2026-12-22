// Trailer recorder: run the game with  -CIDemo -benchmark -fps=30  and it plays a scripted fight in every map,
// writing each frame (HUD included) to Saved/Demo/f00000.jpg ... and the scene cuts to Saved/Demo/scenes.txt.
// Add  -CINoHUD -CIDemoDir=DemoClean  for footage without the HUD (weapon only), written to Saved/DemoClean.
// Add  -CIDemoFrom=4 -CIDemoTo=6  to film only those scenes (counted from 1, both included).
// Fixed time step (-benchmark -fps=30) makes every frame exactly 1/30 s of game time however slow the capture is.
#include "CIPlayerController.h"
#include "CIWeaponComponent.h"
#include "CIHealthComponent.h"
#include "CIRun.h"
#include "UI/CIEndScreenWidget.h"
#include "CIArenaDirector.h"
#include "CIEnemy.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "CIPortal.h"
#include "CIInteractable.h"
#include "CIAbilityComponent.h"
#include "UI/CIChapterReviewWidget.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "HAL/PlatformFileManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Components/AudioComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Widgets/SWindow.h"

namespace
{
	/** One shot of the trailer: a real arena of a map, started for real, plus optional extra enemies (bosses). */
	struct FDemoScene
	{
		const TCHAR* Tag;       // scene name in scenes.txt
		const TCHAR* Map;
		const TCHAR* Director;  // part of the arena director's label; empty = stay at the player start
		int32 Weapon;
		const TCHAR* Extra;     // comma separated BP_Enemy_ names spawned in front of the player
		float Length;           // seconds of footage
		int32 Ability;          // -1 none, else ability index used mid-scene
	};

	// v0.10.2 trailer: real waves in the real arenas, the player aims at the nearest enemy and strafes.
	const FDemoScene Scenes[] = {
		{ TEXT("S01_Arena"),    TEXT("MAP_Arena"),       TEXT("Arena_Yonetici"),     1, TEXT("Kosucu,Kultist"),                 7.0f, -1 },
		{ TEXT("S02_Pazar"),    TEXT("MAP_04_Sehir"),    TEXT("Pazar_Yonetici"),     2, TEXT(""),                 7.0f, -1 },
		{ TEXT("S03_Kilise"),   TEXT("MAP_04_Sehir"),    TEXT("Kilise_Yonetici"),    3, TEXT("PasRahibi"),        7.0f, -1 },
		{ TEXT("S04_Surlar"),   TEXT("MAP_05_Surlar"),   TEXT("Dis_Halka"),          1, TEXT("Kosucu,Bombaci,Kultist"),                 7.0f, 0 },
		{ TEXT("S05_Meydan"),   TEXT("MAP_06_Meydan"),   TEXT("Meydan_Yonetici"),    2, TEXT(""),                 7.0f, -1 },
		{ TEXT("S06_Kolos"),    TEXT("MAP_06_Meydan"),   TEXT("Meydan_Yonetici"),    3, TEXT("Kolos"),            8.0f, 2 },
		{ TEXT("S07_Kripta"),   TEXT("MAP_07_Mahzen"),   TEXT("Kripta_Yonetici"),    4, TEXT(""),                 7.0f, -1 },
		{ TEXT("S08_Sarnic"),   TEXT("MAP_08_Sarnic"),   TEXT("Sarnic_Yonetici"),    3, TEXT("PasRahibi"),        7.0f, 1 },
		{ TEXT("S09_Katedral"), TEXT("MAP_09_Katedral"), TEXT("Katedral_Yonetici"),  2, TEXT("Rahibe"),           8.0f, -1 },
		{ TEXT("S10_Kardinal"), TEXT("MAP_Arena"),       TEXT("Arena2_Yonetici"),    3, TEXT("Boss"),             7.0f, 0 },
		{ TEXT("S11_Taht"),     TEXT("MAP_10_Taht"),     TEXT("Taht_Yonetici"),      4, TEXT("KisKrali"),         9.0f, 2 },
		// the demo chapter, for the website: -CIDemoFrom=12 -CIDemoTo=16
		{ TEXT("D1_Avlu"),      TEXT("MAP_Demo"),        TEXT("Demo_1_Avlu"),        1, TEXT("Kosucu,Kultist"),   6.0f, 0 },
		{ TEXT("D2_Mahzen"),    TEXT("MAP_Demo"),        TEXT("Demo_2_Mahzen"),      4, TEXT("PasRahibi"),        6.0f, -1 },
		{ TEXT("D3_Katedral"),  TEXT("MAP_Demo"),        TEXT("Demo_3_Katedral"),    3, TEXT("Bombaci,Golge"),    6.0f, 1 },
		{ TEXT("D4_Suru"),      TEXT("MAP_Demo"),        TEXT("Demo_4_Taht"),        2, TEXT("PasDevi"),          6.0f, 2 },
		{ TEXT("D5_Yansima"),   TEXT("MAP_Demo"),        TEXT("Demo_4_Taht"),        4, TEXT("KisKrali"),         8.0f, 2 },
	};
	constexpr int32 TrailerScenes = 11;   // filmed when no range is given

	// Match-cut shot: before its fight every scene films the same move with the same weapon (walk in, slow drift,
	// one shot on the same frame), so the edit can cut from map to map on an identical frame.
	constexpr int32 MatchWeapon = 1;
	constexpr float MatchStart = 0.6f;
	constexpr float MatchLength = 2.4f;
	constexpr float MatchShot = 1.7f;

	/** Saved/Demo, or Saved/<name> with -CIDemoDir=<name>. */
	FString DemoDir()
	{
		FString Name = TEXT("Demo");
		FParse::Value(FCommandLine::Get(), TEXT("CIDemoDir="), Name);
		return FPaths::ProjectSavedDir() / Name;
	}

	int32 DemoScene = -1;      // survives level loads
	TWeakObjectPtr<ACIArenaDirector> DemoDirector;
	bool bDemoCombat = false;
	float DemoCombatStart = 0.0f;
	int32 DemoFrame = 0;
	FString DemoLog;
	TWeakObjectPtr<AActor> DemoTarget;
	float DemoRetarget = 0.0f;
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
	int32 NumScenes = TrailerScenes;
	FParse::Value(FCommandLine::Get(), TEXT("CIDemoTo="), NumScenes);
	NumScenes = FMath::Clamp(NumScenes, 1, int32(UE_ARRAY_COUNT(Scenes)));
	if (DemoScene < 0)
	{
		DemoScene = 1;
		FParse::Value(FCommandLine::Get(), TEXT("CIDemoFrom="), DemoScene);
		DemoScene = FMath::Clamp(DemoScene, 1, NumScenes) - 1;
	}
	const FDemoScene& Scene = Scenes[DemoScene];
	if (!Level.Equals(Scene.Map, ESearchCase::IgnoreCase))
	{
		ConsoleCommand(FString::Printf(TEXT("open %s"), Scene.Map));
		return;
	}
	DemoTime += DeltaTime;
	Walker->SetCanBeDamaged(false);

	if (!bDemoSetup && DemoTime > 0.3f)
	{
		bDemoSetup = true;
		ConsoleCommand(TEXT("DisableAllScreenMessages"));   // no "Preparing Textures" text in the footage
		for (int32 i = 0; i < FCIRun::NumAbilities; ++i)
		{
			FCIRun::UnlockAbility(i);
		}
		CIArm(MatchWeapon);
		DemoDirector = nullptr;
		bDemoCombat = false;
		// Into the arena: stand off its centre on the navmesh; its waves start after the match-cut shot.
		if (FCString::Strlen(Scene.Director) > 0)
		{
			for (TActorIterator<ACIArenaDirector> It(World); It; ++It)
			{
#if WITH_EDITOR
				const FString Label = It->GetActorLabel();
#else
				const FString Label = It->GetName();
#endif
				if (!Label.Contains(Scene.Director))
				{
					continue;
				}
				const FVector Center = It->GetActorLocation();
				FVector Spot = Center + FVector(-1100.0f, 0.0f, 0.0f);
				if (UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World))
				{
					FNavLocation OnNav;
					if (Nav->ProjectPointToNavigation(Spot, OnNav, FVector(900.0f, 900.0f, 600.0f)))
					{
						Spot = OnNav.Location;
					}
				}
				Walker->TeleportTo(Spot + FVector(0.0f, 0.0f, 100.0f), FRotator(0.0f, (Center - Spot).Rotation().Yaw, 0.0f));
				SetControlRotation(FRotator(0.0f, (Center - Spot).Rotation().Yaw, 0.0f));
				DemoDirector = *It;
				break;
			}
		}
		DemoYaw = GetControlRotation().Yaw;
		DemoTarget = nullptr;
		DemoRetarget = 0.0f;
	}
	if (!bDemoSetup)
	{
		return;
	}

	if (!bDemoCombat)
	{
		// The match-cut shot: level camera, steady walk forward, a slow drift right, one shot at MatchShot.
		const float M = DemoTime - MatchStart;
		SetControlRotation(FRotator(0.0f, DemoYaw + FMath::Max(0.0f, M) * 5.0f, 0.0f));
		if (M >= 0.0f)
		{
			Walker->AddMovementInput(FRotationMatrix(FRotator(0.0f, GetControlRotation().Yaw, 0.0f)).GetUnitAxis(EAxis::X), 0.35f);
			const bool bShot = M >= MatchShot && M < MatchShot + 0.1f;
			if (bShot != bDemoFiring)
			{
				bDemoFiring = bShot;
				CIFire(bShot ? 1 : 0);
			}
			if (M < DeltaTime)
			{
				DemoLog += FString::Printf(TEXT("%d %s_M\n"), DemoFrame, Scene.Tag);
			}
			CaptureDemoFrame();
		}
		if (M < MatchLength)
		{
			return;
		}
		// Then the fight: the scene's weapon, the arena's waves for real, the extra enemies in front.
		CIFire(0);
		bDemoFiring = false;
		bDemoCombat = true;
		DemoCombatStart = DemoTime;
		CIArm(Scene.Weapon);
		if (DemoDirector.IsValid())
		{
			DemoDirector->StartArena();
		}
		TArray<FString> Names;
		FString(Scene.Extra).ParseIntoArray(Names, TEXT(","));
		for (int32 i = 0; i < Names.Num(); ++i)
		{
			CISpawn(Names[i], 1500.0f + i * 200.0f, (i - (Names.Num() - 1) * 0.5f) * 20.0f);
		}
		DemoYaw = GetControlRotation().Yaw;
	}

	// Footage starts once the first wave is in; the player turns to the nearest enemy in sight and strafes.
	const float Lead = 3.2f;
	const float T = DemoTime - DemoCombatStart - Lead;
	const FVector Eye = Walker->GetPawnViewLocation();
	DemoRetarget -= DeltaTime;
	ACIEnemy* Current = Cast<ACIEnemy>(DemoTarget.Get());
	if (!Current || Current->IsDead() || DemoRetarget <= 0.0f)
	{
		DemoRetarget = 0.6f;
		ACIEnemy* Best = nullptr;
		float BestScore = TNumericLimits<float>::Max();
		const FVector Forward = GetControlRotation().Vector();
		for (TActorIterator<ACIEnemy> It(World); It; ++It)
		{
			if (It->IsDead())
			{
				continue;
			}
			const FVector To = It->GetActorLocation() - Eye;
			const float Dist = To.Size();
			if (Dist > 4500.0f || !LineOfSightTo(*It))
			{
				continue;
			}
			// Prefer what is already in front, so the camera does not whip around every half second.
			const float Score = Dist * (2.0f - FVector::DotProduct(Forward, To.GetSafeNormal()));
			if (Score < BestScore)
			{
				BestScore = Score;
				Best = *It;
			}
		}
		if (Best)
		{
			DemoTarget = Best;
			Current = Best;
		}
	}
	FRotator Want(-2.0f, DemoYaw + FMath::Sin(DemoTime * 0.6f) * 25.0f, 0.0f);
	if (Current)
	{
		Want = (Current->GetActorLocation() + FVector(0.0f, 0.0f, 60.0f) - Eye).Rotation();
		DemoYaw = Want.Yaw;
	}
	const FRotator Now = FMath::RInterpTo(GetControlRotation(), Want, DeltaTime, 6.0f);
	// Pitch kept near level: a camera that dips to the floor at close or dying enemies reads badly in the trailer.
	SetControlRotation(FRotator(FMath::Clamp(FRotator::NormalizeAxis(Now.Pitch), -8.0f, 14.0f), Now.Yaw, 0.0f));
	// Circle-strafe: sideways with a slow change of direction, a little forward and back.
	const FRotator Flat(0.0f, Now.Yaw, 0.0f);
	Walker->AddMovementInput(FRotationMatrix(Flat).GetUnitAxis(EAxis::Y), 0.6f * FMath::Sin(DemoTime * 0.8f));
	Walker->AddMovementInput(FRotationMatrix(Flat).GetUnitAxis(EAxis::X), 0.35f * FMath::Sin(DemoTime * 0.5f));
	// keep off the walls: a camera pressed against stone films nothing
	for (int32 Turn = 0; Turn < 8; ++Turn)
	{
		const FVector Way = FRotator(0.0f, Flat.Yaw + Turn * 45.0f, 0.0f).Vector();
		const FVector From = Walker->GetActorLocation();
		FHitResult Wall;
		if (GetWorld()->LineTraceSingleByObjectType(Wall, From, From + Way * 450.0f, FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			Walker->AddMovementInput(-Way, 1.0f - Wall.Distance / 450.0f);
		}
	}

	const float AimError = Current ? FMath::Abs(FRotator::NormalizeAxis(Want.Yaw - Now.Yaw)) : 180.0f;
	const bool bFire = T > -0.5f && Current && AimError < 8.0f;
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
		if (T < DeltaTime)
		{
			DemoLog += FString::Printf(TEXT("%d %s\n"), DemoFrame, Scene.Tag);
		}
		CaptureDemoFrame();
	}
	if (T >= Scene.Length)
	{
		CIFire(0);
		bDemoFiring = false;
		bDemoSetup = false;
		bDemoAbility = false;
		bDemoCombat = false;
		DemoTime = 0.0f;
		++DemoScene;
		const FString Dir = DemoDir();
		FFileHelper::SaveStringToFile(DemoLog + FString::Printf(TEXT("%d END\n"), DemoFrame), *(Dir / TEXT("scenes.txt")));
		if (DemoScene >= NumScenes)
		{
			FPlatformMisc::RequestExit(false);
			return;
		}
		// Same map again (another arena or a boss): reload it so every scene starts clean.
		ConsoleCommand(FString::Printf(TEXT("open %s"), Scenes[DemoScene].Map));
	}
}

void ACIPlayerController::CaptureDemoFrame()
{
	if (SaveWindowShot(DemoDir() / FString::Printf(TEXT("f%05d.jpg"), DemoFrame)))
	{
		++DemoFrame;
	}
}

bool ACIPlayerController::IsTour()
{
	static const bool bTour = FParse::Param(FCommandLine::Get(), TEXT("CITour"));
	return bTour;
}

void ACIPlayerController::TickTour()
{
	// In-game half of the screen tour: HUD, pause menu, settings, both end screens, chapter review.
	const double Now = FPlatformTime::Seconds();
	if (TourNext == 0.0)
	{
		TourNext = Now + (FCIRun::Stats.Chapter >= 4 ? 4.0 : 9.0);
		return;
	}
	if (UCIHealthComponent* Health = GetPawn() ? GetPawn()->FindComponentByClass<UCIHealthComponent>() : nullptr)
	{
		Health->Health = FMath::Max(Health->Health, 74.0f);
	}
	if (Now < TourNext || !GetPawn())
	{
		return;
	}
	TourNext = Now + 2.0;
	if (!FCIRun::bShowcase && FCIRun::Stats.Chapter >= 4)
	{
		// Every further map once: one that was left out of the package drops back to the main menu, and its picture is missing.
		const int32 Chapter = FCIRun::Stats.Chapter;
		SaveWindowShot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Tour/5%d_chapter.jpg"), Chapter % 10));
		if (Chapter < FCIRun::NumChapters) { FCIRun::StartChapter(this, Chapter + 1); }
		else { FCIRun::StartShowcase(this); }
		return;
	}
	if (FCIRun::bShowcase)
	{
		// Last stop: the demo chapter. With -CITest=showcase as well the tour goes on by playing it to its end screen,
		// which is how the packaged game (no log, no map argument) is checked.
		static bool bPhotographed = false;
		if (!bPhotographed)
		{
			bPhotographed = true;
			SaveWindowShot(FPaths::ProjectSavedDir() / TEXT("Tour/26_demo.jpg"));
			TourNext = Now + 1.0;
		}
		else if (SelfTest() == TEXT("showcase"))
		{
			TourNext = 1.0;
			TickShowcaseTest();
		}
		else
		{
			FPlatformMisc::RequestExit(false);
		}
		return;
	}
	auto Shot = [](const TCHAR* Name) { SaveWindowShot(FPaths::ProjectSavedDir() / TEXT("Tour") / FString(Name) + TEXT(".jpg")); };
	switch (TourStep++)
	{
	case 0: Shot(TEXT("20_hud_start")); CIArm(2); CIAllAbilities(); break;
	case 1: CISpawn(TEXT("Boss"), 1500.0f, 0.0f); break;
	case 2: case 3: break;
	case 4: Shot(TEXT("21_hud_boss")); TogglePauseMenu(); break;
	case 5: Shot(TEXT("22_pause")); ResumeGame(); CompleteChapter(false, []() {}); break;
	case 6: case 7: break;
	case 8: Shot(TEXT("23_review")); ContinueAfterReview(); ShowEndScreen(false); break;
	case 9: Shot(TEXT("24_death")); EndScreen->RemoveFromParent(); FCIRun::bEndless = true; FCIRun::EndlessWave = 12; ShowEndScreen(false); break;
	case 10: Shot(TEXT("25_endless")); FCIRun::StartChapter(this, 4); break;
	default: break;
	}
}

const FString& ACIPlayerController::SelfTest()
{
	static const FString Name = []() { FString V; FParse::Value(FCommandLine::Get(), TEXT("CITest="), V); return V; }();
	return Name;
}

void ACIPlayerController::TickShowcaseTest()
{
	static int32 Phase = 0, Arena = 0;
	static double Next = 0.0, PhaseStart = 0.0;
	static TSet<FString> Seen;
	static bool bAllOk = true;
	const double Now = FPlatformTime::Seconds();
	if (Next == 0.0)
	{
		Next = Now + 6.0;
		PhaseStart = Now;
	}
	APawn* MyPawn = GetPawn();
	if (Now < Next || !MyPawn)
	{
		return;
	}
	Next = Now + 0.25;
	auto Say = [](const FString& Line) { UE_LOG(LogTemp, Display, TEXT("CITEST %s"), *Line); };
	auto Check = [&](bool bOk, const FString& What) { bAllOk &= bOk; Say(FString::Printf(TEXT("%s %s"), bOk ? TEXT("ok  ") : TEXT("BAD "), *What)); };
	auto Go = [&](int32 To, double Wait) { Phase = To; Next = Now + Wait; PhaseStart = Now; };
	auto Finish = [&]()
	{
		Say(FString::Printf(TEXT("%s %s"), bAllOk ? TEXT("PASS") : TEXT("FAIL"), *SelfTest()));
		FPlatformMisc::RequestExit(false);
		Next = Now + 1000.0;
	};
	auto FindDirector = [this](int32 Number) -> ACIArenaDirector*
	{
		for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
		{
			if (It->SpawnTag == FName(*FString::Printf(TEXT("CISpawnD%d"), Number))) { return *It; }
		}
		return nullptr;
	};
	if (UCIHealthComponent* Health = MyPawn->FindComponentByClass<UCIHealthComponent>())
	{
		Health->Health = 200.0f;
	}
	for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It) { Seen.Add(It->GetClass()->GetName().Replace(TEXT("BP_Enemy_"), TEXT("")).Replace(TEXT("_C"), TEXT(""))); }
	const UCIWeaponComponent* Weapons = GetWeapons();
	const bool bPathsOnly = SelfTest() == TEXT("paths");   // only the walk check: seconds instead of minutes
	switch (Phase)
	{
	case 0:
	{
		if (bPathsOnly)
		{
			Go(3, 0.5);
			return;
		}
		bool bAll = Weapons != nullptr;
		for (int32 i = 0; Weapons && i < UCIWeaponComponent::NumWeapons; ++i) { bAll &= Weapons->IsOwned(i); }
		Check(FCIRun::bShowcase && FCIRun::Stats.Chapter == 0, TEXT("demo mode"));
		Check(bAll && FCIRun::HasAbility(0) && FCIRun::HasAbility(1) && FCIRun::HasAbility(2), TEXT("all weapons and abilities"));
		Check(FCIRun::Stats.SecretsTotal == 4, FString::Printf(TEXT("%d secrets"), FCIRun::Stats.SecretsTotal));
		Arena = 1;
		Go(1, 0.5);
		return;
	}
	case 1:
		if (ACIArenaDirector* D = FindDirector(Arena))
		{
			if (Arena < 4)
			{
				MyPawn->TeleportTo(D->GetActorLocation() + FVector(-900.0f, 0.0f, -150.0f), FRotator::ZeroRotator, false, true);
				D->StartArena();
			}
			Go(2, 1.0);
			return;
		}
		Check(false, FString::Printf(TEXT("arena %d missing"), Arena));
		Finish();
		return;
	case 2:
	{
		for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
		{
			if (!It->IsDead() && It->IsAwake()) { UGameplayStatics::ApplyDamage(*It, 700.0f, this, MyPawn, UCIAbilityDamageType::StaticClass()); }
		}
		const ACIArenaDirector* D = FindDirector(Arena);
		if (D && D->IsCleared())
		{
			Check(FCIRun::Checkpoint.bValid && FCIRun::Checkpoint.Cleared.Contains(D->GetFName()), FString::Printf(TEXT("arena %d cleared in %.0f s, checkpoint"), Arena, Now - PhaseStart));
			++Arena;
			Go(Arena == 4 ? 3 : Arena > 4 ? 5 : 1, 1.0);
		}
		else if (Now - PhaseStart > 90.0)
		{
			Check(false, FString::Printf(TEXT("arena %d not cleared"), Arena));
			Finish();
		}
		return;
	}
	case 3:
		// Everything opened: the whole way must be walkable (the chasm splits it).
		for (TActorIterator<ACIDoor> It(GetWorld()); It; ++It) { It->StayOpenTime = 0.0f; It->Open(); }
		Go(4, 6.0);
		return;
	case 4:
	{
		UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
		if (Nav && Nav->IsNavigationBuildInProgress() && Now - PhaseStart < 60.0)
		{
			return;
		}
		Say(FString::Printf(TEXT("navigation: %d build tasks left, waited %.0f s, data %s"), Nav ? Nav->GetNumRemainingBuildTasks() : -1, Now - PhaseStart,
			Nav ? *GetNameSafe(Nav->GetDefaultNavDataInstance()) : TEXT("none")));
		TMap<FString, FVector> Marks;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			for (const FName& Tag : It->Tags)
			{
				if (Tag.ToString().StartsWith(TEXT("CIPath_"))) { Marks.Add(Tag.ToString(), It->GetActorLocation()); }
			}
		}
		// Every map: each enemy spawn point of an arena must be on the navigation mesh, with a way to that arena's other points.
		for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
		{
			int32 Off = 0, Cut = 0;
			FVector Hub = FVector::ZeroVector;
			bool bHub = false;
			FString Where;
			for (const AActor* Point : It->SpawnPoints)
			{
				FNavLocation On;
				if (!Point || !Nav || !Nav->ProjectPointToNavigation(Point->GetActorLocation(), On, FVector(200.0f, 200.0f, 300.0f)))
				{
					++Off;
					Where += Point ? TEXT(" ") + Point->GetActorLocation().ToCompactString() : FString();
					continue;
				}
				if (!bHub) { bHub = true; Hub = On.Location; continue; }
				const UNavigationPath* Way = UNavigationSystemV1::FindPathToLocationSynchronously(this, On.Location, Hub, MyPawn);
				if (!Way || !Way->IsValid() || Way->IsPartial()) { ++Cut; Where += TEXT(" cut:") + On.Location.ToCompactString(); }
			}
			// A few balconies have no way down: the director puts only shooters and flyers there (CanWalkFrom).
			Check(Off == 0 && Cut * 2 < It->SpawnPoints.Num(), FString::Printf(TEXT("%s: %d spawn points, %d off the mesh, %d cut off%s"), *It->SpawnTag.ToString(), It->SpawnPoints.Num(), Off, Cut, *Where));
		}
		int32 Placed = 0, OffMesh = 0;
		FString OffWhere;
		for (TActorIterator<APawn> It(GetWorld()); It; ++It)   // the first map's enemies are plain Blueprint characters
		{
			const ACIEnemy* Enemy = Cast<ACIEnemy>(*It);
			if (*It == MyPawn || (Enemy && Enemy->bFlyer))
			{
				continue;
			}
			FNavLocation On;
			++Placed;
			if (!Nav || !Nav->ProjectPointToNavigation(It->GetActorLocation(), On, FVector(200.0f, 200.0f, 400.0f))) { ++OffMesh; OffWhere += TEXT(" ") + It->GetActorLocation().ToCompactString(); }
		}
		Check(OffMesh == 0, FString::Printf(TEXT("%d placed enemies, %d off the mesh%s"), Placed, OffMesh, *OffWhere));
		Check(Marks.Num() > 0 || bPathsOnly, FString::Printf(TEXT("%d path marks"), Marks.Num()));
		for (const TPair<FString, FVector>& M : Marks)
		{
			FString Base, Number;
			M.Key.Split(TEXT("_"), &Base, &Number, ESearchCase::CaseSensitive, ESearchDir::FromEnd);
			if (const FVector* To = Marks.Find(FString::Printf(TEXT("%s_%d"), *Base, FCString::Atoi(*Number) + 1)))
			{
				const UNavigationPath* Way = UNavigationSystemV1::FindPathToLocationSynchronously(this, M.Value, *To, MyPawn);
				Check(Way && Way->IsValid() && !Way->IsPartial(), FString::Printf(TEXT("way %s -> next, %.0f cm"), *M.Key, Way ? Way->GetPathLength() : -1.0f));
				FNavLocation On;
				if (Nav && !Nav->ProjectPointToNavigation(M.Value, On, FVector(200.0f, 200.0f, 300.0f))) { Say(FString::Printf(TEXT("     no navigation at %s %s"), *M.Key, *M.Value.ToCompactString())); }
			}
		}
		for (TActorIterator<ACIPortal> It(GetWorld()); It; ++It)
		{
			if (It->Destination && !bPathsOnly) { MyPawn->TeleportTo(It->GetActorLocation(), FRotator::ZeroRotator, false, true); }
		}
		if (bPathsOnly)
		{
			Finish();
			return;
		}
		Go(1, 2.0);
		return;
	}
	case 5:
	{
		for (const TCHAR* Name : { TEXT("Kultist"), TEXT("Kosucu"), TEXT("Bombaci"), TEXT("Golge"), TEXT("Yarasa"), TEXT("PasRahibi"), TEXT("PasDevi"), TEXT("KisKrali") })
		{
			Check(Seen.Contains(Name), FString::Printf(TEXT("met %s"), Name));
		}
		for (TActorIterator<ACIPortal> It(GetWorld()); It; ++It)
		{
			if (It->bVictoryPortal) { MyPawn->TeleportTo(It->GetActorLocation(), FRotator::ZeroRotator, false, true); }
		}
		Go(6, 3.0);
		return;
	}
	case 6:
		Check(ReviewWidget != nullptr, FString::Printf(TEXT("review, %d kills"), FCIRun::Stats.Kills));
		SaveWindowShot(FPaths::ProjectSavedDir() / TEXT("Tour/40_demo_review.jpg"));
		ContinueAfterReview();
		Go(7, 2.0);
		return;
	default:
		Check(EndScreen && EndScreen->bVictory && EndScreen->bShowcase && EndScreen->Rank == 0, TEXT("demo end screen, no leaderboard entry"));
		SaveWindowShot(FPaths::ProjectSavedDir() / TEXT("Tour/41_demo_end.jpg"));
		Finish();
		return;
	}
}

void ACIPlayerController::TickViewTest()
{
	static TArray<FString> Views;
	static int32 Index = -1;
	static double Next = 0.0;
	const double Now = FPlatformTime::Seconds();
	APawn* MyPawn = GetPawn();
	if (Next == 0.0)
	{
		FString List;
		FParse::Value(FCommandLine::Get(), TEXT("CIViews="), List, false);
		List.ParseIntoArray(Views, TEXT(";"));
		Next = Now + 7.0;
	}
	if (UCIHealthComponent* Health = MyPawn ? MyPawn->FindComponentByClass<UCIHealthComponent>() : nullptr)
	{
		Health->Health = FMath::Max(Health->Health, 150.0f);
	}
	if (Now < Next || !MyPawn)
	{
		return;
	}
	if (Index >= 0)
	{
		SaveWindowShot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("View/%02d.jpg"), Index));
	}
	if (!Views.IsValidIndex(++Index))
	{
		FPlatformMisc::RequestExit(false);
		Next = Now + 1000.0;
		return;
	}
	TArray<FString> V;
	Views[Index].ParseIntoArray(V, TEXT(","));
	auto Num = [&V](int32 i) { return V.IsValidIndex(i) ? FCString::Atof(*V[i]) : 0.0f; };
	const FRotator Look(Num(3), Num(4), 0.0f);
	MyPawn->TeleportTo(FVector(Num(0), Num(1), Num(2)), FRotator(0.0f, Look.Yaw, 0.0f), false, true);
	SetControlRotation(Look);
	Next = Now + FMath::Max(1.5f, Num(5));
	for (TActorIterator<ACIArenaDirector> It(GetWorld()); It && V.Num() > 6; ++It)
	{
		if (It->SpawnTag == FName(*V[6])) { It->StartArena(); }
	}
}

void ACIPlayerController::TickSelfTest()
{
	if (SelfTest() == TEXT("view"))
	{
		TickViewTest();
		return;
	}
	if (SelfTest() == TEXT("showcase") || SelfTest() == TEXT("paths"))
	{
		TickShowcaseTest();
		return;
	}
	static int32 Phase = 0;
	static double Next = 0.0, PhaseStart = 0.0;
	static FVector Expected = FVector::ZeroVector;
	static int32 LastWave = 0;
	const double Now = FPlatformTime::Seconds();
	APawn* MyPawn = GetPawn();
	if (Next == 0.0)
	{
		Next = Now + 4.0;
		PhaseStart = Now;
	}
	if (Now < Next || !MyPawn)
	{
		return;
	}
	Next = Now + 0.25;
	auto Say = [](const FString& Line) { UE_LOG(LogTemp, Display, TEXT("CITEST %s"), *Line); };
	auto Go = [&](int32 To, double Wait) { Phase = To; Next = Now + Wait; PhaseStart = Now; };
	auto Finish = [&](bool bPass, const FString& Why)
	{
		Say(FString::Printf(TEXT("%s %s: %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *SelfTest(), *Why));
		FPlatformMisc::RequestExit(false);
		Next = Now + 1000.0;
	};
	if (UCIHealthComponent* Health = MyPawn->FindComponentByClass<UCIHealthComponent>())
	{
		Health->Health = 100.0f;
	}
	ACIArenaDirector* Arena = nullptr;
	for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
	{
		if (!Arena || It->IsFighting() || (!Arena->IsFighting() && FVector::Dist(It->GetActorLocation(), MyPawn->GetActorLocation()) < FVector::Dist(Arena->GetActorLocation(), MyPawn->GetActorLocation())))
		{
			Arena = *It;
		}
	}
	const bool bEndlessTest = SelfTest() == TEXT("endless");
	if (SelfTest() == TEXT("music"))
	{
		// Sound on but silent: are all three stems running, and does the right one lead in calm, fight and boss fight?
		FApp::SetVolumeMultiplier(0.0f);
		auto Check = [&](int32 Mood) -> bool
		{
			bool bOk = Stems.Num() == 3 && MusicMood == Mood;
			FString Line;
			for (int32 i = 0; i < Stems.Num(); ++i)
			{
				bOk &= Stems[i] && Stems[i]->IsPlaying() && (i == Mood ? StemVolume[i] > 0.5f : StemVolume[i] < 0.05f);
				Line += FString::Printf(TEXT(" %d:%.2f"), Stems[i] && Stems[i]->IsPlaying() ? 1 : 0, StemVolume[i]);
			}
			Say(FString::Printf(TEXT("mood %d (want %d), stems playing:volume%s"), MusicMood, Mood, *Line));
			return bOk;
		};
		static bool bAll = true;
		switch (Phase)
		{
		case 0: Go(1, 5.0); return;
		case 1: bAll &= Check(1); CISpawn(TEXT("Boss"), 1500.0f, 0.0f); Go(2, 5.0); return;
		case 2:
			bAll &= Check(2);
			for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It) { It->RestoreCleared(); }
			for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It) { It->Destroy(); }
			Go(3, 6.0);
			return;
		default: bAll &= Check(0); Finish(bAll, TEXT("fight, boss, calm")); return;
		}
	}
	if (Phase == 0)
	{
		if (bEndlessTest)
		{
			FCIRun::StartEndless(this);
		}
		Go(1, 6.0);
		return;
	}
	if (!Arena)
	{
		Finish(false, TEXT("no arena"));
		return;
	}
	if (Phase == 1)
	{
		Say(FString::Printf(TEXT("arena %s, started by itself: %d"), *Arena->GetName(), Arena->IsFighting() ? 1 : 0));
		Arena->StartArena();
		Go(2, 0.5);
		return;
	}
	if (Phase == 2)
	{
		for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
		{
			if (!It->IsDead())
			{
				UGameplayStatics::ApplyDamage(*It, 600.0f, this, MyPawn, nullptr);
			}
		}
		if (bEndlessTest)
		{
			if (FCIRun::EndlessWave != LastWave)
			{
				LastWave = FCIRun::EndlessWave;
				Say(FString::Printf(TEXT("wave %d after %.1f s: %s"), LastWave, Now - PhaseStart, *FCIRun::EndlessSpec(LastWave)));
				PhaseStart = Now;
				if (LastWave >= 7)
				{
					Finish(true, TEXT("7 waves"));
				}
			}
			else if (Now - PhaseStart > 45.0)
			{
				Finish(false, FString::Printf(TEXT("stuck in wave %d"), LastWave));
			}
		}
		else if (FCIRun::Checkpoint.bValid)
		{
			Expected = FCIRun::Checkpoint.Where;
			Say(FString::Printf(TEXT("checkpoint at %s, weapons %s"), *Expected.ToCompactString(), *FString::JoinBy(FCIRun::Checkpoint.Cleared, TEXT(","), [](FName N) { return N.ToString(); })));
			MyPawn->SetActorLocation(Expected + FVector(0.0f, 0.0f, 400.0f));
			bRedKey = false;
			RestartAfterDeath();
			Go(3, 5.0);
		}
		else if (Now - PhaseStart > 100.0)
		{
			Finish(false, TEXT("no checkpoint"));
		}
		return;
	}
	if (Phase == 3)
	{
		const float Off = FVector::Dist(MyPawn->GetActorLocation(), Expected);
		bool bQuiet = true;
		for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
		{
			bQuiet &= !(FCIRun::Checkpoint.Cleared.Contains(It->GetFName()) && It->IsFighting());
		}
		SaveWindowShot(FPaths::ProjectSavedDir() / TEXT("Tour/30_checkpoint.jpg"));
		Finish(Off < 150.0f && bQuiet && FCIRun::Checkpoint.bValid, FString::Printf(TEXT("%.0f cm from the checkpoint, arena quiet %d"), Off, bQuiet ? 1 : 0));
	}
}

bool ACIPlayerController::SaveWindowShot(const FString& Path)
{
	if (!FSlateApplication::IsInitialized() || !GEngine || !GEngine->GameViewport)
	{
		return false;
	}
	TSharedPtr<SWindow> Window = GEngine->GameViewport->GetWindow();
	if (!Window.IsValid())
	{
		return false;
	}
	TArray<FColor> Pixels;
	FIntVector Size;
	if (!FSlateApplication::Get().TakeScreenshot(Window.ToSharedRef(), Pixels, Size) || Pixels.Num() == 0)
	{
		return false;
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
		return FFileHelper::SaveArrayToFile(Data, *Path);
	}
	return false;
}
