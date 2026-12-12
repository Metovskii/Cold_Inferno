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
		if (!It->IsDead() && FVector::Dist2D(It->GetActorLocation(), Center) <= ArenaRadius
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
	++Rescues;
	if (Rescues > 3)
	{
		// Still stuck after three tries: finish them so the arena can go on.
		for (AActor* A : Remaining)
		{
			UGameplayStatics::ApplyDamage(A, 1.0e6f, nullptr, nullptr, UDamageType::StaticClass());
		}
		return;
	}
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	for (AActor* A : Remaining)
	{
		ACIEnemy* Enemy = Cast<ACIEnemy>(A);
		if (!Enemy)
		{
			continue;
		}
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
	ResupplyAt(GetActorLocation(), ResupplyPerWave, 2.0f);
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
		ACIPickup::SpawnDrop(GetWorld(), Type, Floor + FVector(FMath::Cos(A) * 260.0f, FMath::Sin(A) * 260.0f, 40.0f),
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
		for (int32 i = 0; i < FCString::Atoi(*CountText); ++i)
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
	if (!bBossWave)
	{
		Announce(CILoc::Printf(TEXT("DALGA %d / %d"), Index + 1, Waves.Num()));
	}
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
	for (int32 Tries = 0; Tries < SpawnPoints.Num() && !Point; ++Tries)
	{
		Point = SpawnPoints[NextSpawnPoint % SpawnPoints.Num()];
		NextSpawnPoint++;
	}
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
		Enemy->bStartAwake = true;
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
		if (Now >= NextSpawnTime && (MaxAlive <= 0 || Alive.Num() < MaxAlive))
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
			if (Remaining.Num() <= 3)
			{
				Announce(CILoc::Printf(TEXT("KALAN D\u00DC\u015EMAN: %d"), Remaining.Num()));
			}
		}
		else if (Now - LastProgressTime > (Remaining.Num() <= 5 ? 15.0f : 22.0f))
		{
			// Nothing died for a while: some are stuck (on a roof, behind a wall, outside the walls) or hiding.
			// Bring them all back into the fight, however many there are.
			Announce(CILoc::Printf(TEXT("KALAN D\u00DC\u015EMAN: %d  \u00B7  sana do\u011Fru geliyorlar"), Remaining.Num()));
			LastProgressTime = Now;
			RescueStragglers(Remaining);
		}
		return;
	}
	LastRemaining = -1;
	Rescues = 0;

	if (WaveIndex + 1 >= Waves.Num())
	{
		bFinished = true;
		Announce(FinishMessage);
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
