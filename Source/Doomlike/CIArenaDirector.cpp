#include "CIArenaDirector.h"
#include "CIRun.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIEnemy.h"
#include "CIBoss.h"
#include "CIPortal.h"
#include "CIInteractable.h"
#include "CIPickup.h"
#include "GameFramework/DamageType.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CISpriteActor.h"
#include "EngineUtils.h"
#include "NavigationSystem.h"
#include "NavigationData.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "PaperFlipbook.h"
#include "PaperFlipbookComponent.h"

ACIArenaDirector::ACIArenaDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void ACIArenaDirector::BeginPlay()
{
	Super::BeginPlay();

	if (SpawnPoints.Num() == 0)
	{
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(SpawnTag))
			{
				SpawnPoints.Add(*It);
			}
		}
	}
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6)) { SpawnFrames.Add(Tex); }
	SpawnSound = CIAssets::Sound(TEXT("S_Plasma_Explode"));
	WaveStartTime = -1.0f;
	if (bAutoStart)
	{
		StartArena();
	}
}

void ACIArenaDirector::StartArena()
{
	if (bStarted)
	{
		return;
	}
	bStarted = true;
	WaveStartTime = GetWorld()->GetTimeSeconds() + FirstWaveDelay;
	if (FCIRun::bEndless)
	{
		bEndless = true;
		Waves = { FCIRun::EndlessSpec(1) };
	}
}

void ACIArenaDirector::RestoreCleared()
{
	StopArena();
	bStarted = true;
	for (ACIDoor* Door : DoorsToOpen)
	{
		if (Door)
		{
			Door->Open();
		}
	}
	if (PortalToOpen)
	{
		PortalToOpen->Activate();
	}
}

void ACIArenaDirector::Announce(const FString& Text)
{
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->ShowMessage(FText::FromString(Text));
	}
}

TArray<AActor*> ACIArenaDirector::RemainingEnemies()
{
	TArray<AActor*> Out;
	const FVector Center = GetActorLocation();
	for (AActor* A : Alive)
	{
		if (IsAlive(A))
		{
			Out.AddUnique(A);
		}
	}
	for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
	{
		// A placed ambush that still sleeps is not part of the wave: the arena must not wait for it.
		if (!It->IsDead() && It->IsAwake() && FVector::Dist2D(It->GetActorLocation(), Center) <= ArenaRadius
			&& FMath::Abs(It->GetActorLocation().Z - Center.Z) <= ArenaHalfHeight)
		{
			Out.AddUnique(*It);
		}
	}
	// Fell through the floor or got pushed out of the arena: they can never be reached, so they die.
	for (int32 i = Out.Num() - 1; i >= 0; --i)
	{
		if (Out[i]->GetActorLocation().Z < Center.Z - 1500.0f)
		{
			UGameplayStatics::ApplyDamage(Out[i], 1.0e6f, nullptr, nullptr, UDamageType::StaticClass());
			Out.RemoveAt(i);
		}
	}
	return Out;
}

void ACIArenaDirector::RescueStragglers(const TArray<AActor*>& Remaining)
{
	// v0.10.1: only stragglers are rescued - never a boss (a long boss fight is not a stuck boss: before this a boss
	// that took over a minute died on the spot), and never an enemy near the player (it is already in the fight).
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	TArray<ACIEnemy*> Stuck;
	for (AActor* A : Remaining)
	{
		ACIEnemy* Enemy = Cast<ACIEnemy>(A);
		if (!Enemy || Enemy->IsA<ACIBoss>())
		{
			continue;
		}
		if (Player && FVector::Dist(Enemy->GetActorLocation(), Player->GetActorLocation()) < 2500.0f)
		{
			continue;
		}
		Stuck.Add(Enemy);
	}
	if (Stuck.Num() == 0)
	{
		return;
	}
	++Rescues;
	if (Rescues > 3)
	{
		// Still stuck after three tries: finish them so the arena can go on.
		for (ACIEnemy* Enemy : Stuck)
		{
			UGameplayStatics::ApplyDamage(Enemy, 1.0e6f, nullptr, nullptr, UDamageType::StaticClass());
		}
		return;
	}
	for (ACIEnemy* Enemy : Stuck)
	{
		// Move it to the spawn point closest to the player (but not on top of them) and wake it up.
		AActor* Best = nullptr;
		float BestDist = TNumericLimits<float>::Max();
		for (AActor* Point : SpawnPoints)
		{
			if (!Point || !Player)
			{
				continue;
			}
			const float D = FVector::Dist(Point->GetActorLocation(), Player->GetActorLocation());
			if (D > 900.0f && D < BestDist)
			{
				BestDist = D;
				Best = Point;
			}
		}
		if (Best)
		{
			Enemy->TeleportTo(Best->GetActorLocation() + FVector(0, 0, 60), Enemy->GetActorRotation(), false, false);
		}
		Enemy->WakeUp();
	}
	Announce(CILoc::Printf(TEXT("KALAN D\u00DC\u015EMAN: %d  \u00B7  sana do\u011Fru geliyorlar"), Remaining.Num()));
}

void ACIArenaDirector::Resupply()
{
	ResupplyAt(GetActorLocation(), ResupplyPerWave, 1.2f);  // v0.10: was 2.0, see Tools/ci_balance.py
}

void ACIArenaDirector::ResupplyAt(const FVector& Where, int32 Count, float AmountScale)
{
	// Find the floor under the point, then drop the pickups in a ring around it.
	FVector Floor = Where;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIResupply), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Floor, Floor - FVector(0, 0, 3000), ECC_WorldStatic, Params))
	{
		Floor = Hit.ImpactPoint;
	}
	for (int32 i = 0; i < Count; ++i)
	{
		const float A = 2.0f * PI * i / FMath::Max(1, Count);
		int32 Amount = 0;
		const ECIPickupType Type = ACIPickup::RandomDropType(this, Amount);
		// v0.10.1: every pickup finds its own floor (a ring around a catwalk or a ledge used to leave them hanging in
		// the air); where there is no floor within a step of the centre, the pickup moves in toward the centre.
		FVector Spot = Floor + FVector(0, 0, 40.0f);
		for (const float Radius : {260.0f, 150.0f, 60.0f})
		{
			const FVector Probe = Floor + FVector(FMath::Cos(A) * Radius, FMath::Sin(A) * Radius, 120.0f);
			FHitResult Ground;
			if (GetWorld()->LineTraceSingleByChannel(Ground, Probe, Probe - FVector(0, 0, 200.0f), ECC_WorldStatic, Params)
				&& !Ground.bStartPenetrating)
			{
				Spot = Ground.ImpactPoint + FVector(0, 0, 40.0f);
				break;
			}
		}
		ACIPickup::SpawnDrop(GetWorld(), Type, Spot,
			FMath::Max(1, FMath::RoundToInt(Amount * AmountScale * UCIGameSettings::Get()->SupplyScale())));
	}
	TArray<UTexture2D*> Frames;
	for (UTexture2D* Tex : SpawnFrames) { Frames.Add(Tex); }
	ACISpriteActor::SpawnFX(GetWorld(), Floor + FVector(0, 0, 80), Frames, 0.07f, 260.0f, FLinearColor(1.0f, 0.75f, 0.35f), 12000.0f);
}

void ACIArenaDirector::QueueFrom(const FString& Spec, int32 Limit)
{
	TArray<TSubclassOf<AActor>> Added;
	TArray<FString> Parts;
	Spec.ParseIntoArray(Parts, TEXT(","), true);
	for (FString Part : Parts)
	{
		FString Name, CountText;
		Part.TrimStartAndEndInline();
		if (!Part.Split(TEXT(":"), &Name, &CountText))
		{
			Name = Part;
			CountText = TEXT("1");
		}
		Name.TrimStartAndEndInline();
		FString Path = Name.StartsWith(TEXT("/")) ? Name : FString::Printf(TEXT("/Game/ColdInferno/Enemies/BP_Enemy_%s"), *Name);
		const FString AssetName = FPaths::GetBaseFilename(Path);
		const FString ClassPath = FString::Printf(TEXT("%s.%s_C"), *Path, *AssetName);
		UClass* Class = LoadClass<AActor>(nullptr, *ClassPath);
		if (!Class)
		{
			UE_LOG(LogTemp, Warning, TEXT("[ColdInferno] Arena: enemy class not found: %s"), *ClassPath);
			continue;
		}
		// v0.10.1: wave sizes follow the difficulty; a boss stays a single boss
		int32 Count = FCString::Atoi(*CountText);
		if (!Class->IsChildOf(ACIBoss::StaticClass()))
		{
			Count = FMath::Max(1, FMath::RoundToInt(Count * UCIGameSettings::Get()->EnemyCountScale()));
		}
		for (int32 i = 0; i < Count; ++i)
		{
			Added.Add(Class);
		}
	}
	// Mix the types so they do not arrive in blocks.
	for (int32 i = Added.Num() - 1; i > 0; --i)
	{
		Added.Swap(i, FMath::RandRange(0, i));
	}
	if (Limit > 0 && Added.Num() > Limit)
	{
		Added.SetNum(Limit);
	}
	// Bosses go to the end: Queue.Pop() spawns them first, so the boss does not wait for the whole horde.
	Added.StableSort([](const TSubclassOf<AActor>& A, const TSubclassOf<AActor>& B)
	{
		return !A->IsChildOf(ACIBoss::StaticClass()) && B->IsChildOf(ACIBoss::StaticClass());
	});
	Queue.Insert(Added, 0);
}

void ACIArenaDirector::StartWave(int32 Index)
{
	WaveIndex = Index;
	Queue.Reset();
	QueueFrom(Waves[Index], 0);
	bBossWave = false;
	for (const TSubclassOf<AActor>& C : Queue)
	{
		bBossWave |= C && C->IsChildOf(ACIBoss::StaticClass());
	}
	bBossSeen = false;
	NextSpawnTime = GetWorld()->GetTimeSeconds();
	if (bEndless)
	{
		FCIRun::EndlessWave = Index + 1;
		MaxAlive = FMath::Min(14 + Index / 2, 26);
	}
	if (!bBossWave && bEndless)
	{
		Announce(CILoc::Printf(TEXT("DALGA %d"), Index + 1));
	}
	else if (!bBossWave)
	{
		Announce(CILoc::Printf(TEXT("DALGA %d / %d"), Index + 1, Waves.Num()));
	}
}

bool ACIArenaDirector::CanWalkFrom(const AActor* Point) const
{
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const ANavigationData* Data = Nav ? Nav->GetDefaultNavDataInstance() : nullptr;
	FNavLocation From, To;
	const FVector Reach(250.0f, 250.0f, 300.0f);
	if (!Data || !Player || !Nav->ProjectPointToNavigation(Player->GetActorLocation(), To, Reach))
	{
		return true;   // nothing to judge by
	}
	return Nav->ProjectPointToNavigation(Point->GetActorLocation(), From, Reach)
		&& Nav->TestPathSync(FPathFindingQuery(this, *Data, From.Location, To.Location), EPathFindingMode::Regular);
}

bool ACIArenaDirector::BossAlive() const
{
	for (const TWeakObjectPtr<AActor>& B : Bosses)
	{
		const ACIEnemy* E = Cast<ACIEnemy>(B.Get());
		if (E && !E->IsDead())
		{
			return true;
		}
	}
	return false;
}

void ACIArenaDirector::SpawnNext()
{
	if (Queue.Num() == 0 || SpawnPoints.Num() == 0)
	{
		return;
	}
	TSubclassOf<AActor> Class = Queue.Pop();
	AActor* Point = Class && Class->IsChildOf(ACIBoss::StaticClass()) ? BossSpawnPoint.Get() : nullptr;
	// Balconies without a way down are for those who shoot or fly; a melee enemy there would only stand and wait.
	const ACIEnemy* Kind = Class ? Cast<ACIEnemy>(Class->GetDefaultObject()) : nullptr;
	const bool bOnFoot = Kind && !Kind->bFlyer && Kind->KeepDistance <= 0.0f;
	AActor* Fallback = nullptr;
	for (int32 Tries = 0; Tries < FMath::Min(SpawnPoints.Num(), 8) && !Point; ++Tries)
	{
		AActor* Candidate = SpawnPoints[NextSpawnPoint % SpawnPoints.Num()];
		NextSpawnPoint++;
		Fallback = Fallback ? Fallback : Candidate;
		Point = Candidate && bOnFoot && !CanWalkFrom(Candidate) ? nullptr : Candidate;
	}
	Point = Point ? Point : Fallback;
	if (!Point)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FVector Location = Point->GetActorLocation() + FVector(FMath::FRandRange(-60.0f, 60.0f), FMath::FRandRange(-60.0f, 60.0f), 0.0f);
	AActor* Spawned = GetWorld()->SpawnActor<AActor>(Class, Location, Point->GetActorRotation(), Params);
	if (!Spawned)
	{
		return;
	}
	if (ACIEnemy* Enemy = Cast<ACIEnemy>(Spawned))
	{
		Enemy->WakeUp();   // BeginPlay has already run, so bStartAwake would come too late
	}
	if (ACIBoss* Boss = Cast<ACIBoss>(Spawned))
	{
		Bosses.Add(Boss);
		bBossSeen = true;
		FCIRun::OnBossSpawned();
		Announce(CILoc::Printf(TEXT("%s UYANDI!"), *CILoc::Tr(Boss->BossName.ToString())));
	}
	if (APawn* Pawn = Cast<APawn>(Spawned))
	{
		if (!Pawn->GetController())
		{
			Pawn->SpawnDefaultController();
		}
	}
	Alive.Add(Spawned);

	TArray<UTexture2D*> Frames;
	for (UTexture2D* Tex : SpawnFrames) { Frames.Add(Tex); }
	ACISpriteActor::SpawnFX(GetWorld(), Location, Frames, 0.07f, 200.0f, FLinearColor(0.3f, 0.9f, 1.0f), 15000.0f);
	FCIAudio::PlayAt(this, SpawnSound, Location, 0.7f, 1.3f);
}

bool ACIArenaDirector::IsAlive(const AActor* Actor) const
{
	if (!IsValid(Actor))
	{
		return false;
	}
	if (const ACIEnemy* Enemy = Cast<ACIEnemy>(Actor))
	{
		return !Enemy->IsDead();
	}
	// The project's original BP_Enemy switches to a death flipbook instead of being destroyed.
	if (UPaperFlipbookComponent* Flipbook = const_cast<AActor*>(Actor)->FindComponentByClass<UPaperFlipbookComponent>())
	{
		const FString Name = GetNameSafe(Flipbook->GetFlipbook());
		return !(Name.Contains(TEXT("Death")) || Name.Contains(TEXT("Dead")));
	}
	return true;
}

void ACIArenaDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bStarted || bFinished || Waves.Num() == 0)
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();

	if (WaveStartTime >= 0.0f)
	{
		if (Now >= WaveStartTime)
		{
			WaveStartTime = -1.0f;
			StartWave(WaveIndex + 1);
		}
		return;
	}

	if (ResupplyInterval > 0.0f && Now >= NextPeriodicSupply)
	{
		if (NextPeriodicSupply > 0.0f && SpawnPoints.Num() > 0)
		{
			AActor* Point = SpawnPoints[FMath::RandRange(0, SpawnPoints.Num() - 1)];
			if (Point)
			{
				ResupplyAt(Point->GetActorLocation(), 3, 1.0f);
			}
		}
		NextPeriodicSupply = Now + ResupplyInterval;
	}

	Alive.RemoveAll([this](const TObjectPtr<AActor>& Actor) { return !IsAlive(Actor); });

	// Endless pressure while the boss lives: fresh enemies whenever the crowd thins out.
	if (bBossWave && bBossSeen && !RefillPool.IsEmpty() && BossAlive() && Queue.Num() == 0 && Alive.Num() - 1 < RefillBelow)
	{
		QueueFrom(RefillPool, RefillBatch);
	}

	if (Queue.Num() > 0)
	{
		const int32 Cap = MaxAlive <= 0 ? 0 : FMath::Max(6, FMath::RoundToInt(MaxAlive * UCIGameSettings::Get()->EnemyCountScale()));
		if (Now >= NextSpawnTime && (Cap <= 0 || Alive.Num() < Cap))
		{
			NextSpawnTime = Now + SpawnInterval;
			SpawnNext();
		}
		return;
	}
	const TArray<AActor*> Remaining = RemainingEnemies();
	if (Remaining.Num() > 0)
	{
		if (Remaining.Num() != LastRemaining)
		{
			LastRemaining = Remaining.Num();
			LastProgressTime = Now;
			Rescues = 0;   // something died: the count of failed rescues starts again
			if (Remaining.Num() <= 3)
			{
				Announce(CILoc::Printf(TEXT("KALAN D\u00DC\u015EMAN: %d"), Remaining.Num()));
			}
		}
		else if (Now - LastProgressTime > (Remaining.Num() <= 5 ? 15.0f : 22.0f))
		{
			// Nothing died for a while: some are stuck (on a roof, behind a wall, outside the walls) or hiding.
			// Bring the far ones back into the fight (RescueStragglers announces it).
			LastProgressTime = Now;
			RescueStragglers(Remaining);
		}
		return;
	}
	LastRemaining = -1;
	Rescues = 0;

	if (bEndless)
	{
		Waves.Add(FCIRun::EndlessSpec(Waves.Num() + 1));
		// Something to heal with after every wave, a cryo cannon early on, armour after a boss.
		auto OnFloor = [this](float X) -> FVector
		{
			const FVector Top = GetActorLocation() + FVector(X, 0.0f, 300.0f);
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(CIEndlessDrop), false, this);
			return (GetWorld()->LineTraceSingleByChannel(Hit, Top, Top - FVector(0.0f, 0.0f, 3000.0f), ECC_WorldStatic, Params) ? Hit.ImpactPoint : GetActorLocation())
				+ FVector(0.0f, 0.0f, 40.0f);
		};
		ACIPickup::SpawnDrop(GetWorld(), bBossWave ? ECIPickupType::BigHealth : ECIPickupType::Health, OnFloor(420.0f), bBossWave ? 100 : 25);
		if (WaveIndex + 1 == 3)
		{
			ACIPickup::SpawnDrop(GetWorld(), ECIPickupType::Cryo, OnFloor(-420.0f), 60);
		}
		else if (bBossWave || (WaveIndex + 1) % 3 == 0)
		{
			ACIPickup::SpawnDrop(GetWorld(), bBossWave ? ECIPickupType::BigArmor : ECIPickupType::Armor, OnFloor(-420.0f), bBossWave ? 100 : 25);
		}
	}
	if (WaveIndex + 1 >= Waves.Num())
	{
		bFinished = true;
		ACIPlayerController* PC = Cast<ACIPlayerController>(GetWorld()->GetFirstPlayerController());
		if (PC && PC->TakeCheckpoint(this))
		{
			Announce(CILoc::Tr(FinishMessage) + TEXT("   \u00B7   ") + CILoc::Tr(TEXT("Kontrol noktas\u0131")));
		}
		else
		{
			Announce(FinishMessage);
		}
		if (PortalToOpen)
		{
			PortalToOpen->Activate();
		}
		for (ACIDoor* Door : DoorsToOpen)
		{
			if (Door)
			{
				Door->Open();
			}
		}
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Pickup_Weapon")), 1.0f, 0.7f);
		return;
	}
	Announce(CILoc::Printf(TEXT("DALGA %d TEM\u0130ZLEND\u0130  \u00B7  \u0130kmal geldi"), WaveIndex + 1));
	Resupply();
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Pickup_Armor")), 1.0f, 0.8f);
	WaveStartTime = Now + TimeBetweenWaves;
}
